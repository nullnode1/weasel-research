# =============================================================================
# tests/test_core.py - Lightweight unit tests (no external deps)
# -----------------------------------------------------------------------------
# Run from the project root:
#     python3 -m unittest discover -s tests -v
# =============================================================================

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.security import is_safe_url, sanitize_text, safe_write_report, REPORTS_DIR
from core.i18n import t, has_language
from core import sites
from core.agent import _trim_history, _safe_args
from tools import common as tool_common


class TestUrlSafety(unittest.TestCase):
    def test_blocks_localhost_and_private(self):
        self.assertFalse(is_safe_url("http://localhost/")[0])
        self.assertFalse(is_safe_url("http://127.0.0.1/")[0])
        self.assertFalse(is_safe_url("http://10.0.0.5/")[0])
        self.assertFalse(is_safe_url("http://192.168.1.1/")[0])

    def test_blocks_bad_scheme(self):
        self.assertFalse(is_safe_url("file:///etc/passwd")[0])
        self.assertFalse(is_safe_url("ftp://example.com/")[0])

    def test_blocks_empty(self):
        self.assertFalse(is_safe_url("")[0])
        self.assertFalse(is_safe_url(None)[0])

    def test_allows_public(self):
        self.assertTrue(is_safe_url("https://example.com/")[0])


class TestSafeWriteReport(unittest.TestCase):
    def test_writes_inside_reports(self):
        path = safe_write_report("unit_test_report", "hello")
        self.assertTrue(path.endswith(".md"))
        self.assertEqual(Path(path).parent.resolve(), REPORTS_DIR.resolve())
        Path(path).unlink(missing_ok=True)

    def test_path_traversal_is_sanitized(self):
        # ".." slashes and spaces are replaced, so it can only land in raporlar/
        path = safe_write_report("../../etc/evil name", "x")
        self.assertEqual(Path(path).parent.resolve(), REPORTS_DIR.resolve())
        Path(path).unlink(missing_ok=True)


class TestI18n(unittest.TestCase):
    def test_english_present(self):
        self.assertTrue(has_language("en"))

    def test_missing_key_falls_back_to_key(self):
        self.assertEqual(t("this.key.does.not.exist", "en"), "this.key.does.not.exist")

    def test_unknown_language_falls_back_to_english(self):
        self.assertEqual(t("menu.help", "zz"), t("menu.help", "en"))


class TestSites(unittest.TestCase):
    def test_exact_domain_match(self):
        # reddit.json exists in sites/
        s = sites.get_site("reddit.com")
        self.assertEqual(s.get("domain"), "reddit.com")

    def test_empty_query_returns_empty(self):
        self.assertEqual(sites.get_site(""), {})


class TestTrimHistory(unittest.TestCase):
    def test_keeps_tool_call_pairing(self):
        messages = [
            {"role": "system", "content": "s"},
            {"role": "user", "content": "u"},
            {"role": "assistant", "content": "", "tool_calls": [{"id": "1"}]},
            {"role": "tool", "tool_call_id": "1", "content": "x" * 2000},
        ]
        out = _trim_history(messages, max_chars=10)
        # No message is dropped -> pairing intact
        self.assertEqual(len(out), len(messages))
        self.assertEqual(out[2]["role"], "assistant")
        self.assertIn("tool_calls", out[2])
        self.assertEqual(out[3]["role"], "tool")
        # long tool content truncated
        self.assertLess(len(out[3]["content"]), 2000)


class TestSafeArgs(unittest.TestCase):
    def test_dict_passthrough(self):
        self.assertEqual(_safe_args({"a": 1}), {"a": 1})

    def test_valid_json_string(self):
        self.assertEqual(_safe_args('{"q": "x"}'), {"q": "x"})

    def test_invalid_json_returns_empty(self):
        self.assertEqual(_safe_args("{not json"), {})

    def test_non_dict_json_returns_empty(self):
        self.assertEqual(_safe_args("[1, 2, 3]"), {})


class TestSafeGetDiagnostics(unittest.TestCase):
    def test_ssrf_block_sets_reason(self):
        # localhost is blocked before any network call -> diag/last_error explain why
        diag = {}
        resp = tool_common.safe_get("http://127.0.0.1/", diag=diag)
        self.assertIsNone(resp)
        self.assertIn("SSRF", diag.get("error", ""))
        self.assertIn("SSRF", (tool_common.last_error() or ""))


if __name__ == "__main__":
    unittest.main()
