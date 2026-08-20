# -*- coding: utf-8 -*-
"""
نقطه ورود ربات جمع‌آوری قیمت آهن آلات
"""

import argparse
import logging
import sys

import config
import database
import monitor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("SteelPriceBot")


def main():
    parser = argparse.ArgumentParser(
        description="ربات جمع‌آوری قیمت آهن آلات از کانال‌های تلگرام"
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="elevates all constraints (schedule, holidays) for testing",
    )
    args = parser.parse_args()

    logger.info("🚀 راه‌اندازی ربات فولاد آروین...")
    logger.info(f"   API ID: {config.API_ID}")
    logger.info(f"   Source channels: {len(config.SOURCE_CHANNELS)} کانال")
    logger.info(f"   Destination: {config.DESTINATION_CHANNEL}")
    logger.info(f"   Test mode: {args.test}")

    # init database
    database.init_db()

    # prompt phone number (interactive)
    phone = input("📞 ذخیره شماره‌ی تلگرام (با کد Country): ").strip()
    if not phone:
        logger.error("شماره‌ی تلگرام الزامی است.")
        sys.exit(1)

    bot = monitor.PriceMonitor(
        api_id=config.API_ID,
        api_hash=config.API_HASH,
        phone=phone,
        channels=config.SOURCE_CHANNELS,
        destination=config.DESTINATION_CHANNEL,
        working_start=config.WORKING_START,
        working_end=config.WORKING_END,
        test_mode=args.test,
    )

    try:
        asyncio = __import__("asyncio")
        asyncio.run(bot.run())
    except KeyboardInterrupt:
        logger.info("⛔ ربات متوقف شد.")
    except Exception as e:
        logger.exception(f"💥 خطای غیرمنتظره: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
