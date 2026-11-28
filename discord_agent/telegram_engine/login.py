"""
Interactive CLI Login Helper for Telegram 2-Step DM Outreach Account.
Authorizes and saves the `tg_outreach_session.session` file.
"""

import os
import sys
import asyncio
from telethon import TelegramClient

from telegram_engine.config import (
    TELEGRAM_API_ID,
    TELEGRAM_API_HASH,
    TELEGRAM_PHONE,
    OUTREACH_SESSION_FILE
)


async def main():
    print("=" * 65)
    print("  ✈️ TELEGRAM 2-STEP OUTREACH ACCOUNT AUTHENTICATION")
    print("=" * 65)
    print(f"[*] Outreach Session Path : {OUTREACH_SESSION_FILE}.session")
    print(f"[*] Configured Phone      : {TELEGRAM_PHONE or 'Not set in .env'}")
    print()

    if not TELEGRAM_API_ID or not TELEGRAM_API_HASH:
        print("[!] ERROR: TELEGRAM_API_ID or TELEGRAM_API_HASH missing in .env")
        input("\nPress Enter to exit...")
        sys.exit(1)

    client = TelegramClient(OUTREACH_SESSION_FILE, int(TELEGRAM_API_ID), str(TELEGRAM_API_HASH))
    await client.connect()

    if await client.is_user_authorized():
        me = await client.get_me()
        print(f"[✓] ALREADY AUTHORIZED as: {me.first_name} (@{me.username or me.phone})")
        print("[*] Your outreach session file is active and ready.")
        await client.disconnect()
        input("\nPress Enter to close...")
        return

    phone = TELEGRAM_PHONE
    if not phone:
        phone = input("Enter your Telegram phone number (with country code, e.g. +1... / +91...): ").strip()

    print(f"\n[*] Requesting Telegram login code for {phone}...")
    await client.send_code_request(phone)
    code = input("Enter the login code you received on Telegram: ").strip()

    try:
        await client.sign_in(phone, code)
    except Exception as e:
        if "password" in str(e).lower() or "two-step" in str(e).lower():
            pwd = input("Enter your Telegram 2FA cloud password: ").strip()
            await client.sign_in(password=pwd)
        else:
            print(f"[!] Login failed: {e}")
            await client.disconnect()
            input("\nPress Enter to exit...")
            sys.exit(1)

    me = await client.get_me()
    print()
    print("=" * 65)
    print(f"  [✓] LOGIN SUCCESSFUL! Signed in as: {me.first_name} (@{me.username or me.phone})")
    print(f"  [✓] Session saved: {OUTREACH_SESSION_FILE}.session")
    print("=" * 65)
    await client.disconnect()
    input("\nPress Enter to close this window...")


if __name__ == "__main__":
    asyncio.run(main())
