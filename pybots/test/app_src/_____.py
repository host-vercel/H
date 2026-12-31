import telebot

# ضع التوكن الخاص ببوتك هنا (تحصل عليه من BotFather)
TOKEN = "8945567542:AAGMRkSVeu61fkZThgPRp7hNYeFS416pYio"
bot = telebot.TeleBot(TOKEN)

@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.reply_to(message, "أهلاً بك")

# تشغيل البوت بشكل مستمر
bot.infinity_polling()
