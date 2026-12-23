from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from django.conf import settings
from django.http import Http404
from django.test import RequestFactory, override_settings
from map_app import media_delivery as media


if not settings.configured:
    settings.configure(SECRET_KEY="test", USE_TZ=True)


class DeliveryTests(TestCase):
    def setUp(self):
        self.guest = SimpleNamespace(is_active=False, is_staff=False)

    def test_unrelated_never_served(self):
        for name in ("", "videos/direct/in.mov", "../foo", "site/../key", "koala/a.jpg"):
            with self.subTest(name=name), patch.object(media, "get_video_model"):
                self.assertFalse(media.allowed(name, self.guest))

    @patch.object(media, "get_video_model")
    def test_mixed_references_deny_publication(self, model):
        refs = model.return_value.objects.filter.return_value
        refs.filter.return_value.exists.return_value = True
        refs.exclude.return_value.exists.return_value = True
        self.assertFalse(media.allowed("videos/clip.mp4", self.guest))
        refs.exclude.return_value.exists.return_value = False
        self.assertTrue(media.allowed("videos/clip.mp4", self.guest))
        refs.filter.return_value.exists.return_value = False
        self.assertFalse(media.allowed("videos/clip.mp4", self.guest))

    @override_settings(MAP_MEDIA_BRIDGE=False)
    def test_disabled(self):
        with self.assertRaises(Http404):
            media.deliver(RequestFactory().get("/"), "site/a.ico")

    @override_settings(MAP_MEDIA_BRIDGE=True)
    @patch.object(media, "default_storage", new_callable=Mock)
    @patch.object(media, "allowed")
    def test_authorize_before_signing(self, check, storage):
        request = RequestFactory().head("/")
        request.user = self.guest
        check.return_value = False
        with self.assertRaises(Http404):
            media.deliver(request, "videos/a.mp4")
        storage.delivery_url.assert_not_called()
        check.return_value = True
        storage.delivery_url.return_value = "https://storage.invalid/sample"
        response = media.deliver(request, "videos/a.mp4")
        self.assertEqual(response.status_code, 302)
        self.assertIn("no-store", response["Cache-Control"])
        storage.delivery_url.assert_called_once_with("videos/a.mp4", "HEAD")

    @override_settings(MAP_MEDIA_BRIDGE=True)
    @patch.object(media, "allowed", return_value=True)
    def test_backend_without_an_image_reader_uses_existing_delivery(self, check):
        request = RequestFactory().get("/", HTTP_SEC_FETCH_DEST="image")
        request.user = self.guest
        storage = Mock(spec=["delivery_url"])
        storage.delivery_url.return_value = "https://example.com/photo.webp"
        with patch.object(media, "default_storage", storage):
            response = media.deliver(request, "site/photo.webp")
        self.assertEqual(response.status_code, 302)
        self.assertIn("no-store", response["Cache-Control"])
        storage.delivery_url.assert_called_once_with("site/photo.webp", "GET")
