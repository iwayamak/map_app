from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import MagicMock, patch

from map_app.services.activity_modal_service import _build_common_modal_payload


class ActivityModalServiceTests(TestCase):
    @patch("map_app.services.activity_modal_service.build_link_preview_map", return_value={})
    @patch("map_app.services.activity_modal_service._build_custom_fields_payload", return_value=[])
    @patch("map_app.services.activity_modal_service.get_domain_field_definition_model")
    def test_build_common_modal_payload_resolves_domain_field_definition(
        self,
        mock_get_domain_field_definition_model,
        _mock_custom_fields,
        _mock_link_preview,
    ):
        mock_get_domain_field_definition_model.return_value = SimpleNamespace(TARGET_LOCATION="location")
        location = SimpleNamespace(
            name="Test",
            nearest_station="Station",
            walking_minutes=3,
            playable_schedule_note="note",
            detail_note="",
            custom_data={},
            image=None,
            photos=MagicMock(),
            tags=MagicMock(),
        )
        location.photos.only.return_value.order_by.return_value = []
        location.tags.only.return_value.order_by.return_value = []

        payload = _build_common_modal_payload(
            record_id=1,
            location=location,
            date=SimpleNamespace(strftime=lambda _fmt: "2026年05月08日"),
            current_count=1,
            activity_items=[],
        )

        self.assertEqual(payload["id"], 1)
        mock_get_domain_field_definition_model.assert_called_once()

    @patch("map_app.services.activity_modal_service._build_custom_fields_payload", return_value=[])
    @patch("map_app.services.activity_modal_service.get_domain_field_definition_model")
    def test_location_and_visit_share_photos_but_keep_visit_status(self, definition, _fields):
        from datetime import date

        definition.return_value = SimpleNamespace(TARGET_LOCATION="location")
        photo = SimpleNamespace(
            image=SimpleNamespace(url="full"), thumbnail_small=SimpleNamespace(url="small"),
            thumbnail_medium=None, ensure_thumbnails=MagicMock(),
        )
        location = SimpleNamespace(
            name="Place", nearest_station="", walking_minutes=None, playable_schedule_note="",
            detail_note="", custom_data={}, image=SimpleNamespace(url="legacy"),
            _prefetched_objects_cache={"photos": [photo], "tags": []},
        )
        for count, label in enumerate(("未訪問", "新規", "再訪")):
            with self.subTest(count=count):
                payload = _build_common_modal_payload(
                    record_id=count or "location-1", location=location,
                    date=date(2026, 1, 2) if count else None, current_count=count,
                    build_link_preview_map_func=lambda text: {},
                )
                self.assertEqual(payload["status_badge"], label)
                self.assertEqual(payload["date"], "2026年01月02日" if count else "未訪問")
                self.assertEqual(payload["photo_assets"], [
                    {"thumb_url": "small", "medium_url": "full", "full_url": "full"}
                ])
                self.assertEqual(payload["legacy_image_url"], "")
