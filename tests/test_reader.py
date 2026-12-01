import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import reader_core as app


TODAY = dt.date(2026, 11, 30)
SOURCE = app.SOURCES[0]


def feed_item(title="How to build an agent", url="https://huggingface.co/blog/agent-tutorial", date="Sun, 29 Nov 2026 12:00:00 GMT"):
    return f"<item><title>{title}</title><link>{url}</link><pubDate>{date}</pubDate><description>Agent workflow research</description></item>"


class SelectionTests(unittest.TestCase):
    def parse(self, *items):
        return app.parse_feed("<rss><channel>" + "".join(items) + "</channel></rss>", SOURCE, TODAY)

    def test_ignore_future_undated_old_and_unknown_publishers(self):
        valid = feed_item()
        future = feed_item(date="Tue, 01 Dec 2026 12:00:00 GMT")
        missing = feed_item(date="")
        old = feed_item(date="Mon, 01 Jun 2026 12:00:00 GMT")
        unknown = feed_item(url="https://huggingface.co/blog/random-account/agent-tutorial")
        spoofed = feed_item(url="https://huggingface.co.evil.example/blog/agent-tutorial")
        results = self.parse(valid, future, missing, old, unknown, spoofed)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["age_days"], 1)

    def test_institution_post_is_not_labelled_platform_official(self):
        result = self.parse(feed_item(url="https://huggingface.co/blog/ibm-research/agent-tutorial"))[0]
        self.assertEqual(result["publisher"], "IBM Research")
        self.assertIn("投稿", result["kind"])

    def test_feed_cannot_misattribute_another_allowed_platform(self):
        self.assertEqual(self.parse(feed_item(url='https://openai.com/index/how-to-build-an-agent')), [])

    def test_parser_excludes_navigation_and_script_from_excerpt(self):
        paragraph = "We build agents with tools and verify task outcomes. " * 12
        document = "<html><nav><p>Navigation " + paragraph + "</p></nav><main><p>" + paragraph + "</p><p>" + paragraph + "Second.</p><p>" + paragraph + "Third.</p><script>steal()</script></main></html>"
        article = self.parse(feed_item())[0]
        with patch.object(app, "fetch", return_value=document):
            result = app.inspect_article(article)
        self.assertNotIn("Navigation", result["excerpt"])
        self.assertNotIn("steal", result["excerpt"])
        self.assertGreater(result["word_count"], 160)

    def test_long_article_is_skipped(self):
        article = self.parse(feed_item())[0]
        document = "<main>" + "".join("<p>" + ("agent " * 1200) + str(i) + "</p>" for i in range(3)) + "</main>"
        with patch.object(app, "fetch", return_value=document):
            with self.assertRaisesRegex(ValueError, "15"):
                app.inspect_article(article)

    def test_url_redirect_boundaries(self):
        for bad in ("http://openai.com/a", "https://evil.example/a", "https://openai.com@evil.example/a", "https://openai.com:444/a", "javascript:alert(1)"):
            self.assertFalse(app.safe_url(bad))


class PersistenceTests(unittest.TestCase):
    def test_same_day_stability_next_day_no_repeat_and_read_persistence(self):
        with tempfile.TemporaryDirectory() as directory:
            reader = app.Reader(directory)
            article = {"url": "https://huggingface.co/blog/a", "title": "Build an agent", "published": "2026-11-29", "age_days": 1, "score": 100, "kind": "官方平台博客", "topics": ["Agent 工作流"], "reading_minutes": 4}
            xml = "<rss/>"
            with patch.object(app, "local_today", return_value="2026-11-30"), patch.object(app, "fetch", return_value=xml), patch.object(app, "parse_feed", return_value=[article]), patch.object(app, "inspect_article", side_effect=lambda x: dict(x)):
                reader.refresh()
                reader.refresh()
                self.assertEqual(len(reader.saved["history"]), 1)
                self.assertEqual(reader.state()["status"], "ready")
                reader.mark_read(article["url"], True)
                self.assertTrue(app.Reader(directory).saved["history"][0]["read"])
            with patch.object(app, "local_today", return_value="2026-12-01"), patch.object(app, "fetch", return_value=xml), patch.object(app, "parse_feed", return_value=[article]), patch.object(app, "inspect_article") as inspect:
                reader.refresh()
                self.assertIsNone(reader.state()["article"])
                self.assertEqual(reader.state()["status"], "empty")
                inspect.assert_not_called()

    def test_offline_does_not_fabricate_recommendation(self):
        with tempfile.TemporaryDirectory() as directory:
            reader = app.Reader(directory)
            with patch.object(app, "fetch", side_effect=TimeoutError("offline")):
                reader.refresh()
            self.assertIsNone(reader.state()["article"])
            self.assertEqual(len(reader.state()["warnings"]), 4)
            self.assertEqual(reader.saved["history"], [])

    def test_corrupted_history_backed_up(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.json"
            path.write_text("not json", encoding="utf-8")
            reader = app.Reader(directory)
            self.assertEqual(reader.saved["history"], [])
            backups = list(Path(directory).glob("history.backup-*.json"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_text(encoding="utf-8"), "not json")


if __name__ == "__main__":
    unittest.main()
