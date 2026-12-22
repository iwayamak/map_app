from pathlib import Path
from unittest import TestCase

from django.template import Context, Engine

from map_app.admin_site_context import studio_for_host


class StudioTests(TestCase):
    def test_only_the_two_sites_get_studio_navigation(self):
        self.assertEqual(studio_for_host("PIANO.suu3.jp:443"), "piano")
        self.assertEqual(studio_for_host("goshuin.suu3.jp"), "goshuin")
        for host in ("testserver", "suu3.jp", "piano.suu3.jp.example.org"):
            self.assertIsNone(studio_for_host(host))

    def test_only_current_destination_is_marked(self):
        root = Path(__file__).resolve().parents[1] / "src/map_app/templates"
        template = Engine(dirs=[str(root)]).get_template("admin/studio/switcher.html")
        for site in ("piano", "goshuin"):
            html = template.render(Context({"current": site}))
            self.assertEqual(html.count('aria-current="true"'), 1)
            self.assertIn(f'https://{site}.suu3.jp/admin/" referrerpolicy="no-referrer" aria-current', html)
            self.assertIn('href="https://suu3.jp/admin/"', html)
