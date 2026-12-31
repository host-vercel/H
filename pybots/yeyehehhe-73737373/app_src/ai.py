import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, ForceReply, ReactionTypeEmoji
import google.generativeai as genai
import threading
import time
import random

TOKEN = "9168594080:AAGjaFhuPCgNouNK0Xczi6TAduyuKofS5mg"
bot = telebot.TeleBot(TOKEN)

user_data = {}

def mask_api(api):
    if len(api) <= 6:
        return api
    return f"{api[:3]}.......{api[-3:]}"

def get_user(uid):
    if uid not in user_data:
        user_data[uid] = {
            "api_key": None,
            "state": None,
            "ai_msg_id": None,
            "expired_flag": False,
            "expired_version": 0,
            "messages": {},
            "opinions": {}
        }
    return user_data[uid]

def start_markup():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("Settings", callback_data="settings"))
    kb.add(InlineKeyboardButton("Developer", url="https://t.me/mkolpw_011"))
    return kb

def settings_markup():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("AI Models", callback_data="ai_models"))
    kb.add(InlineKeyboardButton("Back", callback_data="back_start"))
    return kb

def ai_models_markup():
    kb = InlineKeyboardMarkup()
    kb.row(
        InlineKeyboardButton("Gemini", callback_data="gemini_model"),
        InlineKeyboardButton("Back", callback_data="back_settings")
    )
    return kb

def reply_markup_with_regen(msg_id):
    kb = InlineKeyboardMarkup()
    kb.row(
        InlineKeyboardButton("Regenerate", callback_data=f"regen_{msg_id}"),
        InlineKeyboardButton("Express an opinion", callback_data=f"opinion_{msg_id}")
    )
    return kb

def reply_markup_no_regen(msg_id):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("Express an opinion", callback_data=f"opinion_{msg_id}"))
    return kb

def expired_markup():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("Let's do it!", callback_data="change_api"))
    return kb

def undo_markup():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("Undo", callback_data="undo_api"))
    return kb

def opinion_back_markup(msg_id):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("Back", callback_data=f"op_back_{msg_id}"))
    return kb

def call_gemini(api_key, prompt):
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(prompt)
        if response and response.text:
            return response.text
        return None
    except Exception:
        return None

def expired_loop(chat_id, uid, version):
    u = get_user(uid)
    while u["expired_flag"] and u["expired_version"] == version:
        try:
            msg = bot.send_message(
                chat_id,
                "Warning: Your API key has expired. Please change it or bear the consequences!",
                reply_markup=expired_markup()
            )
            time.sleep(10)
            if not (u["expired_flag"] and u["expired_version"] == version):
                try:
                    bot.delete_message(chat_id, msg.message_id)
                except Exception:
                    pass
                break
            try:
                bot.delete_message(chat_id, msg.message_id)
            except Exception:
                pass
        except Exception:
            time.sleep(10)

def prompt_api_after_delay(chat_id, uid):
    time.sleep(2)
    u = get_user(uid)
    u["state"] = "waiting_api"
    bot.send_message(
        chat_id,
        "Please, Send me your Gemini API key:",
        reply_markup=ForceReply(selective=True)
    )

@bot.message_handler(commands=["start"])
def handle_start(message):
    get_user(message.from_user.id)
    bot.send_message(
        message.chat.id,
        "Your assistant is always with you. Get ready to chat, and more..",
        reply_markup=start_markup()
    )

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    uid = call.from_user.id
    chat_id = call.message.chat.id
    mid = call.message.message_id
    u = get_user(uid)
    data = call.data

    if data == "settings":
        bot.edit_message_text(
            "Your settings are customizable. What are you planning to do today?",
            chat_id,
            mid,
            reply_markup=settings_markup()
        )
    elif data == "back_start":
        bot.edit_message_text(
            "Your assistant is always with you. Get ready to chat, and more..",
            chat_id,
            mid,
            reply_markup=start_markup()
        )
    elif data == "ai_models":
        if u["api_key"]:
            text = f"Current model: Gemini \nAPI key: `{mask_api(u['api_key'])}`"
            bot.edit_message_text(text, chat_id, mid, parse_mode="Markdown", reply_markup=ai_models_markup())
        else:
            text = "Current model: Gemini \nStatus: No API key."
            bot.edit_message_text(text, chat_id, mid, reply_markup=ai_models_markup())
        u["ai_msg_id"] = mid
    elif data == "back_settings":
        bot.edit_message_text(
            "Your settings are customizable. What are you planning to do today?",
            chat_id,
            mid,
            reply_markup=settings_markup()
        )
    elif data == "gemini_model":
        u["ai_msg_id"] = mid
        threading.Thread(target=prompt_api_after_delay, args=(chat_id, uid), daemon=True).start()
    elif data == "change_api":
        u["state"] = "waiting_api"
        bot.edit_message_text(
            "Please, Send me your Gemini API key:",
            chat_id,
            mid,
            reply_markup=undo_markup()
        )
    elif data == "undo_api":
        u["state"] = None
        bot.edit_message_text(
            "Warning: Your API key has expired. Please change it or bear the consequences!",
            chat_id,
            mid,
            reply_markup=expired_markup()
        )
    elif data.startswith("regen_"):
        target_id = int(data.split("_")[1])
        info = u["messages"].get(target_id)
        if not info or not u["api_key"]:
            bot.answer_callback_query(call.id)
            return
        new_resp = call_gemini(u["api_key"], info["prompt"])
        if not new_resp:
            bot.answer_callback_query(call.id)
            return
        info["text"] = new_resp
        info["regenerated"] = True
        try:
            bot.edit_message_text(
                new_resp,
                chat_id,
                mid,
                reply_markup=reply_markup_no_regen(target_id)
            )
        except Exception:
            pass
    elif data.startswith("opinion_"):
        target_id = int(data.split("_")[1])
        u["state"] = f"waiting_opinion_{target_id}"
        u["opinions"][target_id] = mid
        bot.edit_message_text(
            "Give your opinion, user:",
            chat_id,
            mid,
            reply_markup=opinion_back_markup(target_id)
        )
    elif data.startswith("op_back_"):
        target_id = int(data.split("_")[2])
        u["state"] = None
        info = u["messages"].get(target_id)
        if info:
            kb = reply_markup_no_regen(target_id) if info.get("regenerated") else reply_markup_with_regen(target_id)
            bot.edit_message_text(info["text"], chat_id, mid, reply_markup=kb)
    bot.answer_callback_query(call.id)

@bot.message_handler(func=lambda m: True)
def handle_message(message):
    uid = message.from_user.id
    chat_id = message.chat.id
    u = get_user(uid)
    state = u["state"]

    if state == "waiting_api":
        api_key = message.text.strip()
        try:
            bot.delete_message(chat_id, message.message_id)
        except Exception:
            pass
        u["api_key"] = api_key
        u["state"] = None
        u["expired_flag"] = False
        u["expired_version"] += 1
        masked = mask_api(api_key)
        bot.send_message(
            chat_id,
            f"Congratulations, everything is ready! \nAPI key: `{masked}`",
            parse_mode="Markdown"
        )
        if u["ai_msg_id"]:
            try:
                bot.edit_message_text(
                    f"Current model: Gemini \nAPI key: `{masked}`",
                    chat_id,
                    u["ai_msg_id"],
                    parse_mode="Markdown",
                    reply_markup=ai_models_markup()
                )
            except Exception:
                pass
        return

    if state and state.startswith("waiting_opinion_"):
        target_id = int(state.split("_")[2])
        u["state"] = None
        thanks = bot.reply_to(message, "Thank you very much. The opinion was received!")
        def cleanup():
            time.sleep(2)
            try:
                bot.delete_message(chat_id, thanks.message_id)
            except Exception:
                pass
            try:
                bot.delete_message(chat_id, message.message_id)
            except Exception:
                pass
            orig_mid = u["opinions"].get(target_id)
            info = u["messages"].get(target_id)
            if orig_mid and info:
                kb = reply_markup_no_regen(target_id) if info.get("regenerated") else reply_markup_with_regen(target_id)
                try:
                    bot.edit_message_text(info["text"], chat_id, orig_mid, reply_markup=kb)
                except Exception:
                    pass
        threading.Thread(target=cleanup, daemon=True).start()
        return

    if not u["api_key"]:
        try:
            bot.set_message_reaction(chat_id, message.message_id, [ReactionTypeEmoji("👎")])
        except Exception:
            pass
        return

    emoji = random.choice(["👍", "❤️", "👏", "🤝"])
    try:
        bot.set_message_reaction(chat_id, message.message_id, [ReactionTypeEmoji(emoji)])
    except Exception:
        pass

    resp = call_gemini(u["api_key"], message.text)
    if not resp:
        if not u["expired_flag"]:
            u["expired_flag"] = True
            u["expired_version"] += 1
            threading.Thread(target=expired_loop, args=(chat_id, uid, u["expired_version"]), daemon=True).start()
        return

    sent = bot.reply_to(
        message,
        resp,
        reply_markup=reply_markup_with_regen(message.message_id)
    )
    u["messages"][message.message_id] = {
        "prompt": message.text,
        "text": resp,
        "bot_msg_id": sent.message_id,
        "regenerated": False
    }

bot.infinity_polling()
