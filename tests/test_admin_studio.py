from pathlib import Path
from unittest import TestCase

from django.template import Context, Engine

from map_app.admin_site_context import admin_header_theme, prepare_studio_cards, studio_account_links, studio_for_host


class StudioTests(TestCase):
    def test_header_and_controls_share_public_colors(self):
        self.assertEqual(admin_header_theme({
            "header_bg_mode": "solid", "header_bg_solid_color": "#123456",
        }), ("#123456", "#123456"))
        self.assertEqual(admin_header_theme({
            "header_bg_gradient_from": "#abcdef", "header_bg_gradient_angle": 75,
            "header_bg_gradient_to": "#eeeeee;display:none",
        }), ("#abcdef", "linear-gradient(75deg, #abcdef 0%, #764ba2 100%)"))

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

    def test_cards_preserve_permissions_labels_and_unknown_models(self):
        models = [
            {"object_name": "Other", "name": "その他"},
            {"object_name": "ActivityLog", "name": "参拝記録", "admin_url": "/records/", "add_url": None},
        ]
        apps = [
            {"app_label": "auth", "models": [{"object_name": "User"}]},
            {"app_label": "map_app", "models": models},
        ]
        prepare_studio_cards(apps)
        self.assertEqual(apps[0]["app_label"], "map_app")
        self.assertEqual([m["name"] for m in models], ["参拝記録", "その他"])
        self.assertEqual(models[0]["kicker"], "Records")
        self.assertIsNone(models[0]["add_url"])
        self.assertEqual(models[1]["description"], "")
        self.assertEqual(len(apps[1]["models"]), 1)

    def test_dashboard_respects_read_only_access_and_app_scope(self):
        root = Path(__file__).resolve().parents[1] / "src/map_app/templates"
        dashboard = Engine(dirs=[str(root)]).get_template("admin/studio/dashboard.html")
        model = {"object_name": "ActivityLog", "admin_url": "/records/", "name": "演奏記録"}
        app = {"app_label": "map_app", "models": [model]}
        context = Context({"app_label": "map_app", "app_list": [app]})
        html = dashboard.render(context)
        self.assertIn('/records/export-csv/', html)
        self.assertNotIn('import-csv/', html)
        self.assertNotIn('studio-create', html)
        model.update(perms={"add": True, "change": True}, add_url="/records/add/")
        html = dashboard.render(context)
        self.assertIn('/records/import-csv/', html)
        self.assertIn('/records/add/', html)
        self.assertNotIn("admin-dashboard-recent", html)

    def test_allowed_account_sources(self):
        for site in ("piano", "goshuin"):
            sso = {"site": site, "issuer": "https://suu3.jp/admin/sso"}
            links = studio_account_links(site, sso)
            self.assertEqual(links["studio_account_url"], f"https://suu3.jp/admin/sso/?from_site={site}")
            self.assertEqual(links["studio_password_url"], f"https://suu3.jp/admin/password_change/?from_site={site}")
            self.assertFalse(studio_account_links(site, None))
            self.assertFalse(studio_account_links(site, dict(sso, site="other")))
        self.assertFalse(studio_account_links("other", {"site": "other"}))

    def test_account_panel_keeps_logout_on_the_map(self):
        root = Path(__file__).resolve().parents[1] / "src/map_app/templates"
        panel = Engine(dirs=[str(root)]).get_template("admin/studio/account.html")
        html = panel.render(Context({
            "studio_account_url": "https://suu3.jp/admin/sso/",
            "password_url": "/admin/password_change/",
            "logout_url": "/admin/logout/",
            "user": {"get_username": "<operator>"},
            "csrf_token": "test-token",
        }))
        self.assertIn("&lt;operator&gt;", html)
        self.assertIn('href="https://suu3.jp/admin/sso/"', html)
        self.assertIn('href="/admin/password_change/"', html)
        self.assertIn('method="post" action="/admin/logout/"', html)
        self.assertIn('name="csrfmiddlewaretoken"', html)
        self.assertLess(html.index("メール認証・Google連携"), html.index("パスワード変更"))
        self.assertLess(html.index("パスワード変更"), html.index("ログアウト"))
