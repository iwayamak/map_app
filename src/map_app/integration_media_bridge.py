"""Run via the host Django test runner, using the host's SQLite test database."""
from urllib.parse import urlsplit
from unittest.mock import patch

from django.test import TestCase, override_settings

from map_app.media_storage import BridgeStorage
from map_app.models import Video, Location, LocationPhoto


@override_settings(MAP_MEDIA_BRIDGE=True)
class MediaBridgeTests(TestCase):
    def setUp(self):
        storage = BridgeStorage(access_key="fixture", secret_key="fixture", region_name="ap-northeast-1",
                                bucket_name="example-bucket", location="test", signature_version="s3v4")
        target = patch("map_app.media_delivery.default_storage", storage)
        self.storage = target.start()
        self.addCleanup(target.stop)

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
