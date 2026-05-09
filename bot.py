# -*- coding: utf-8 -*-

import requests
import time
import schedule
import threading
import logging
import json
import re
from pathlib import Path

# ==================================================
# تنظیمات
# ==================================================

TOKEN = "1703029786:RnuqP1PcOxGa7BL6pcFsIgWMS8MlYpuB-mY"

# کانال عضویت اجباری
CHANNEL_USERNAME = "@mohamsnhdi"

# کانالی که هر 10 دقیقه پیام "آماده‌ام" می‌گیرد
READY_CHANNEL = "@mohamadreza8890"

BASE_URL = f"https://tapi.bale.ai/bot{TOKEN}"

CHATS_FILE = "chats.json"

# ==================================================
# لاگ
# ==================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# ==================================================
# ذخیره گروه‌ها و کانال‌ها
# ==================================================

chats = set()


def load_chats():

    global chats

    if Path(CHATS_FILE).exists():

        try:

            with open(CHATS_FILE, "r", encoding="utf-8") as f:

                chats = set(json.load(f))

        except Exception as e:

            logging.error(f"LOAD ERROR: {e}")


def save_chats():

    try:

        with open(CHATS_FILE, "w", encoding="utf-8") as f:

            json.dump(list(chats), f)

    except Exception as e:

        logging.error(f"SAVE ERROR: {e}")


# ==================================================
# API
# ==================================================

def get_updates(offset=None):

    url = f"{BASE_URL}/getUpdates"

    params = {
        "timeout": 30
    }

    if offset:
        params["offset"] = offset

    try:

        response = requests.get(
            url,
            params=params,
            timeout=35
        )

        return response.json()

    except Exception as e:

        logging.error(f"GET UPDATES ERROR: {e}")

        return {}


def send_message(chat_id, text):

    url = f"{BASE_URL}/sendMessage"

    data = {
        "chat_id": chat_id,
        "text": text
    }

    try:

        requests.post(
            url,
            json=data,
            timeout=15
        )

    except Exception as e:

        logging.error(f"SEND ERROR: {e}")


# ==================================================
# عضویت اجباری
# ==================================================

def is_member(user_id):

    try:

        url = f"{BASE_URL}/getChatMember"

        data = {
            "chat_id": CHANNEL_USERNAME,
            "user_id": user_id
        }

        response = requests.post(
            url,
            json=data,
            timeout=15
        ).json()

        status = response["result"]["status"]

        return status in [
            "member",
            "administrator",
            "creator"
        ]

    except Exception as e:

        logging.error(f"MEMBER ERROR: {e}")

        return False


# ==================================================
# قیمت طلا
# ==================================================

def get_gold_price():

    try:

        url = "https://milli.gold/"

        headers = {
            "User-Agent": "Mozilla/5.0"
        }

        response = requests.get(
            url,
            headers=headers,
            timeout=10
        )

        html = response.text

        prices = re.findall(
            r"\d{2,3},\d{3},\d{3}",
            html
        )

        if not prices:
            return "نامشخص"

        price = prices[0]

        num = int(price.replace(",", ""))

        num = num // 10

        return f"{num:,}"

    except Exception as e:

        logging.error(f"GOLD ERROR: {e}")

        return "نامشخص"


# ==================================================
# قیمت دلار
# ==================================================

def get_dollar_price():

    try:

        url = "https://api.tgju.org/v1/widget/tmp?keys=price_dollar_rl"

        response = requests.get(
            url,
            timeout=10
        ).json()

        price = response["response"]["indicators"]["price_dollar_rl"]["p"]

        return f"{int(price):,}"

    except Exception as e:

        logging.error(f"DOLLAR ERROR: {e}")

        return "نامشخص"


# ==================================================
# متن قیمت‌ها
# ==================================================

def all_prices():

    return (
        "💰 قیمت لحظه‌ای بازار\n\n"
        f"🥇 طلا: {get_gold_price()} تومان\n"
        f"💵 دلار: {get_dollar_price()} تومان"
    )


# ==================================================
# ارسال خودکار قیمت‌ها
# ==================================================

def auto_send_prices():

    logging.info("AUTO PRICE SEND STARTED")

    text = all_prices()

    for chat_id in chats:

        try:

            send_message(chat_id, text)

        except Exception as e:

            logging.error(f"AUTO SEND ERROR: {e}")

    logging.info("AUTO PRICE SEND FINISHED")


# هر 30 دقیقه
schedule.every(30).minutes.do(auto_send_prices)


# ==================================================
# ارسال "آماده‌ام" هر 10 دقیقه
# ==================================================

def send_ready_message():

    send_message(
        READY_CHANNEL,
        "✅ آماده‌ام"
    )

    logging.info("READY MESSAGE SENT")


# هر 10 دقیقه
schedule.every(10).minutes.do(send_ready_message)


# ==================================================
# scheduler
# ==================================================

def run_schedule():

    while True:

        schedule.run_pending()

        time.sleep(1)


# ==================================================
# پردازش پیام‌ها
# ==================================================

def handle_updates(updates):

    for update in updates.get("result", []):

        message = update.get("message")

        if not message:
            continue

        chat = message.get("chat", {})

        chat_id = chat.get("id")

        chat_type = chat.get("type")

        text = message.get("text", "")

        user_id = message.get("from", {}).get("id")

        # ذخیره گروه‌ها و کانال‌ها
        if chat_type in ["group", "supergroup", "channel"]:

            if chat_id not in chats:

                chats.add(chat_id)

                save_chats()

                logging.info(f"CHAT SAVED: {chat_id}")

        # عضویت اجباری فقط در pv
        if chat_type == "private":

            if not is_member(user_id):

                send_message(
                    chat_id,
                    "❌ ابتدا عضو کانال شوید"
                )

                send_message(
                    chat_id,
                    f"🔗 https://ble.ir/{CHANNEL_USERNAME.replace('@', '')}"
                )

                continue

        # استارت
        if text == "/start":

            send_message(
                chat_id,
                "✅ ربات فعال شد\n\n"
                "ربات را در گروه یا کانال ادمین کنید."
            )

        # قیمت طلا
        elif "طلا" in text:

            send_message(
                chat_id,
                f"🥇 قیمت طلا: {get_gold_price()} تومان"
            )

        # قیمت دلار
        elif "دلار" in text:

            send_message(
                chat_id,
                f"💵 قیمت دلار: {get_dollar_price()} تومان"
            )

        # قیمت کامل
        elif "قیمت" in text:

            send_message(
                chat_id,
                all_prices()
            )


# ==================================================
# اجرا
# ==================================================

def main():

    logging.info("BOT STARTED")

    load_chats()

    # اجرای scheduler
    threading.Thread(
        target=run_schedule,
        daemon=True
    ).start()

    offset = None

    while True:

        try:

            updates = get_updates(offset)

            results = updates.get("result", [])

            if results:

                offset = results[-1]["update_id"] + 1

                handle_updates(updates)

        except Exception as e:

            logging.error(f"MAIN ERROR: {e}")

        time.sleep(1)


if __name__ == "__main__":
    main()