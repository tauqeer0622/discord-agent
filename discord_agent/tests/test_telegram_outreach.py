import os
import sys
import shutil
import tempfile
import unittest

# Ensure discord_agent is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from telegram_engine.config import TELEGRAM_DAILY_DM_LIMIT
from telegram_engine.outreach_generator import outreach_generator
from telegram_engine import database as tg_db
from telegram_engine.outreach import telegram_outreach_instance

_TG_TEST_TMPDIR = None
_ORIG_TG_DB_PATH = None


def setUpModule():
    """Isolate Telegram outreach SQLite DB to a temp directory during tests."""
    global _TG_TEST_TMPDIR, _ORIG_TG_DB_PATH
    _TG_TEST_TMPDIR = tempfile.mkdtemp(prefix="tg_outreach_test_")
    _ORIG_TG_DB_PATH = tg_db.DB_PATH
    tg_db.DB_PATH = os.path.join(_TG_TEST_TMPDIR, "tg_outreach_test.db")
    tg_db.init_db()


def tearDownModule():
    tg_db.DB_PATH = _ORIG_TG_DB_PATH or tg_db.DB_PATH
    if _TG_TEST_TMPDIR and os.path.exists(_TG_TEST_TMPDIR):
        shutil.rmtree(_TG_TEST_TMPDIR, ignore_errors=True)


class TestTelegramOutreachGenerator(unittest.TestCase):
    """Test 2-step generator safety rules and message synthesis."""

    def test_step1_zero_links_rule(self):
        sample_user = {
            "user_id": "12345678",
            "username": "cryptotrader_sam",
            "first_name": "Sam",
            "source_channel": "Bitcoin & Crypto Signals Hub",
            "intent_tags": "crypto_trader"
        }
        msg1 = outreach_generator.generate_step1_icebreaker(sample_user)
        self.assertIsInstance(msg1, str)
        self.assertGreater(len(msg1), 15)
        # Verify strict zero links rule on Step 1
        self.assertNotIn("http://", msg1.lower())
        self.assertNotIn("https://", msg1.lower())
        self.assertNotIn("t.me/", msg1.lower())
        self.assertNotIn("discord.gg/", msg1.lower())

    def test_strip_urls_safety_filter(self):
        text_with_links = "Hey check out https://t.me/spam_link and http://example.com for more info"
        cleaned = outreach_generator._strip_urls(text_with_links)
        self.assertNotIn("http", cleaned)
        self.assertNotIn("t.me", cleaned)

    def test_step2_invite_synthesis(self):
        sample_user = {
            "user_id": "12345678",
            "username": "cryptotrader_sam",
            "first_name": "Sam",
        }
        test_link = "https://spikesignals.com/vip"
        msg2 = outreach_generator.generate_step2_invite(sample_user, invite_link=test_link)
        self.assertIn(test_link, msg2)
        self.assertIn("Sam", msg2)


class TestTelegramOutreachDatabase(unittest.TestCase):
    """Test outreach audit logging, stats, and record tracking."""

    def test_record_and_update_outreach(self):
        test_uid = "99999999"
        row_id = tg_db.record_tg_outreach(
            user_id=test_uid,
            username="unit_test_trader",
            first_name="Tester",
            source_channel="Test Group",
            intent_tags="test",
            message_1="Hey there! how is trading going?",
            status="sent_step1",
            mode="dry_run"
        )
        self.assertIsInstance(row_id, int)

        # Update to step 2
        updated = tg_db.update_tg_outreach_step2(
            user_id=test_uid,
            message_2="Here is the link: https://spikesignals.com",
            status="sent_step2"
        )
        self.assertTrue(updated)

        # Check stats
        stats = tg_db.get_tg_outreach_stats()
        self.assertIn("daily_limit", stats)
        self.assertEqual(stats["daily_limit"], TELEGRAM_DAILY_DM_LIMIT)

        # Clean up test row
        with tg_db._get_connection() as conn:
            conn.cursor().execute("DELETE FROM tg_outreach WHERE user_id = ?", (test_uid,))
            conn.commit()


class TestTelegramOutreachEngineLifecycle(unittest.TestCase):
    """Test engine status and dry-run execution."""

    def test_engine_status(self):
        status = telegram_outreach_instance.get_status()
        self.assertIn("state", status)
        self.assertIn("daily_limit", status)
        self.assertIn("sent_today", status)

    def test_single_dry_run_execution(self):
        result = telegram_outreach_instance.test_single_dry_run()
        self.assertIsInstance(result, dict)
        self.assertTrue(result.get("success"))
        self.assertEqual(result.get("mode"), "dry_run")
        self.assertIn("step1_icebreaker", result)
        self.assertIn("step2_invite", result)

        # Clean up dry run record from database
        with tg_db._get_connection() as conn:
            conn.cursor().execute("DELETE FROM tg_outreach WHERE status = 'dry_run'")
            conn.commit()


if __name__ == "__main__":
    unittest.main()
