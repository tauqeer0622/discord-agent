"""
run_standalone.py - 1-Click Autonomous YouTube Live Chat & SpikeSignals Promo Runner

Launches the multi-tab live stream chat engine directly in the console with
live telemetry, safety monitors, and active stream room status.
"""

import os
import sys
import time
import signal
import logging

# Ensure UTF-8 console output on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Ensure package root is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from youtube_engine.config import config
from youtube_engine.engine import engine
from youtube_engine.database import get_messages_today_count, get_stats, add_log


def print_banner():
    print("=" * 70)
    print("  ⚡ SPIKESIGNALS — YOUTUBE LIVE CHAT AUTONOMOUS ENGINE ⚡")
    print("=" * 70)
    print(f"  Brand:             {config.company_name}")
    print(f"  Discovery Mode:    {config.discovery_mode.upper()} (Worldwide Live Search Across YouTube)")
    print(f"  Global Keywords:   {', '.join(config.global_keywords[:4])}...")
    print(f"  Target Channels:   {len(config.target_channels)} Verified Trading Channels (Hybrid)")
    print(f"  Max Concurrent:    {config.max_concurrent_streams} Simultaneous Live Streams")
    print(f"  Target Stagger:    {config.cycle_interval_seconds}s cycle (~60s per live chatroom)")
    print(f"  Continuous Mode:   {'UNLIMITED (Runs until stream ends)' if config.daily_message_limit == 0 else f'{config.daily_message_limit}/day'}")
    print(f"  Circuit Breaker:   {'ACTIVE (ejects after ' + str(config.circuit_breaker_max_fails) + ' fails)' if config.circuit_breaker_enabled else 'OFF'}")
    print(f"  Micro-Breather:    Every {config.breather_every_n_messages} msgs ({config.breather_min_seconds}-{config.breather_max_seconds}s pause)")
    print(f"  Browser Profile:   {config.browser_data_dir}")
    print("=" * 70)
    print()


def main():
    print_banner()

    print("[*] Starting YouTube Autonomous Multi-Tab Engine...")
    success = engine.start()
    if not success:
        print("❌ Failed to start YouTube engine. Check logs for details.")
        sys.exit(1)

    print("✅ Engine started successfully!")
    print("   Press Ctrl+C at any time to safely shut down all active stream tabs.")
    print("-" * 70)

    def handle_exit(sig, frame):
        print("\n\n[*] Shutting down YouTube Engine and closing open tabs...")
        engine.stop()
        print("[*] Engine cleanly stopped. Goodbye!")
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_exit)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, handle_exit)

    last_active_count = -1
    cycle = 0

    try:
        while True:
            time.sleep(5)
            cycle += 1
            status = engine.get_status()
            active_streams = status.get("active_streams", [])
            state = status.get("state", "unknown")
            activity = status.get("activity", "")
            msgs_today = status.get("messages_today", 0)
            safety = status.get("safety", {})

            # Print periodic heartbeat every ~15 seconds or on stream change
            if cycle % 3 == 0 or len(active_streams) != last_active_count:
                last_active_count = len(active_streams)
                v_guard = "🚨 ACTIVE" if safety.get("velocity_guard_active") else "NORMAL"
                breather_cnt = safety.get("messages_since_breather", 0)

                print(
                    f"\n[{time.strftime('%H:%M:%S')}] State: {state.upper()} | "
                    f"Live Tabs: {len(active_streams)}/{config.max_concurrent_streams} | "
                    f"Promos Sent Today: {msgs_today} | "
                    f"Breather: {breather_cnt}/{config.breather_every_n_messages} | "
                    f"Guard: {v_guard}"
                )
                print(f"   Status: {activity}")

                if active_streams:
                    print("   Active Streaming Rooms:")
                    for idx, s in enumerate(active_streams, 1):
                        print(
                            f"     {idx}. {s.get('channel_name')} | "
                            f"Title: {s.get('stream_title')[:45]} | "
                            f"Msgs: {s.get('messages_sent', 0)}"
                        )

    except KeyboardInterrupt:
        handle_exit(None, None)


if __name__ == "__main__":
    main()

