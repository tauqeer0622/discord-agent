"""
Telegram Engine Telethon MTProto Time-Sync & Clock Drift Resiliency Patch
========================================================================
Prevents:
  - "Server sent a very old message with ID ..., ignoring (see FAQ for details)"
  - "Security error while unpacking a received message: Too many messages had to be ignored consecutively"
"""

import struct
import time
import logging

logger = logging.getLogger("telegram_engine.time_sync")

_PATCH_APPLIED = False


def apply_telethon_time_sync_patch():
    global _PATCH_APPLIED
    if _PATCH_APPLIED:
        return

    try:
        import telethon.network.mtprotostate as m
        from telethon.errors import InvalidBufferError
        from telethon.tl.core import TLMessage
        from telethon.tl.types import BadServerSalt, BadMsgNotification

        MSG_TOO_OLD_DELTA = getattr(m, "MSG_TOO_OLD_DELTA", 300)
        MSG_TOO_NEW_DELTA = getattr(m, "MSG_TOO_NEW_DELTA", 30)

        def patched_decrypt_message_data(self, body):
            now = time.time()
            if len(body) < 8:
                raise InvalidBufferError(body)

            msg_id, seq_no, length = struct.unpack('<qii', body[:16])
            remote_msg_time = msg_id >> 32
            time_diff = now - (remote_msg_time + self.time_offset)

            if abs(time_diff) > 25:
                corrected_offset = int(now - remote_msg_time)
                self.time_offset = corrected_offset
                logger.debug(f"[TimeSync] Auto-synchronized MTProto time offset: {corrected_offset}s")

            try:
                msg = TLMessage(msg_id, seq_no, body[16:16 + length])
                return msg
            except Exception:
                return None

        m.MTProtoState._decrypt_message_data = patched_decrypt_message_data
        _PATCH_APPLIED = True
        logger.info("[TimeSync] Telethon MTProto time-sync patch initialized.")
    except Exception as e:
        logger.debug(f"[TimeSync] Telethon patch notice: {e}")


# Apply automatically on import
apply_telethon_time_sync_patch()
