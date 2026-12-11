import asyncio
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import requests
import telebot
from telethon import TelegramClient
from telethon.sessions import StringSession


class _HealthHandler(BaseHTTPRequestHandler):

  def do_GET(self):
    self.send_response(200)
    self.end_headers()
    self.wfile.write(b"OK")

  def log_message(self, format, *args):
    pass


def _start_port_server():
  port = int(os.environ.get("PORT", 10000))
  server = HTTPServer(("0.0.0.0", port), _HealthHandler)
  threading.Thread(target=server.serve_forever, daemon=True).start()


_start_port_server()

BOT_TOKEN = os.environ.get(
    "BOT_TOKEN", "9204106685:AAGtm7DjvdjW77zqNdCAUwgHYTGN9O2h774"
)
ALLOWED_USER_ID = int(os.environ.get("ALLOWED_USER_ID", "1839969731"))

API_ID = int(os.environ.get("API_ID", "0"))
API_HASH = os.environ.get("API_HASH", "")
SESSION_STRING = os.environ.get("SESSION_STRING", "")

bot = telebot.TeleBot(BOT_TOKEN)
MAX_BOT_API_SIZE = 49 * 1024 * 1024  # 49MB


def is_owner(message):
  return message.from_user is not None and message.from_user.id == ALLOWED_USER_ID


async def _upload_via_telethon(file_path, caption_name):
  async with TelegramClient(
      StringSession(SESSION_STRING), API_ID, API_HASH
  ) as client:
    await client.send_file(
        "me",
        file_path,
        caption=f"Uploaded: {caption_name}",
        force_document=True,
    )


def upload_large_file(file_path, caption_name):
  loop = asyncio.new_event_loop()
  asyncio.set_event_loop(loop)
  try:
    loop.run_until_complete(_upload_via_telethon(file_path, caption_name))
  finally:
    loop.close()


@bot.message_handler(commands=["start"])
def start_cmd(message):
  if not is_owner(message):
    bot.reply_to(message, "මෙය මගේ personal bot කෙනෙක් පමණි.")
    return
  bot.reply_to(
      message,
      "Bot ready! Direct download link එකක් එවන්න (50MB+ files Saved Messages"
      " වලට upload වේ).",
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
    with requests.get(url, stream=True, timeout=120) as resp:
      resp.raise_for_status()
      with open(temp_file, "wb") as f:
        for chunk in resp.iter_content(chunk_size=1024 * 256):
          if chunk:
            f.write(chunk)

    file_size = os.path.getsize(temp_file)
    size_mb = file_size / (1024 * 1024)

    if file_size <= MAX_BOT_API_SIZE:
      bot.edit_message_text(
          f"Telegram එකට upload කරමින් පවතී ({size_mb:.1f} MB)...",
          chat_id=message.chat.id,
          message_id=status.message_id,
      )
      with open(temp_file, "rb") as f:
        bot.send_document(message.chat.id, f, visible_file_name=raw_name)
      bot.delete_message(message.chat.id, status.message_id)
    else:
      if not (API_ID and API_HASH and SESSION_STRING):
        bot.edit_message_text(
            "50MB ට වැඩි file එකක්. Render Environment Variables වල API_ID,"
            " API_HASH, SESSION_STRING check කරන්න.",
            chat_id=message.chat.id,
            message_id=status.message_id,
        )
        return

      bot.edit_message_text(
          f"ලොකු file එකක් ({size_mb:.1f} MB). ඔයාගේ Saved Messages වලට"
          " upload කරමින් පවතී...",
          chat_id=message.chat.id,
          message_id=status.message_id,
      )
      upload_large_file(temp_file, raw_name)
      bot.edit_message_text(
          f"✅ සාර්ථකයි! ({size_mb:.1f} MB) ඔයාගේ Telegram **Saved Messages**"
          " check කරන්න.",
          chat_id=message.chat.id,
          message_id=status.message_id,
      )

  except Exception as err:
    bot.edit_message_text(
        f"Error එකක් ආවා: {err}",
        chat_id=message.chat.id,
        message_id=status.message_id,
    )
  finally:
    if os.path.exists(temp_file):
      os.remove(temp_file)


if __name__ == "__main__":
  bot.infinity_polling(skip_pending=True)
