# -*- coding: utf-8 -*-
"""
مئنتور 수신 нового сообщений از کانال‌های مرجع
با استفاده از کتابخانه Telethon (MTProto)
"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict
from telethon import TelegramClient, events
from telethon.tl.types import Message
from telethon.errors import ChannelPrivateError

import config
import database
import parser as price_parser

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("SteelPriceBot")


class PriceMonitor:
    def __init__(self,
                 api_id: int,
                 api_hash: str,
                 phone: str,
                 channels: List[str],
                 destination: str,
                 working_start: int = config.WORKING_START,
                 working_end: int = config.WORKING_END,
                 test_mode: bool = False,
                 ):
        self.api_id = api_id
        self.api_hash = api_hash
        self.phone = phone
        self.channels = channels
        self.destination = destination
        self.working_start = working_start
        self.working_end = working_end
        self.test_mode = test_mode
        self.client: Optional[TelegramClient] = None

    # ─── Helper: are we inside working hours? (Tehran time) ───

    def _is_working_hours(self) -> bool:
        if self.test_mode:
            return True  # in test mode, ignore schedule
        now = datetime.now(timezone.utc) + timedelta(hours=3, minutes=30)
        h = now.hour + now.minute / 60
        return self.working_start <= h < self.working_end

    def _is_friday_or_holiday(self) -> bool:
        """شناسایی جمعه و تعطیلات رسمی (ساده)"""
        if self.test_mode:
            return False
        tehran_now = datetime.now(timezone.utc) + timedelta(hours=3, minutes=30)
        weekday = tehran_now.weekday()  # Monday=0 ... Sunday=6
        # Friday = 4
        if weekday == 4:
            return True
        # TODO: load Iranian holidays calendar
        return False

    # ─── Message handler ───────────────────────────────────────

    async def on_new_message(self, event: events.NewMessage.Event):
        """Callback when a new message arrives in a source channel."""
        msg: Message = event.message
        channel = await event.get_chat()
        channel_title = channel.title if channel else "Unknown"
        channel_username = channel.username if channel else ""

        logger.info(
            f"📨 New message from {channel_title} "
            f"(@{checkpoint_username}) id={msg.id}"
        )

        # skip if offline
        if msg.service:
            return

        # skip media-only (no text)
        text = msg.text or ""
        if not text.strip():
            logger.info("   (no text content – skipping)")
            return

        # calculate content hash
        content_hash = price_parser.compute_content_hash(
            text, channel_username, msg.id
        )

        # check duplicate
        if database.is_processed(content_hash):
            logger.info("   (duplicate – skipping)")
            return

        # check if inside working hours and not Friday
        if not self._is_working_hours() or self._is_friday_or_holiday():
            logger.info("   (outside working hours / Friday – queuing)")
            # In production, you could queue it for later.
            # For now, we skip silently.
            await database.mark_processed(
                channel=channel_username,
                msg_id=msg.id,
                msg_date=msg.date.isoformat(),
                content_hash=content_hash,
                status="waiting",
            )
            return

        # Parse the message
        try:
            price_lines = price_parser.extract_price_lines(text)
        except Exception as e:
            logger.error(f"   Parse error: {e}")
            await database.mark_processed(
                channel=channel_username,
                msg_id=msg.id,
                msg_date=msg.date.isoformat(),
                content_hash=content_hash,
                status="error",
            )
            return

        if not price_lines:
            logger.info("   (no valid price lines found – skipping)")
            await database.mark_processed(
                channel=channel_username,
                msg_id=msg.id,
                msg_date=msg.date.isoformat(),
                content_hash=content_hash,
                status="no_data",
            )
            return

        # Extract date and time from message
        msg_date = price_parser.extract_jalali_date(text)
        msg_time = price_parser.parse_working_hours(text)

        # Publish
        try:
            post_text = self._format_post(
                channel_title=channel_title,
                channel_username=channel_username,
                date=msg_date,
                time=msg_time,
                price_lines=price_lines,
            )
            await self.client.send_message(self.destination, post_text)
            logger.info(f"   ✅ Published to {self.destination}")
            await database.mark_published(content_hash)
        except Exception as e:
            logger.error(f"   Publish error: {e}")
            await database.mark_processed(
                channel=channel_username,
                msg_id=msg.id,
                msg_date=msg.date.isoformat(),
                content_hash=content_hash,
                status="error",
            )

    def _format_post(self,
                     channel_title: str,
                     channel_username: str,
                     date: str,
                     time: Optional[str],
                     price_lines: List[Dict],
                     ) -> str:
        """Format a post according to the required template."""
        parts = [
            "📊 لیست قیمت مقاطع فولادی",
            "",
            f"📅 تاریخ: {date}",
        ]
        if time:
            parts.append(f"⏰ ساعت بروزرسانی: {time}")
        else:
            parts.append("⏰ ساعت بروزرسانی: —")

        parts += [
            "",
            "🏭 مرجع قیمت:",
            channel_title,
            f"@{channel_username}",
            "",
            "━━━━━━━━━━━━━━",
            "",
        ]

        # Group by product category
        grouped: Dict[str, List[Dict]] = {}
        for pl in price_lines:
            cat = pl["name"]
            grouped.setdefault(cat, []).append(pl)

        for category, items in grouped.items():
            # Persian category label (e.g. 🔩 میلگرد)
            emoji_map = {
                "میلگرد": "🔩",
                "تیرآهن": "🏗",
                "نبشی": "🔧",
                "ناودانی": "⚓",
                "پروفیل": "📐",
                "قطری": "🔘",
                "ورق": "🥩",
            }
            emoji = emoji_map.get(category, "📦")
            parts.append(f"{emoji} {category}")
            parts.append("")

            for item in items:
                size_str = f"سایز: {item['size']}" if item["size"] else ""
                factory_str = f"کارخانه: {item['factory']}" if item["factory"] else ""
                sep = " | " if size_str and factory_str else ""
                line = f"• {item['name']}"
                if size_str:
                    line += f" | {size_str}"
                if factory_str:
                    line += sep + factory_str
                line += f"\nقیمت: {item['price']:,} تومان"
                parts.append(line)
                parts.append("")

            parts.append("━━━━━━━━━━━━━━")
            parts.append("")

        parts += [
            "📌 قیمت‌ها بر اساس dernier اعلام مرجع درج شده‌اند.",
            "📌 ثبت سفارش پس از تأیید نهایی قیمت انجام می‌شود.",
            "",
            "✅ " + config.COMPANY_NAME,
            "",
        ]

        for branch_name, phones in config.BRANCHES:
            parts.append(f"📍 {branch_name}")
            for ph in phones:
                parts.append(f"☎️ {ph}")
            parts.append("")

        return "\n".join(parts)

    # ─── Main loop ──────────────────────────────────────────────

    async def run(self):
        """Start monitoring."""
        self.client = TelegramClient(
            f"steel_price_bot_{self.phone}",
            self.api_id,
            self.api_hash,
        )

        await self.client.start(phone=self.phone)

        logger.info("📡 Connecting to channels...")
        for ch in self.channels:
            try:
                entity = await self.client.get_entity(ch)
                logger.info(f"  ✅ {ch} — {entity.title}")
            except ChannelPrivateError:
                logger.warning(f"  ⚠️ Could not access {ch} (private?)")
            except Exception as e:
                logger.error(f"  ❌ {ch}: {e}")

        logger.info("👂 Listening for new messages...")
        self.client.add_event_handler(
            events.NewMessage(chats=self.channels), self.on_new_message
        )

        await self.client.run_until_disconnected()
