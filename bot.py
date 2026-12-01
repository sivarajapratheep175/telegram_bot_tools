
import os
import asyncio
import shutil
import uuid
import img2pdf
import qrcode
import yt_dlp

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
)

from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    PicklePersistence,
    filters,
)
from telegram.request import HTTPXRequest


TOKEN = os.environ["BOT_TOKEN"]


# ---------- TEXTS ----------

TEXTS = {
    "ta": {
        "lang_set": "மொழி தமிழ் ஆக அமைக்கப்பட்டது ✅",
        "welcome": "வணக்கம்! 👋\nகீழே உள்ள பொத்தான்களில் ஒன்றைத் தேர்ந்தெடுங்கள்:",

        "btn_pdf": "📄 PDF உருவாக்க",
        "btn_qr": "🔳 QR உருவாக்க",
        "btn_mp3": "🎵 MP3 பதிவிறக்க",
        "btn_social": "📥 Social பதிவிறக்க",
        "btn_lang": "🌐 மொழி",

        "pdf_ask": "📄 PDF உருவாக்க, உங்கள் படங்களை (ஒன்று அல்லது பல) அனுப்புங்கள்.\nஅனுப்பி முடிந்ததும் வரும் பொத்தானை அழுத்துங்கள்.",
        "qr_ask": "🔳 QR ஆக மாற்ற வேண்டிய text அல்லது link-ஐ அனுப்புங்கள்.",
        "mp3_ask": "🎵 பாடல் பெயர் அல்லது YouTube link-ஐ அனுப்புங்கள்.\nஎடுத்துக்காட்டு: Kadhal Sadugudu",
        "social_ask": "📥 Instagram Reel/Post/Carousel/Story/Highlight அல்லது TikTok link-ஐ அனுப்புங்கள்.\nகிடைக்கும் public content மட்டும் பதிவிறக்கப்படும்.",

        "img_added": "படம் {n} சேர்க்கப்பட்டது ✅\nமேலும் அனுப்பலாம், அல்லது கீழே அழுத்துங்கள்:",

        "make_pdf_btn": "✅ PDF உருவாக்கு",
        "clear_btn": "🗑 அழி",

        "no_images": "முதலில் படங்களை அனுப்புங்கள்.",
        "cleared": "அழிக்கப்பட்டது.",

        "downloading": "பதிவிறக்குகிறது... காத்திருங்கள் ⏳",
        "too_big": "கோப்பு 50 MB-ஐ விட பெரியது, அனுப்ப முடியாது.",

        "error": "பிழை: {e}",
        "unknown": "புரியவில்லை 😕 கீழே உள்ள பொத்தான்களில் ஒன்றை அழுத்துங்கள்.",
    },

    "en": {
        "lang_set": "Language set to English ✅",
        "welcome": "Hello! 👋\nChoose one of the buttons below:",

        "btn_pdf": "📄 Make PDF",
        "btn_qr": "🔳 Make QR",
        "btn_mp3": "🎵 Download MP3",
        "btn_social": "📥 Social Download",
        "btn_lang": "🌐 Language",

        "pdf_ask": "📄 To make a PDF, send your images (one or many).\nWhen done, press the button that appears.",
        "qr_ask": "🔳 Send the text or link you want as a QR code.",
        "mp3_ask": "🎵 Send a song name or a YouTube link.\nExample: Kadhal Sadugudu",
        "social_ask": "📥 Send an Instagram Reel/Post/Carousel/Story/Highlight or TikTok link.\nOnly publicly available content can be downloaded.",

        "img_added": "Image {n} added ✅\nSend more, or press below:",

        "make_pdf_btn": "✅ Make PDF",
        "clear_btn": "🗑 Clear",

        "no_images": "Please send some images first.",
        "cleared": "Cleared.",

        "downloading": "Downloading... please wait ⏳",
        "too_big": "File is bigger than 50 MB, cannot send.",

        "error": "Error: {e}",
        "unknown": "I didn't understand 😕 Please press one of the buttons below.",
    },
}


# ---------- LANGUAGE TEXT HELPER ----------

def tr(context, key, **kw):
    lang = context.user_data.get("lang", "ta")
    return TEXTS[lang][key].format(**kw)


# ---------- MAIN MENU ----------

def menu_keyboard(context):
    lang = context.user_data.get("lang", "ta")
    t = TEXTS[lang]

    return ReplyKeyboardMarkup(
        [
            [t["btn_pdf"], t["btn_qr"]],
            [t["btn_mp3"], t["btn_social"]],
            [t["btn_lang"]],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


# ---------- START / LANGUAGE ----------

async def ask_language(update: Update, context: ContextTypes.DEFAULT_TYPE):

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("தமிழ்", callback_data="lang_ta"),
            InlineKeyboardButton("English", callback_data="lang_en"),
        ]
    ])

    await update.effective_message.reply_text(
        "மொழியைத் தேர்ந்தெடுங்கள் / Choose your language:",
        reply_markup=keyboard,
    )


async def language_chosen(update: Update, context: ContextTypes.DEFAULT_TYPE):

    q = update.callback_query
    await q.answer()

    context.user_data["lang"] = q.data.split("_")[1]

    # Preserve existing images when changing language.
    context.user_data.setdefault("images", [])

    context.user_data["mode"] = None

    await q.edit_message_text(
        tr(context, "lang_set")
    )

    await q.message.reply_text(
        tr(context, "welcome"),
        reply_markup=menu_keyboard(context),
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.effective_message.reply_text(
        tr(context, "welcome"),
        reply_markup=menu_keyboard(context),
    )


# ---------- PDF ----------

async def handle_image(update: Update, context: ContextTypes.DEFAULT_TYPE):

    msg = update.message

    if msg.document and msg.document.mime_type.startswith("image/"):
        tg_file = await msg.document.get_file()

    elif msg.photo:
        tg_file = await msg.photo[-1].get_file()

    else:
        return

    context.user_data["mode"] = "pdf"

    images = context.user_data.setdefault("images", [])

    path = f"{msg.chat_id}_{len(images)}.img"

    await tg_file.download_to_drive(path)

    images.append(path)

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                tr(context, "make_pdf_btn"),
                callback_data="makepdf",
            ),
            InlineKeyboardButton(
                tr(context, "clear_btn"),
                callback_data="clearimg",
            ),
        ]
    ])

    await msg.reply_text(
        tr(context, "img_added", n=len(images)),
        reply_markup=keyboard,
    )


async def do_pdf(message, context):

    images = [
        p for p in context.user_data.get("images", [])
        if os.path.exists(p)
    ]

    if not images:
        await message.reply_text(
            tr(context, "no_images")
        )
        return

    out = f"{message.chat_id}.pdf"

    with open(out, "wb") as f:
        f.write(img2pdf.convert(images))

    with open(out, "rb") as f:
        await message.reply_document(
            f,
            filename="converted.pdf",
        )

    for p in images + [out]:
        os.remove(p)

    context.user_data["images"] = []


async def clear_images(message, context):

    for p in context.user_data.get("images", []):

        if os.path.exists(p):
            os.remove(p)

    context.user_data["images"] = []

    await message.reply_text(
        tr(context, "cleared")
    )


async def pdf_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):

    q = update.callback_query
    await q.answer()

    if q.data == "makepdf":
        await do_pdf(q.message, context)

    else:
        await clear_images(q.message, context)


async def pdf_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await do_pdf(update.message, context)


async def clear_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await clear_images(update.message, context)


# ---------- QR ----------

async def do_qr(message, context, text):

    path = f"{message.chat_id}_qr.png"

    qrcode.make(text).save(path)

    with open(path, "rb") as f:
        await message.reply_photo(f)

    os.remove(path)


async def qr_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):

    text = " ".join(context.args)

    if not text:

        context.user_data["mode"] = "qr"

        await update.message.reply_text(
            tr(context, "qr_ask")
        )

        return

    await do_qr(update.message, context, text)


# ---------- MP3 ----------

async def do_mp3(message, context, query):

    chat_id = message.chat_id
    status_message = await message.reply_text(tr(context, "downloading"))
    progress = {"status": "Downloading"}
    finished = asyncio.Event()

    if not query.startswith("http"):
        query = f"ytsearch1:{query}"

    def progress_hook(data):
        if data.get("status") == "downloading":
            percent = data.get("_percent_str", "").strip()
            progress["status"] = f"Downloading{f' {percent}' if percent else ''}"
        elif data.get("status") == "finished":
            progress["status"] = "Converting to MP3"

    opts = {
        "format": "bestaudio/best",
        "outtmpl": f"{chat_id}_%(id)s.%(ext)s",
        "noplaylist": True,
        "playlist_items": "1",
        "max_filesize": 50 * 1024 * 1024,
        "socket_timeout": 30,
        "retries": 3,
        "fragment_retries": 3,
        "progress_hooks": [progress_hook],
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "128",
            }
        ],
    }

    def run():
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(query, download=True)
            if "entries" in info:
                info = info["entries"][0]
            fn = os.path.splitext(ydl.prepare_filename(info))[0] + ".mp3"
            return fn, info.get("title", "song")

    async def update_status():
        while not finished.is_set():
            await asyncio.sleep(5)
            if finished.is_set():
                break
            try:
                await status_message.edit_text(
                    f"{tr(context, 'downloading').split('...')[0]}...\n"
                    f"{progress['status']} ⏳"
                )
            except Exception:
                pass

    status_task = None

    try:
        status_task = asyncio.create_task(update_status())
        path, title = await asyncio.to_thread(run)
        finished.set()
        await status_task
        try:
            await status_message.delete()
        except Exception:
            pass

        if os.path.getsize(path) > 50 * 1024 * 1024:
            await message.reply_text(
                tr(context, "too_big")
            )
        else:
            with open(path, "rb") as f:
                await message.reply_audio(
                    f,
                    title=title,
                )
    except asyncio.TimeoutError:
        finished.set()
        try:
            await status_message.delete()
        except Exception:
            pass
        await message.reply_text(tr(context, "error", e="Request timed out"))
    except Exception as e:
        finished.set()
        try:
            await status_message.delete()
        except Exception:
            pass
        await message.reply_text(
            tr(context, "error", e=e)
        )
    finally:
        finished.set()
        if status_task is not None:
            status_task.cancel()
        try:
            os.remove(path)
        except (NameError, FileNotFoundError):
            pass


async def mp3_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = " ".join(context.args)

    if not query:

        context.user_data["mode"] = "mp3"

        await update.message.reply_text(
            tr(context, "mp3_ask")
        )

        return

    await do_mp3(
        update.message,
        context,
        query,
    )


# ---------- SOCIAL DOWNLOAD ----------

async def do_social_download(message, context, url):
    if not url.startswith("http"):
        await message.reply_text(
            tr(context, "social_ask")
        )
        return

    chat_id = message.chat_id
    download_dir = os.path.join(
        os.getcwd(),
        "bot_files",
        f"social_{chat_id}_{uuid.uuid4().hex}",
    )
    os.makedirs(download_dir, exist_ok=True)

    status_message = await message.reply_text(tr(context, "downloading"))
    progress = {"status": "Downloading"}
    finished = asyncio.Event()

    def progress_hook(data):
        if data.get("status") == "downloading":
            percent = data.get("_percent_str", "").strip()
            progress["status"] = f"Downloading{f' {percent}' if percent else ''}"
        elif data.get("status") == "finished":
            progress["status"] = "Preparing media"

    opts = {
        "format": "best",
        "outtmpl": os.path.join(download_dir, "%(playlist_index)s-%(id)s.%(ext)s"),
        "noplaylist": True,
        "socket_timeout": 30,
        "retries": 3,
        "fragment_retries": 3,
        "max_filesize": 50 * 1024 * 1024,
        "merge_output_format": "mp4",
        "progress_hooks": [progress_hook],
        "quiet": True,
        "no_warnings": False,
    }

    def run():
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.extract_info(url, download=True)

        media_extensions = {
            ".jpg", ".jpeg", ".png", ".webp", ".gif",
            ".mp4", ".mov", ".mkv", ".webm",
        }
        files = []
        for name in sorted(os.listdir(download_dir)):
            path = os.path.join(download_dir, name)
            if os.path.isfile(path):
                extension = os.path.splitext(name)[1].lower()
                if extension in media_extensions:
                    files.append(path)
        return files

    async def update_status():
        while not finished.is_set():
            await asyncio.sleep(5)
            if finished.is_set():
                break
            try:
                await status_message.edit_text(
                    f"{tr(context, 'downloading').split('...')[0]}...\n"
                    f"{progress['status']} ⏳"
                )
            except Exception:
                pass

    status_task = None
    try:
        status_task = asyncio.create_task(update_status())
        paths = await asyncio.to_thread(run)
        finished.set()
        await status_task
        try:
            await status_message.delete()
        except Exception:
            pass

        if not paths:
            await message.reply_text(
                tr(context, "error", e="No downloadable public media found")
            )
            return

        for index, path in enumerate(paths, start=1):
            if os.path.getsize(path) > 50 * 1024 * 1024:
                await message.reply_text(tr(context, "too_big"))
                continue

            extension = os.path.splitext(path)[1].lower()
            with open(path, "rb") as media:
                if extension in {".jpg", ".jpeg", ".png", ".webp"}:
                    await message.reply_photo(media)
                elif extension in {".mp4", ".mov", ".mkv", ".webm"}:
                    await message.reply_video(media)
                else:
                    await message.reply_document(media)
    except Exception as e:
        finished.set()
        try:
            await status_message.delete()
        except Exception:
            pass
        await message.reply_text(
            tr(context, "error", e=e)
        )
    finally:
        finished.set()
        if status_task is not None:
            status_task.cancel()
        shutil.rmtree(download_dir, ignore_errors=True)


async def social_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = " ".join(context.args).strip()
    if not url:
        context.user_data["mode"] = "social"
        await update.message.reply_text(tr(context, "social_ask"))
        return

    await do_social_download(update.message, context, url)


# ---------- TEXT / MENU BUTTON HANDLING ----------

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):

    text = update.message.text.strip()

    # Check all menu buttons in both languages.

    for t in TEXTS.values():

        # PDF BUTTON
        if text == t["btn_pdf"]:

            context.user_data["mode"] = "pdf"

            await update.message.reply_text(
                tr(context, "pdf_ask"),
                reply_markup=menu_keyboard(context),
            )

            return

        # QR BUTTON
        if text == t["btn_qr"]:

            context.user_data["mode"] = "qr"

            await update.message.reply_text(
                tr(context, "qr_ask"),
                reply_markup=menu_keyboard(context),
            )

            return

        # MP3 BUTTON
        if text == t["btn_mp3"]:

            context.user_data["mode"] = "mp3"

            await update.message.reply_text(
                tr(context, "mp3_ask"),
                reply_markup=menu_keyboard(context),
            )

            return

        # SOCIAL DOWNLOAD BUTTON
        if text == t["btn_social"]:

            context.user_data["mode"] = "social"

            await update.message.reply_text(
                tr(context, "social_ask"),
                reply_markup=menu_keyboard(context),
            )

            return

        # LANGUAGE BUTTON
        if text == t["btn_lang"]:

            context.user_data["mode"] = None

            await ask_language(
                update,
                context,
            )

            return

    # Normal text input based on selected mode.

    mode = context.user_data.get("mode")

    if mode == "qr":

        context.user_data["mode"] = None

        await do_qr(
            update.message,
            context,
            text,
        )

    elif mode == "mp3":

        context.user_data["mode"] = None

        await do_mp3(
            update.message,
            context,
            text,
        )

    elif mode == "pdf":

        await update.message.reply_text(
            tr(context, "pdf_ask"),
            reply_markup=menu_keyboard(context),
        )

    elif mode == "social":

        context.user_data["mode"] = None

        await do_social_download(
            update.message,
            context,
            text,
        )

    else:

        context.user_data["mode"] = None

        await update.message.reply_text(
            tr(context, "unknown"),
            reply_markup=menu_keyboard(context),
        )


# ---------- RUN ----------

persistence = PicklePersistence(
    filepath="botdata.pkl"
)

app = (
    ApplicationBuilder()
    .token(TOKEN)
    .request(HTTPXRequest(
        read_timeout=300,
        write_timeout=300,
        connect_timeout=30,
        pool_timeout=30,
        media_write_timeout=300,
        http_version="1.1",
    ))
    .persistence(persistence)
    .build()
)


# Commands

app.add_handler(
    CommandHandler("start", ask_language)
)

app.add_handler(
    CommandHandler("language", ask_language)
)

app.add_handler(
    CommandHandler("help", help_cmd)
)

app.add_handler(
    CommandHandler("pdf", pdf_cmd)
)

app.add_handler(
    CommandHandler("clear", clear_cmd)
)

app.add_handler(
    CommandHandler("qr", qr_cmd)
)

app.add_handler(
    CommandHandler("mp3", mp3_cmd)
)

app.add_handler(
    CommandHandler("social", social_cmd)
)


# Language selection callback

app.add_handler(
    CallbackQueryHandler(
        language_chosen,
        pattern="^lang_",
    )
)


# PDF buttons callback

app.add_handler(
    CallbackQueryHandler(
        pdf_buttons,
        pattern="^(makepdf|clearimg)$",
    )
)


# Image handler

app.add_handler(
    MessageHandler(
        filters.PHOTO | filters.Document.IMAGE,
        handle_image,
    )
)


# Normal text handler

app.add_handler(
    MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        handle_text,
    )
)


# Start bot

print("Telegram Utility Bot is running...")

app.run_polling()
