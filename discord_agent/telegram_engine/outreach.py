import os
import time
import random
import asyncio
import threading
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from telethon import TelegramClient
from telegram_engine import patch_telethon
from telethon.errors import (
    PeerFloodError,
    FloodWaitError,
    UserPrivacyRestrictedError,
    UsernameNotOccupiedError,
    UsernameInvalidError,
    InputUserDeactivatedError,
)

from telegram_engine.config import (
    TELEGRAM_API_ID,
    TELEGRAM_API_HASH,
    OUTREACH_SESSION_FILE,
    TELEGRAM_DAILY_DM_LIMIT,
    TELEGRAM_DM_MIN_DELAY,
    TELEGRAM_DM_MAX_DELAY,
    TELEGRAM_OUTREACH_DRY_RUN,
    TELEGRAM_INVITE_LINK,
    TELEGRAM_AUTO_SEND_STEP2,
)
from telegram_engine.database import (
    init_db,
    log_message,
    get_outreach_eligible_users,
    record_tg_outreach,
    update_tg_outreach_step2,
    get_awaiting_reply_users,
    get_tg_outreach_count_today,
    get_tg_outreach_stats,
)
from telegram_engine.outreach_generator import outreach_generator


class TelegramOutreachEngine:
    """
    Safeguarded 2-Step Telegram DM Outreach Engine for SpikeSignals / BR Axis (15 DMs/day max):
    - Step 1: Sends unique, zero-link icebreaker to @username crypto/trading leads.
    - Step 2: Delivers VIP community link ONLY after the recipient replies (mutual chat).
    - Isolates outreach in `tg_outreach_session.session` so main session never locks.
    - Instant PeerFloodError circuit breaker & 4-8 minute human pacing delays.
    """

    def __init__(self):
        init_db()
        self.state: str = "stopped"  # stopped | running | paused
        self.activity: str = "Idle"
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def get_status(self) -> Dict[str, Any]:
        stats = get_tg_outreach_stats()
        return {
            "state": self.state,
            "activity": self.activity,
            "sent_today": stats["sent_today"],
            "daily_limit": TELEGRAM_DAILY_DM_LIMIT,
            "dry_run": TELEGRAM_OUTREACH_DRY_RUN,
            "invite_link": TELEGRAM_INVITE_LINK,
            "stats": stats,
        }

    def start(self) -> Dict[str, Any]:
        if self.state == "running":
            return {"success": True, "message": "Telegram DM Outreach already running."}

        self._stop_event.clear()
        self.state = "running"
        self.activity = "Starting Telegram DM Outreach..."
        self._thread = threading.Thread(target=self._run_thread, daemon=True, name="TelegramOutreachWorker")
        self._thread.start()
        log_message("INFO", f"Telegram 2-Step DM Outreach started (limit={TELEGRAM_DAILY_DM_LIMIT}/day, dry_run={TELEGRAM_OUTREACH_DRY_RUN}).")
        return {"success": True, "message": "Telegram DM Outreach started."}

    def stop(self) -> Dict[str, Any]:
        self._stop_event.set()
        self.state = "stopped"
        self.activity = "Idle"
        log_message("INFO", "Telegram DM Outreach stopped.")
        return {"success": True, "message": "Telegram DM Outreach stopped."}

    def _sleep_with_cancel(self, seconds: float) -> bool:
        steps = int(seconds * 2)
        for _ in range(steps):
            if self._stop_event.is_set():
                return False
            time.sleep(0.5)
        return True

    def test_single_dry_run(self) -> Dict[str, Any]:
        """Tests picking 1 eligible user and synthesizing Step 1 & Step 2 messages in dry-run mode."""
        candidates = get_outreach_eligible_users(limit=1)
        if not candidates:
            return {"success": False, "message": "No eligible @username leads remaining in telegram_users."}

        user = candidates[0]
        msg1 = outreach_generator.generate_step1_icebreaker(user)
        msg2 = outreach_generator.generate_step2_invite(user)

        record_tg_outreach(
            user_id=user["user_id"],
            username=user.get("username", ""),
            first_name=user.get("first_name", ""),
            source_channel=user.get("source_channel", ""),
            intent_tags=user.get("intent_tags", ""),
            message_1=msg1,
            status="dry_run",
            mode="dry_run",
        )
        log_message("INFO", f"[DRY RUN] Telegram DM preview for @{user.get('username')}: \"{msg1}\"")
        return {
            "success": True,
            "mode": "dry_run",
            "username": user.get("username"),
            "first_name": user.get("first_name"),
            "source_channel": user.get("source_channel"),
            "step1_icebreaker": msg1,
            "step2_invite": msg2,
        }

    def _run_thread(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(self._async_loop())
        except Exception as e:
            log_message("ERROR", f"Telegram Outreach loop error: {str(e)[:150]}")
            self.state = "stopped"
            self.activity = f"Error: {str(e)[:60]}"
        finally:
            try:
                loop.close()
            except Exception:
                pass

    async def _async_loop(self):
        client: Optional[TelegramClient] = None

        if not TELEGRAM_OUTREACH_DRY_RUN:
            if not TELEGRAM_API_ID or not TELEGRAM_API_HASH:
                self.state = "paused"
                self.activity = "Missing TELEGRAM_API_ID/HASH in .env"
                log_message("ERROR", "Missing TELEGRAM_API_ID or TELEGRAM_API_HASH.")
                return

            session_path = f"{OUTREACH_SESSION_FILE}.session"
            if not os.path.exists(session_path):
                self.state = "paused"
                self.activity = "Outreach login required. Run login_telegram_outreach.bat."
                log_message("WARN", "Outreach session missing. Please run login_telegram_outreach.bat first.")
                return

            client = TelegramClient(OUTREACH_SESSION_FILE, int(TELEGRAM_API_ID), str(TELEGRAM_API_HASH))
            await client.connect()
            if not await client.is_user_authorized():
                self.state = "paused"
                self.activity = "Outreach session unauthorized. Run login_telegram_outreach.bat."
                log_message("WARN", "Telegram outreach session unauthorized.")
                await client.disconnect()
                return

        try:
            while not self._stop_event.is_set() and self.state == "running":
                # 1. Check Step 2 Replies (send invite link to anyone who replied to Step 1)
                if not TELEGRAM_OUTREACH_DRY_RUN and client and TELEGRAM_AUTO_SEND_STEP2:
                    await self._check_and_send_step2(client)

                # 2. Check Daily Cold DM Cap (15/day)
                sent_today = get_tg_outreach_count_today()
                if sent_today >= TELEGRAM_DAILY_DM_LIMIT:
                    now = datetime.now(timezone.utc)
                    secs_until_midnight = ((24 - now.hour - 1) * 3600) + ((60 - now.minute - 1) * 60) + (60 - now.second) + 300
                    hrs = secs_until_midnight // 3600
                    mins = (secs_until_midnight % 3600) // 60
                    self.activity = f"Daily Step 1 cap reached ({sent_today}/{TELEGRAM_DAILY_DM_LIMIT}). Monitoring Step 2 replies ({hrs}h {mins}m until reset)..."
                    # Sleep in 60-second intervals so incoming Step 2 replies continue to be checked and delivered
                    if not self._sleep_with_cancel(60):
                        break
                    continue

                # 3. Fetch next eligible @username candidate from the 33k+ trading audience
                candidates = get_outreach_eligible_users(limit=3)
                if not candidates:
                    self.activity = "No eligible @username leads remaining. Waiting 10 mins..."
                    if not self._sleep_with_cancel(600):
                        break
                    continue

                for user in candidates:
                    if self._stop_event.is_set() or self.state != "running":
                        break
                    if get_tg_outreach_count_today() >= TELEGRAM_DAILY_DM_LIMIT:
                        break

                    username = user.get("username", "").lstrip("@")
                    if not username:
                        continue

                    msg1 = outreach_generator.generate_step1_icebreaker(user)

                    if TELEGRAM_OUTREACH_DRY_RUN:
                        self.activity = f"[DRY RUN] Synthesized Step 1 DM for @{username}"
                        record_tg_outreach(
                            user_id=user["user_id"],
                            username=username,
                            first_name=user.get("first_name", ""),
                            source_channel=user.get("source_channel", ""),
                            intent_tags=user.get("intent_tags", ""),
                            message_1=msg1,
                            status="dry_run",
                            mode="dry_run",
                        )
                        log_message("INFO", f"[DRY RUN] Would DM @{username}: \"{msg1}\"")
                        delay = random.randint(15, 30)
                        if not self._sleep_with_cancel(delay):
                            break
                        continue

                    # Live MTProto Step 1 Send
                    self.activity = f"Sending Step 1 icebreaker to @{username}..."
                    try:
                        await client.send_message(username, msg1)
                        record_tg_outreach(
                            user_id=user["user_id"],
                            username=username,
                            first_name=user.get("first_name", ""),
                            source_channel=user.get("source_channel", ""),
                            intent_tags=user.get("intent_tags", ""),
                            message_1=msg1,
                            status="sent_step1",
                            mode="live",
                        )
                        new_count = get_tg_outreach_count_today()
                        log_message("SUCCESS", f"✅ Sent Step 1 DM to @{username} ({new_count}/{TELEGRAM_DAILY_DM_LIMIT} today)")

                        delay = random.randint(TELEGRAM_DM_MIN_DELAY, TELEGRAM_DM_MAX_DELAY)
                        self.activity = f"Cooldown: waiting {delay // 60}m {delay % 60}s before next DM..."
                        if not self._sleep_with_cancel(delay):
                            break

                    except PeerFloodError:
                        err = "🛑 PeerFloodError from Telegram! Stopping outreach immediately to protect account."
                        log_message("ERROR", err)
                        record_tg_outreach(
                            user_id=user["user_id"],
                            username=username,
                            first_name=user.get("first_name", ""),
                            source_channel=user.get("source_channel", ""),
                            intent_tags=user.get("intent_tags", ""),
                            message_1=msg1,
                            status="peer_flood",
                            mode="live",
                            error_message="PeerFloodError triggered",
                        )
                        self.state = "paused"
                        self.activity = "CIRCUIT BREAKER: PeerFloodError detected. Paused."
                        return

                    except FloodWaitError as fw:
                        log_message("WARN", f"Telegram FloodWaitError: {fw.seconds}s required.")
                        if fw.seconds > 300:
                            self.state = "paused"
                            self.activity = f"Paused due to FloodWait ({fw.seconds}s)"
                            return
                        if not self._sleep_with_cancel(fw.seconds + 15):
                            break

                    except (UserPrivacyRestrictedError, UsernameNotOccupiedError, UsernameInvalidError, InputUserDeactivatedError) as pe:
                        err_name = type(pe).__name__
                        record_tg_outreach(
                            user_id=user["user_id"],
                            username=username,
                            first_name=user.get("first_name", ""),
                            source_channel=user.get("source_channel", ""),
                            intent_tags=user.get("intent_tags", ""),
                            message_1=msg1,
                            status="privacy_restricted",
                            mode="live",
                            error_message=err_name,
                        )
                        log_message("INFO", f"Skipped @{username} ({err_name})")
                        await asyncio.sleep(random.uniform(3.0, 6.0))

                    except Exception as ex:
                        record_tg_outreach(
                            user_id=user["user_id"],
                            username=username,
                            first_name=user.get("first_name", ""),
                            source_channel=user.get("source_channel", ""),
                            intent_tags=user.get("intent_tags", ""),
                            message_1=msg1,
                            status="failed",
                            mode="live",
                            error_message=str(ex)[:120],
                        )
                        log_message("WARN", f"Failed DM to @{username}: {str(ex)[:100]}")
                        await asyncio.sleep(random.uniform(5.0, 10.0))

        finally:
            if client:
                try:
                    await client.disconnect()
                except Exception:
                    pass
            if self.state != "paused":
                self.state = "stopped"
                self.activity = "Idle"

    async def _check_and_send_step2(self, client: TelegramClient):
        """Checks if any Step 1 recipient replied, and delivers Step 2 with the VIP invite link."""
        awaiting = get_awaiting_reply_users(limit=20)
        for row in awaiting:
            if self._stop_event.is_set() or self.state != "running":
                break
            username = (row.get("username") or "").lstrip("@")
            if not username:
                continue

            # Parse sent_at timestamp to ensure we only count replies sent AFTER our Step 1 DM
            sent_at_dt = None
            sent_at_str = row.get("sent_at")
            if sent_at_str:
                try:
                    sent_at_dt = datetime.strptime(sent_at_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
                except Exception:
                    pass

            try:
                msgs = await client.get_messages(username, limit=6)
                incoming_replies = []
                for m in msgs:
                    if not getattr(m, "out", True):
                        m_date = getattr(m, "date", None)
                        if sent_at_dt and m_date:
                            if m_date <= sent_at_dt:
                                continue
                        incoming_replies.append(m)

                if incoming_replies:
                    # Sort incoming by date descending (latest first)
                    latest_reply = incoming_replies[0]
                    reply_text = (getattr(latest_reply, "text", "") or getattr(latest_reply, "message", "") or "").lower().strip()

                    # Anti-Spam / Opt-Out check: Do not send invite if recipient expressed disinterest or hostility
                    opt_out_triggers = [
                        "stop", "unsubscribe", "remove", "not interested", "scam",
                        "spam", "fuck", "block", "leave me alone", "dont message",
                        "don't message", "report", "fake", "stfu", "cancel"
                    ]
                    is_opt_out = any(neg in reply_text for neg in opt_out_triggers) or reply_text in ["no", "nope", "nah", "pass"]

                    if is_opt_out:
                        update_tg_outreach_step2(row["user_id"], "[User Opted Out]", status="opted_out")
                        log_message("INFO", f"🛑 @{username} opted out ('{reply_text[:40]}'). Step 2 invite omitted.")
                        continue

                    # Deliver Step 2 VIP invite link
                    msg2 = outreach_generator.generate_step2_invite(row)
                    await client.send_message(username, msg2)
                    update_tg_outreach_step2(row["user_id"], msg2, status="sent_step2")
                    log_message("SUCCESS", f"🔗 @{username} replied ('{reply_text[:30]}')! Delivered Step 2 VIP invite link.")
                    await asyncio.sleep(random.uniform(15.0, 30.0))
            except PeerFloodError:
                self.state = "paused"
                self.activity = "CIRCUIT BREAKER: PeerFloodError during Step 2."
                log_message("ERROR", "🛑 PeerFloodError during Step 2. Paused immediately.")
                return
            except Exception as e:
                log_message("WARN", f"Step 2 check error for @{username}: {str(e)[:80]}")


telegram_outreach_instance = TelegramOutreachEngine()
