"""Optional S3 backend. Do not import django-storages for filesystem deployments."""
from functools import cached_property

from botocore.config import Config
from django.utils.encoding import filepath_to_uri
from storages.backends.s3 import S3Storage
from storages.utils import clean_name

from .public_image_cache import invalidate


class BridgeStorage(S3Storage):
    def url(self, name, parameters=None, expire=None, http_method=None):
        return "/site-media/" + filepath_to_uri(clean_name(name)).lstrip("/")

    def object_key(self, name):
        return self._normalize_name(clean_name(name))

    @cached_property
    def _image_client(self):
        # Do not change timeouts for uploads, video workers or signing.
        config = self.client_config.merge(Config(
            connect_timeout=1, read_timeout=2, retries={"total_max_attempts": 1},
        ))
        return self._create_session().client(
            "s3", region_name=self.region_name, use_ssl=self.use_ssl,
            endpoint_url=self.endpoint_url, config=config, verify=self.verify,
        )

    def image_reader(self):
        return self._image_client

    def _save(self, name, content):
        saved = super()._save(name, content)
        invalidate(self, saved)
        return saved

    def delete(self, name):
        super().delete(name)
        invalidate(self, name)

    def delivery_url(self, name, method):
        key = self.object_key(name)
        return self.connection.meta.client.generate_presigned_url(
            "head_object" if method == "HEAD" else "get_object",
            Params={"Bucket": self.bucket_name, "Key": key, "ResponseCacheControl": "private, no-store"},
            ExpiresIn=900,
        )
