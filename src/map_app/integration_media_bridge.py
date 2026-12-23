"""Run via the host Django test runner, using the host's SQLite test database."""
from io import BytesIO
from urllib.parse import urlsplit
from unittest.mock import Mock, patch

from django.core.cache import cache

from django.test import TestCase, override_settings

from map_app.media_storage import BridgeStorage
from map_app.models import Video, Location, LocationPhoto, SiteSettings
from map_app import public_image_cache


@override_settings(MAP_MEDIA_BRIDGE=True)
class MediaBridgeTests(TestCase):
    def setUp(self):
        storage = BridgeStorage(access_key="fixture", secret_key="fixture", region_name="ap-northeast-1",
                                bucket_name="example-bucket", location="test", signature_version="s3v4")
        target = patch("map_app.media_delivery.default_storage", storage)
        self.storage = target.start()
        self.addCleanup(target.stop)

    def image(self, name, tag=None, **extra):
        if tag:
            extra["HTTP_IF_NONE_MATCH"] = tag
        return self.client.get(self.storage.url(name), HTTP_SEC_FETCH_DEST="image", **extra)

    @override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache",
                                           "LOCATION": "test-public-logo"}})
    def test_public_cache_tracks_current_logo_and_withdrawal(self):
        cache.clear()
        SiteSettings.objects.bulk_create([SiteSettings(pk=1, site_logo="site/first.webp")])
        reader = Mock()
        reader.get_object.side_effect = lambda **kw: {
            "ContentLength": 4, "Body": BytesIO(b"logo" if "first" in kw["Key"] else b"next"),
        }
        with patch.object(self.storage, "image_reader", return_value=reader):
            logo = self.image("current/logo")
            self.assertEqual(logo.content, b"logo")
            self.assertEqual(logo["Cache-Control"], "private, no-cache, must-revalidate")
            self.assertIn("Sec-Fetch-Dest", logo["Vary"])
            self.assertEqual(self.image("site/first.webp").content, b"logo")
            self.assertEqual(self.image("current/logo", logo["ETag"]).status_code, 304)
            reader.get_object.assert_called_once_with(Bucket="example-bucket", Key="test/site/first.webp")
            SiteSettings.objects.update(site_logo="site/next.webp")
            fresh = self.image("current/logo", logo["ETag"])
            self.assertEqual(fresh.content, b"next")
            self.assertNotEqual(fresh["ETag"], logo["ETag"])
            self.assertEqual(self.image("site/first.webp", logo["ETag"]).status_code, 404)
            SiteSettings.objects.update(site_logo="")
            self.assertEqual(self.image("current/logo", fresh["ETag"]).status_code, 404)
            self.assertEqual(reader.get_object.call_count, 2)

    @override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache",
                                           "LOCATION": "test-public-photo"}})
    def test_photo_visibility_invalidation_and_bypass(self):
        cache.clear()
        name = "photos/documented.jpg"
        Location.objects.bulk_create([Location(name="A", latitude=35, longitude=139, image=name)])
        reader = Mock()
        reader.get_object.side_effect = [
            {"Body": BytesIO(b"old"), "ContentLength": 3},
            {"Body": BytesIO(b"new"), "ContentLength": 3},
            TimeoutError(),
        ]
        with patch.object(self.storage, "image_reader", return_value=reader):
            tag = self.image(name)["ETag"]
            self.assertEqual(self.image(name, tag).status_code, 304)
            with patch("storages.backends.s3.S3Storage._save", return_value=name):
                self.storage._save(name, BytesIO(b"new"))
            response = self.image(name, tag)
            self.assertEqual(response.content, b"new")
            self.assertNotEqual(tag, response["ETag"])
            with patch("storages.backends.s3.S3Storage.delete"):
                self.storage.delete(name)
            self.assertIn("no-store", self.image(name)["Cache-Control"])
            self.assertEqual(self.image(name, HTTP_RANGE="bytes=0-10").status_code, 302)
            with self.settings(MAP_PUBLIC_IMAGE_CACHE_ENABLED=False):
                self.assertEqual(self.image(name).status_code, 302)
            with patch.object(public_image_cache.cache, "get", side_effect=OSError()):
                self.assertEqual(self.image(name).status_code, 302)
            Location.objects.update(image="")
            self.assertEqual(self.image(name, tag).status_code, 404)
            self.assertEqual(reader.get_object.call_count, 3)

    @override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache",
                                           "LOCATION": "test-image-slots"}})
    def test_body_slots_never_mix_images(self):
        first, second = "body:00000001", "body:00000081"
        public_image_cache._remember(first, b"one", 60)
        public_image_cache._remember(second, b"two", 60)
        self.assertIsNone(public_image_cache._cached(first))
        self.assertEqual(public_image_cache._cached(second), b"two")
        public_image_cache._remember(first, b"x" * (public_image_cache.BODY_LIMIT + 1), 60)
        self.assertIsNone(public_image_cache._cached(first))

    def test_video_visibility(self):
        Video.objects.bulk_create([Video(title="test", video_file="videos/a.mp4", thumbnail="videos/thumbs/a.jpg",
                                         processing_status=Video.PROCESSING_READY, is_published=True)])
        for field in ("videos/a.mp4", "videos/thumbs/a.jpg"):
            path = self.storage.url(field)
            self.assertEqual(path, "/site-media/" + field)
            for method in (self.client.get, self.client.head):
                response = method(path)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(urlsplit(response.url).path.endswith("/test/" + field))
                self.assertIn("X-Amz-Signature", response.url)
        poster = self.image("videos/thumbs/a.jpg")
        self.assertEqual(poster.status_code, 302)
        self.assertIn("no-store", poster["Cache-Control"])
        Video.objects.update(processing_status=Video.PROCESSING_PENDING)
        self.assertEqual(self.client.get("/site-media/videos/a.mp4").status_code, 404)
        Video.objects.update(is_published=False, processing_status=Video.PROCESSING_READY)
        self.assertEqual(self.client.get("/site-media/videos/thumbs/a.jpg").status_code, 404)

    def test_existing_images(self):
        location = Location(name="test", latitude=35, longitude=135, image="photos/old.jpg")
        Location.objects.bulk_create([location])
        LocationPhoto.objects.bulk_create([LocationPhoto(location=location, image="location_photos/image.jpg",
            thumbnail_small="location_photos/thumbs/small.jpg",thumbnail_medium="location_photos/thumbs/medium.jpg")])
        for name in ("photos/old.jpg","location_photos/image.jpg","location_photos/thumbs/small.jpg",
                     "location_photos/thumbs/medium.jpg"):
            self.assertEqual(self.client.get(self.storage.url(name)).status_code, 302)
        self.assertEqual(self.client.get("/site-media/location_photos/absent.jpg").status_code, 404)
        with self.settings(MAP_MEDIA_BRIDGE=False):
            self.assertEqual(self.client.get("/site-media/photos/old.jpg").status_code, 404)


class MediaCacheTests(TestCase):
    def test_legacy_and_bridge_page_caches_are_isolated(self):
        from map_app.cache_keys import rendered_key
        from map_app.domain import map_cache_key

        for name in ("map_page_html", "map_page_html_stale", "map_page_filtered", "map_search_api"):
            with self.settings(MAP_MEDIA_BRIDGE=False):
                legacy = rendered_key(name)
                self.assertEqual(legacy, map_cache_key(name))
            with self.settings(MAP_MEDIA_BRIDGE=True):
                self.assertNotEqual(rendered_key(name), legacy)
