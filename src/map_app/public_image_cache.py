"""Storage adapter for already-authorized public images in both maps."""
from django.core.cache import cache
from django.conf import settings

try:
    from redis.exceptions import RedisError
except ImportError:  # Redis is optional for hosts using the local cache.
    CACHE_ERRORS = (OSError,)
else:
    CACHE_ERRORS = (OSError, RedisError)

# Bound stored image data to 16 MiB per map even without a Redis eviction policy.
# Collisions evict a body, never its validator and never another image's identity.
BODY_LIMIT = 128 * 1024
SLOTS = 128
PUBLIC_PREFIXES = ("site/", "photos/", "location_photos/")


def _slot(key):
    return "image-slot:" + str(int(key[-8:], 16) % SLOTS)


def _cached(key):
    item = cache.get(_slot(key))
    return item[1] if item and item[0] == key else None


def _remember(key, data, seconds):
    if len(data) <= BODY_LIMIT:
        cache.set(_slot(key), (key, data), timeout=seconds)


def invalidate(storage, name):
    if name.startswith(PUBLIC_PREFIXES):
        from .object_image import validator_key

        try:
            cache.delete(validator_key(storage.bucket_name, storage.object_key(name)))
        except CACHE_ERRORS:
            pass  # Cache outages must not turn successful uploads into failures.


def response(request, storage, name):
    if not (getattr(settings, "MAP_PUBLIC_IMAGE_CACHE_ENABLED", True)
            and name.startswith(PUBLIC_PREFIXES) and hasattr(storage, "image_reader")):
        return None
    # Filesystem-only installations do not depend on the S3 SDK.
    from .object_image import image_get, serve_image

    if not image_get(request, name):
        return None
    try:
        return serve_image(
            request, storage.bucket_name, storage.object_key(name), storage.image_reader,
            validators=cache, cached=_cached, remember=_remember,
        )
    except CACHE_ERRORS:
        return None
