"""Optional S3 backend. Do not import django-storages for filesystem deployments."""
from django.utils.encoding import filepath_to_uri
from storages.backends.s3 import S3Storage
from storages.utils import clean_name


class BridgeStorage(S3Storage):
    def url(self, name, parameters=None, expire=None, http_method=None):
        return "/site-media/" + filepath_to_uri(clean_name(name)).lstrip("/")

    def delivery_url(self, name, method):
        key = self._normalize_name(clean_name(name))
        return self.connection.meta.client.generate_presigned_url(
            "head_object" if method == "HEAD" else "get_object",
            Params={"Bucket": self.bucket_name, "Key": key, "ResponseCacheControl": "private, no-store"},
            ExpiresIn=900,
        )
