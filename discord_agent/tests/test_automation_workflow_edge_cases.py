"""
test_automation_workflow_edge_cases.py

Comprehensive End-to-End Edge Case & Stress Testing Suite for all Discord Agent
automation workflows:
- Comment Generators (X, Reddit, Facebook, YouTube, Instagram, Curated Pool)
- SQLite Database Integrity & SQL Injection Resistance across all 5 engines
- Media Manager & File System Edge Cases
- Rate Limiting, Anti-Ban Pacing & Circuit Breaker Logic
- Engine State Transitions
"""

import os
import sys
import shutil
import tempfile
import unittest
import threading
import time
import random

# Add discord_agent to path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(CURRENT_DIR)
ROOT_DIR = os.path.dirname(PARENT_DIR)

for p in [CURRENT_DIR, PARENT_DIR, ROOT_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)

from discord_agent.curated_comments import (
    CURATED_TRADER_COMMENTS,
    get_random_curated_comment
)

import discord_agent.x_engine.comment_generator as x_cg
import discord_agent.x_engine.database as x_db
import discord_agent.x_engine.media_manager as x_mm

import discord_agent.reddit_engine.comment_generator as reddit_cg
import discord_agent.reddit_engine.database as reddit_db

import discord_agent.facebook_engine.comment_generator as fb_cg
import discord_agent.facebook_engine.database as fb_db

import discord_agent.youtube_engine.comment_generator as yt_cg
import discord_agent.youtube_engine.database as yt_db

import discord_agent.instagram_engine.comment_generator as ig_cg
import discord_agent.instagram_engine.database as ig_db

_TEST_DB_TMPDIR = None
_ORIG_DB_PATHS = {}


def setUpModule():
    """Isolate all engine SQLite databases to a temporary directory so tests never pollute production data."""
    global _TEST_DB_TMPDIR, _ORIG_DB_PATHS
    _TEST_DB_TMPDIR = tempfile.mkdtemp(prefix="discord_agent_test_dbs_")
    _ORIG_DB_PATHS = {
        "x_dir": x_db.DB_DIR,
        "x_path": x_db.DB_PATH,
        "reddit": reddit_db.DB_PATH,
        "facebook": fb_db.DB_PATH,
        "youtube": yt_db.config.db_path,
        "instagram": ig_db.DB_PATH,
    }
    x_db.DB_DIR = _TEST_DB_TMPDIR
    x_db.DB_PATH = os.path.join(_TEST_DB_TMPDIR, "x_test.db")
    reddit_db.DB_PATH = os.path.join(_TEST_DB_TMPDIR, "reddit_test.db")
    fb_db.DB_PATH = os.path.join(_TEST_DB_TMPDIR, "fb_test.db")
    yt_db.config.db_path = os.path.join(_TEST_DB_TMPDIR, "yt_test.db")
    ig_db.DB_PATH = os.path.join(_TEST_DB_TMPDIR, "ig_test.db")

    x_db.init_db()
    reddit_db.init_db()
    fb_db.init_db()
    yt_db.init_db()
    ig_db.init_db()


def tearDownModule():
    """Restore production DB paths and remove temporary test databases."""
    x_db.DB_DIR = _ORIG_DB_PATHS.get("x_dir", x_db.DB_DIR)
    x_db.DB_PATH = _ORIG_DB_PATHS.get("x_path", x_db.DB_PATH)
    reddit_db.DB_PATH = _ORIG_DB_PATHS.get("reddit", reddit_db.DB_PATH)
    fb_db.DB_PATH = _ORIG_DB_PATHS.get("facebook", fb_db.DB_PATH)
    yt_db.config.db_path = _ORIG_DB_PATHS.get("youtube", yt_db.config.db_path)
    ig_db.DB_PATH = _ORIG_DB_PATHS.get("instagram", ig_db.DB_PATH)
    if _TEST_DB_TMPDIR and os.path.exists(_TEST_DB_TMPDIR):
        shutil.rmtree(_TEST_DB_TMPDIR, ignore_errors=True)


class TestCuratedCommentsEdgeCases(unittest.TestCase):
    """Test curated comment repository integrity and platform cleaning."""

    def test_pool_size_and_uniqueness(self):
        self.assertGreaterEqual(len(CURATED_TRADER_COMMENTS), 40, "Comment pool should have at least 40 curated comments")
        unique_comments = set(CURATED_TRADER_COMMENTS)
        self.assertEqual(len(unique_comments), len(CURATED_TRADER_COMMENTS), "Curated comments must not have duplicates")

    def test_instagram_text_cleaning_edge_cases(self):
        gen = ig_cg.generator

        # 1. Markdown and URL stripping for Instagram
        raw_md = "Check [SpikeSignals](https://spikesignals.com) for **insane** edge *right now*!"
        cleaned_ig = gen._clean_for_instagram(raw_md)
        self.assertNotIn("http", cleaned_ig)
        self.assertNotIn("[", cleaned_ig)
        self.assertNotIn("]", cleaned_ig)
        self.assertNotIn("**", cleaned_ig)
        self.assertNotIn("*", cleaned_ig)

        # 2. Excessive whitespace and URL sanitization
        spaced = "   Lots   of    weird     https://example.com/test  spaces \n\n\n and tabs \t   "
        sanitized = gen._sanitize_text(spaced)
        self.assertNotIn("https://", sanitized)
        self.assertNotIn("\n", sanitized)
        self.assertNotIn("   ", sanitized)


class TestCommentGeneratorsEdgeCases(unittest.TestCase):
    """Test all 5 platform comment generators under adversarial/edge inputs."""

    ADVERSARIAL_INPUTS = [
        None,
        "",
        "   ",
        "A" * 10000,                                                    # Extreme length
        "🔥🚀💎🙌 📈📉 🟢🔴 ⚡⚡⚡ " * 50,                                # Emoji-only flood
        "اللغة العربية 简体中文 Русский язык हिन्दी",                    # Multi-lingual non-ASCII
        "Robert'); DROP TABLE comments;--",                             # SQL Injection attempt in caption
        "<script>alert('xss')</script><iframe src='evil.com'></iframe>", # XSS / HTML payload
        "https://scam-site.com/free-money join now telegram @scambot",   # Spam URL payload
    ]

    def test_x_generator_adversarial(self):
        gen = x_cg.generator
        for adv in self.ADVERSARIAL_INPUTS:
            comment = gen.generate(
                tweet_text=adv or "",
                author="adversary_tester",
                keyword="trading"
            )
            self.assertIsInstance(comment, str)
            self.assertGreater(len(comment), 0, f"Comment for '{adv}' should not be empty")
            self.assertLessEqual(len(comment), 280, f"Comment exceeded 280 chars: {len(comment)}")

    def test_reddit_generator_adversarial(self):
        gen = reddit_cg.generator
        for adv in self.ADVERSARIAL_INPUTS:
            comment = gen.generate(
                post_text=adv or "",
                author="reddit_tester",
                keyword="stocks"
            )
            self.assertIsInstance(comment, str)
            self.assertGreater(len(comment), 0)

    def test_facebook_generator_adversarial(self):
        gen = fb_cg.generator
        for adv in self.ADVERSARIAL_INPUTS:
            comment = gen.generate(
                post_text=adv or "",
                author="fb_tester",
                keyword="trading"
            )
            self.assertIsInstance(comment, str)
            self.assertGreater(len(comment), 0)

    def test_youtube_generator_adversarial(self):
        gen = yt_cg.generator
        for adv in self.ADVERSARIAL_INPUTS:
            comment = gen.generate_live_chat(
                stream_title=adv or "",
                channel_name="Crypto Live 24/7"
            )
            self.assertIsInstance(comment, str)
            self.assertGreater(len(comment), 0)
            self.assertLessEqual(len(comment), 200, f"YouTube live chat exceeds 200 chars: {len(comment)}")
            self.assertNotIn("discord.gg", comment.lower())

    def test_instagram_generator_adversarial(self):
        gen = ig_cg.generator
        for adv in self.ADVERSARIAL_INPUTS:
            comment = gen.generate(
                post_caption=adv or "",
                author="tradingview",
                hashtag="#trading"
            )
            self.assertIsInstance(comment, str)
            self.assertGreater(len(comment), 0)
            self.assertNotIn("http://", comment.lower())
            self.assertNotIn("https://", comment.lower())

    def test_anti_repetition_cache_overflow(self):
        """Verify that when recent history exceeds pool size, generator gracefully cycles."""
        history = list(CURATED_TRADER_COMMENTS) * 2  # History bigger than pool
        comment = get_random_curated_comment(recent_history=history)
        self.assertIn(comment, CURATED_TRADER_COMMENTS)


class TestDatabaseSecurityAndIntegrity(unittest.TestCase):
    """Test SQL injection resistance, multithreading concurrency, and schema resilience."""

    SQL_INJECTION_STRINGS = [
        "Robert'); DROP TABLE comments;--",
        "' OR '1'='1",
        "'; DELETE FROM posts WHERE 1=1;--",
        "\" OR \"\"=\"",
        "'; VACUUM;--",
    ]

    def test_x_database_injection_and_limits(self):
        for sqli in self.SQL_INJECTION_STRINGS:
            x_db.add_log("INFO", f"Log test with SQLi: {sqli}")
            x_db.add_restricted_user(sqli, reason=sqli)
            is_restr = x_db.is_user_restricted(sqli)

        logs_neg = x_db.get_recent_logs(limit=-5)
        self.assertIsInstance(logs_neg, list)

        logs_zero = x_db.get_recent_logs(limit=0)
        self.assertIsInstance(logs_zero, list)

        logs_huge = x_db.get_recent_logs(limit=1000000)
        self.assertIsInstance(logs_huge, list)

    def test_reddit_database_injection_and_multithreading(self):
        for sqli in self.SQL_INJECTION_STRINGS:
            post_id = reddit_db.record_post(
                subreddit=sqli,
                title=sqli,
                image_path=None,
                post_url=None,
                mode="dry_run",
                status="tested",
                error_message=sqli
            )
            self.assertIsInstance(post_id, int)

            comment_id = reddit_db.record_comment(
                post_id=sqli,
                post_url=f"https://reddit.com/r/{sqli}",
                post_author=sqli,
                post_text=sqli,
                comment_text=sqli,
                subreddit="stocks",
                matched_keyword="test",
                mode="dry_run",
                status="commented"
            )
            self.assertIsInstance(comment_id, int)

        def worker(idx):
            for i in range(10):
                reddit_db.add_log("DEBUG", f"Thread worker {idx} step {i}")

        threads = [threading.Thread(target=worker, args=(t,)) for t in range(5)]
        for t in threads: t.start()
        for t in threads: t.join()

        logs = reddit_db.get_recent_logs(limit=10)
        self.assertGreaterEqual(len(logs), 1)

    def test_facebook_database_injection_and_limits(self):
        created_comment_ids = []
        for sqli in self.SQL_INJECTION_STRINGS:
            fb_db.add_log("WARN", f"FB SQLi: {sqli}")
            comm_id = fb_db.record_comment(
                post_id=sqli,
                post_url="https://facebook.com/groups/123",
                post_author=sqli,
                post_text=sqli,
                comment_text=sqli,
                target_group=sqli,
                matched_keyword=sqli,
                image_path=None,
                mode="dry_run",
                status="commented"
            )
            self.assertIsInstance(comm_id, int)
            created_comment_ids.append(comm_id)

        comments = fb_db.get_recent_comments(limit=-1)
        self.assertIsInstance(comments, list)

        # Clean up test rows to avoid polluting production UI tables
        with fb_db._get_connection() as conn:
            for cid in created_comment_ids:
                conn.cursor().execute("DELETE FROM fb_comments WHERE id = ?", (cid,))
            conn.cursor().execute("DELETE FROM fb_logs WHERE message LIKE '%FB SQLi%'")
            conn.commit()

    def test_youtube_database_injection_and_limits(self):
        for sqli in self.SQL_INJECTION_STRINGS:
            yt_db.add_log("INFO", f"YT SQLi: {sqli}")
            msg_id = yt_db.record_chat_message(
                video_id=sqli,
                channel_handle=sqli,
                stream_title=sqli,
                message_text=sqli,
                mode="dry_run",
                status="sent"
            )
            self.assertIsInstance(msg_id, int)

        msgs = yt_db.get_recent_messages(limit=5)
        self.assertIsInstance(msgs, list)

    def test_instagram_database_injection_and_limits(self):
        for sqli in self.SQL_INJECTION_STRINGS:
            ig_db.add_log("INFO", f"IG SQLi: {sqli}")
            comm_id = ig_db.record_comment(
                post_id=sqli,
                post_url="https://instagram.com/p/123",
                post_author=sqli,
                post_caption=sqli,
                comment_text=sqli,
                hashtag=sqli,
                mode="dry_run",
                status="commented"
            )
            self.assertIsInstance(comm_id, int)

        comments = ig_db.get_recent_comments(limit=5)
        self.assertIsInstance(comments, list)


class TestMediaManagerEdgeCases(unittest.TestCase):
    """Test media resolver, directory edge cases, and file scanning."""

    def test_missing_and_corrupt_paths(self):
        resolved = x_mm.resolve_media_path("non_existent_folder_xyz_123")
        self.assertTrue(os.path.isdir(resolved) or resolved.endswith("media"))

        fake_empty = os.path.join(CURRENT_DIR, "tmp_empty_media_test")
        os.makedirs(fake_empty, exist_ok=True)
        try:
            with open(os.path.join(fake_empty, "test.txt"), "w") as f:
                f.write("not an image")
            orig_path = x_mm.config.media_image_path
            x_mm.config.media_image_path = fake_empty
            items = x_mm.list_available_media()
            self.assertEqual(len(items), 0, "Non-image files must be ignored")
        finally:
            x_mm.config.media_image_path = orig_path
            if os.path.exists(os.path.join(fake_empty, "test.txt")):
                os.remove(os.path.join(fake_empty, "test.txt"))
            if os.path.exists(fake_empty):
                os.rmdir(fake_empty)


class TestEnginePacingAndSafetyLimits(unittest.TestCase):
    """Test rate limits, daily caps, and anti-ban cooldown calculations."""

    def test_engine_state_transitions(self):
        from discord_agent.instagram_engine import engine as ig_engine
        from discord_agent.reddit_engine import engine as reddit_engine

        self.assertIn(ig_engine.state, ("stopped", "idle"))
        ig_engine.stop()
        self.assertIn(ig_engine.state, ("stopped", "idle"))

        self.assertIn(reddit_engine.state, ("stopped", "idle"))
        reddit_engine.stop()
        self.assertIn(reddit_engine.state, ("stopped", "idle"))

    def test_daily_cap_and_pacing_parameters(self):
        from discord_agent.x_engine.config import config as x_cfg
        from discord_agent.reddit_engine.config import config as reddit_cfg
        from discord_agent.facebook_engine.config import config as fb_cfg
        from discord_agent.youtube_engine.config import config as yt_cfg
        from discord_agent.instagram_engine.config import config as ig_cfg

        self.assertGreater(x_cfg.daily_comment_limit, 0)
        self.assertGreater(x_cfg.session_comments_limit, 0)

        self.assertGreater(reddit_cfg.daily_comment_limit, 0)
        self.assertEqual(reddit_cfg.daily_post_limit, 0)

        self.assertGreater(fb_cfg.daily_comment_limit, 0)
        self.assertEqual(fb_cfg.daily_post_limit, 0)

        self.assertGreaterEqual(yt_cfg.daily_message_limit, 0)
        self.assertGreater(yt_cfg.cycle_interval_seconds, 0)

        self.assertGreater(ig_cfg.daily_comment_limit, 0)
        self.assertGreater(ig_cfg.session_comments_limit, 0)

    def test_youtube_comment_single_video_dry_run(self):
        """Test YouTube comment_single_video returns structured result with dry_run."""
        from discord_agent.youtube_engine.engine import engine as yt_engine
        res = yt_engine.comment_single_video(
            video_url="https://www.youtube.com/watch?v=sample123",
            comment_text="Watching the 50 EMA bounce on NQ.",
            dry_run=True
        )
        self.assertIsInstance(res, dict)
        self.assertTrue(res.get("success"))
        self.assertEqual(res.get("mode"), "dry_run")
        self.assertIn("Watching the 50 EMA", res.get("comment_text", ""))

    def test_x_post_reply_dry_run_and_follower_guardrail(self):
        """Test X browser_controller post_reply dry-run mode and follower config."""
        from discord_agent.x_engine.browser_controller import browser_controller
        from discord_agent.x_engine.config import config as x_cfg

        self.assertGreaterEqual(x_cfg.max_author_followers, 10000)
        res = browser_controller.post_reply(
            tweet_id="test_tweet_999",
            tweet_url="https://x.com/trader/status/test_tweet_999",
            reply_text="Key liquidity sweep into market open.",
            dry_run=True
        )
        self.assertIsInstance(res, dict)
        self.assertTrue(res.get("success"))
        self.assertEqual(res.get("mode"), "dry_run")

    def test_x_post_reply_verified_author_skip_no_nameerror(self):
        """Regression test: skipping a verified author in post_reply must extract handle cleanly without NameError."""
        from unittest.mock import MagicMock, patch
        from discord_agent.x_engine.browser_controller import BrowserController

        ctrl = BrowserController()
        ctrl.ensure_active = MagicMock(return_value=True)
        ctrl._simulate_reading_dwell = MagicMock()

        verified_badge = MagicMock()
        user_name_elem = MagicMock()
        user_name_elem.inner_text.return_value = "Big Trader\n@big_verified_trader"
        user_name_elem.query_selector.return_value = verified_badge

        main_art = MagicMock()
        main_art.query_selector.side_effect = lambda sel: user_name_elem if "User-Name" in sel else None

        mock_page = MagicMock()
        mock_page.is_closed.return_value = False
        mock_page.query_selector.side_effect = lambda sel: main_art if sel == 'article[data-testid="tweet"]' else None
        ctrl.page = mock_page

        with patch("discord_agent.x_engine.browser_controller.config.skip_verified_accounts", True):
            res = ctrl.post_reply(
                tweet_id="12345",
                tweet_url="https://x.com/big_verified_trader/status/12345",
                reply_text="Clean liquidity sweep setup.",
                dry_run=False
            )
        self.assertFalse(res.get("success"))
        self.assertEqual(res.get("reason"), "verified_author_skipped")
        self.assertIn("@big_verified_trader", res.get("message", ""))

    def test_turso_fast_probe_and_fallback(self):
        """Test Turso socket probe correctly detects unreachable host within timeout."""
        from discord_agent.turso_database import _is_endpoint_reachable
        # Local file URLs return True immediately
        self.assertTrue(_is_endpoint_reachable("file:turso_local.db"))
        # Invalid/unreachable host returns False without hanging
        start = time.time()
        reachable = _is_endpoint_reachable("https://192.0.2.1:9999", timeout=0.5)
        elapsed = time.time() - start
        self.assertFalse(reachable)
        self.assertLess(elapsed, 2.0, "Turso timeout probe must return within 2 seconds")


if __name__ == "__main__":
    unittest.main(verbosity=2)
