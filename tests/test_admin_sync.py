from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from unittest import TestCase


script = Path(__file__).resolve().parents[1] / "scripts/sync_portal_admin.py"
spec = spec_from_file_location("sync_portal_admin", script)
sync = module_from_spec(spec)
spec.loader.exec_module(sync)


class SharedStylesTests(TestCase):
    def test_keeps_shared_rules_on_both_sides_of_private_sections(self):
        private = "/* portal-only:start */.portal {}/* portal-only:end */"
        self.assertEqual(sync.shared_css(f"a {{}}{private}b {{}}{private}c {{}}"), "a {}b {}c {}\n")

    def test_rejects_missing_inverted_unbalanced_or_nested_sections(self):
        start, end = "/* portal-only:start */", "/* portal-only:end */"
        for css in ("a {}", end + start, start, start + end + end, start + start + end + end):
            with self.subTest(css=css), self.assertRaises(ValueError):
                sync.shared_css(css)
