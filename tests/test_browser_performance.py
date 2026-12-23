from unittest import TestCase

from map_app.browser_performance import timing_report


class BrowserPerformanceTests(TestCase):
    def test_allowlisted_output_only(self):
        self.assertEqual(
            timing_report(b'{"page":"map","lcp_ms":876,"query":"private"}'),
            {"event": "performance", "page": "map", "lcp_ms": 876},
        )

    def test_reject_unknown_pages_and_invalid_values(self):
        for body in (b'[]', b'{}', b'xxx', b'{"page":"private","lcp_ms":100}',
                     b'{"page":"map","lcp_ms":true}', b'{"page":"videos","lcp_ms":120001}'):
            self.assertIsNone(timing_report(body))

    def test_screen_and_video_type_are_enumerations_only(self):
        result = timing_report(b'{"page":"videos","lcp_ms":500,"screen":"small","view":"detail"}')
        self.assertEqual((result["screen"], result["view"]), ("small", "detail"))
        unknown = timing_report(b'{"page":"map","lcp_ms":500,"screen":"private","view":"detail"}')
        self.assertNotIn("screen", unknown)
        self.assertNotIn("view", unknown)
