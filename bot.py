import os
import requests
import telebot

BOT_TOKEN = "9204106685:AAGtm7DjvdjW77zqNdCAUwgHYTGN9O2h774"
ALLOWED_USER_ID = 1839969731

bot = telebot.TeleBot(BOT_TOKEN)


def is_owner(message):
  return message.from_user is not None and message.from_user.id == ALLOWED_USER_ID


@bot.message_handler(commands=["start"])
def start_cmd(message):
  if not is_owner(message):
    bot.reply_to(message, "මෙය මගේ personal bot කෙනෙක් පමණි.")
    return
  bot.reply_to(
      message,
      "Bot ready! Direct download link එකක් (උදා: .zip, .mp4, .pdf) එවන්න.",
  )


@bot.message_handler(func=lambda m: True)
def handle_url(message):
  if not is_owner(message):
    return

  url = message.text.strip()
  if not (url.startswith("http://") or url.startswith("https://")):
    bot.reply_to(
        message, "කරුණාකර http:// හෝ https:// වලින් පටන් ගන්නා link එකක් එවන්න."
    )
    return

  status = bot.reply_to(message, "Link එකෙන් file එක ගනිමින් පවතී...")
  raw_name = url.split("/")[-1].split("?")[0] or "file.bin"
  temp_file = f"tmp_{message.message_id}_{raw_name}"

  try:
    with requests.get(url, stream=True, timeout=60) as resp:
      resp.raise_for_status()
      with open(temp_file, "wb") as f:
        for chunk in resp.iter_content(chunk_size=8192):
          if chunk:
            f.write(chunk)

    bot.edit_message_text(
        "Telegram එකට upload කරමින් පවතී...",
        chat_id=message.chat.id,
        message_id=status.message_id,
    )
    with open(temp_file, "rb") as f:
      bot.send_document(message.chat.id, f, visible_file_name=raw_name)

    bot.delete_message(message.chat.id, status.message_id)
  except Exception as err:
    bot.edit_message_text(
        f"Error එකක් ආවා: {err}",
        chat_id=message.chat.id,
        message_id=status.message_id,
    )
  finally:
    if os.path.exists(temp_file):
      os.remove(temp_file)


print("Bot is running...")
bot.infinity_polling(skip_pending=True)