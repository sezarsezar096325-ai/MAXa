import requests
import time
import threading
import random
import os
import json
from flask import Flask  # إضافة Flask

# --- إعداد سيرفر الويب للمراقبة ---
app = Flask('')

@app.route('/')
def home():
    return "Bot is alive!"  # هذه الرسالة سيرد بها البوت على UptimeRobot

def run_flask():
    # تشغيل السيرفر على بورت 8080
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    # تشغيل Flask في خيط منفصل (Thread) لكي لا يتوقف البوت الأساسي
    t = threading.Thread(target=run_flask)
    t.start()

# --- الإعدادات الأساسية ---
MAIN_TOKEN = "8522570148:AAGQ26iBQ9cjINI3nileSwPAeeNuafhfgUA"
API_URL = f"https://api.telegram.org/bot{MAIN_TOKEN}"
TOKENS_FILE = "helpers.txt"
CHANNELS_FILE = "channels.txt"
REACTIONS = ["❤️", "🔥", "🥰", "👍", "🤩", "⚡️"]

helper_tokens = []

def load_initial_data():
    global helper_tokens
    if os.path.exists(TOKENS_FILE):
        with open(TOKENS_FILE, "r") as f:
            helper_tokens = [line.strip() for line in f.readlines() if line.strip()]
    if not os.path.exists(CHANNELS_FILE):
        open(CHANNELS_FILE, "w").close()

def save_token_to_file(token):
    with open(TOKENS_FILE, "a") as f:
        f.write(token + "\n")

def get_channels():
    with open(CHANNELS_FILE, "r") as f:
        return [line.strip() for line in f.readlines() if line.strip()]

def fast_react(token, chat_id, message_id):
    url = f"https://api.telegram.org/bot{token}/setMessageReaction"
    payload = {
        "chat_id": chat_id,
        "message_id": message_id,
        "reaction": [{"type": "emoji", "emoji": random.choice(REACTIONS)}]
    }
    try:
        requests.post(url, json=payload, timeout=2)
    except:
        pass

def terminal_input_thread():
    global helper_tokens
    print("⌨️ [واجهة بايثون] جاهزة.. لإضافة توكن جديد، ألصقه هنا واضغط Enter:")
    while True:
        new_token = input().strip()
        if ":" in new_token and len(new_token) > 20:
            if new_token not in helper_tokens:
                helper_tokens.append(new_token)
                save_token_to_file(new_token)
                print(f"✅ تم قبول التوكن بنجاح! الجيش الآن يتكون من {len(helper_tokens)} بوت.")
            else:
                print("⚠️ هذا التوكن موجود مسبقاً.")
        else:
            print("❌ تنسيق التوكن غير صحيح.")

def telegram_bot_thread():
    last_update = 0
    user_states = {}
    
    while True:
        try:
            updates = requests.get(f"{API_URL}/getUpdates?offset={last_update + 1}&timeout=10").json()
            if updates and "result" in updates:
                for update in updates["result"]:
                    last_update = update["update_id"]
                    
                    if "callback_query" in update:
                        call = update["callback_query"]
                        cid = call["message"]["chat"]["id"]
                        if call["data"] == "add_ch":
                            requests.post(f"{API_URL}/sendMessage", {"chat_id": cid, "text": "📥 أرسل يوزر القناة الآن:"})
                            user_states[cid] = "waiting_ch"
                        elif call["data"] == "stats":
                            msg = f"📊 الإحصائيات:\n🤖 جيش البوتات: {len(helper_tokens)}\n📢 القنوات المراقبة: {len(get_channels())}"
                            requests.post(f"{API_URL}/answerCallbackQuery", {"callback_query_id": call["id"], "text": msg, "show_alert": True})

                    if "message" in update:
                        msg = update["message"]
                        cid = msg["chat"]["id"]
                        text = msg.get("text", "")
                        
                        if text == "/start":
                            keyboard = {
                                "inline_keyboard": [
                                    [{"text": "➕ إضافة قناة", "callback_data": "add_ch"}, {"text": "📊 الإحصائيات", "callback_data": "stats"}]
                                ]
                            }
                            requests.post(f"{API_URL}/sendMessage", {"chat_id": cid, "text": "🛠️ لوحة التحكم (إدارة القنوات)", "reply_markup": json.dumps(keyboard)})
                        
                        elif cid in user_states and user_states[cid] == "waiting_ch":
                            with open(CHANNELS_FILE, "a") as f: f.write(text + "\n")
                            requests.post(f"{API_URL}/sendMessage", {"chat_id": cid, "text": f"✅ تم إضافة {text}"})
                            del user_states[cid]

                    if "channel_post" in update:
                        post = update["channel_post"]
                        c_id = post["chat"]["id"]
                        c_user = "@" + post["chat"].get("username", "") if post["chat"].get("username") else str(c_id)
                        
                        if c_user in get_channels() or str(c_id) in get_channels():
                            for token in helper_tokens:
                                threading.Thread(target=fast_react, args=(token, c_id, post["message_id"])).start()

        except: time.sleep(1)

if __name__ == "__main__":
    load_initial_data()
    # 1. تشغيل ميزة البقاء حياً (Flask) لـ UptimeRobot
    keep_alive()
    # 2. تشغيل خيط الإدخال
    threading.Thread(target=terminal_input_thread, daemon=True).start()
    # 3. تشغيل البوت الأساسي
    telegram_bot_thread()
    
