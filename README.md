<<<<<<< HEAD
# telegram_bot_tools
=======
# Telegram Utility Bot

Features:
- Tamil / English language selection
- Multiple images to PDF
- QR code generation
- YouTube audio to MP3
- Instagram Reels, Posts, Carousels, and publicly accessible Stories / Highlights
- TikTok video downloads
- Social media carousels are sent to Telegram one media file at a time
- Download progress messages are removed when delivery starts

## Requirements

- Python 3.11 or newer
- FFmpeg installed and available on PATH (required for MP3)
- Internet access to Telegram and supported media platforms
- A Telegram bot token from @BotFather

## Install

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Set token on Windows Command Prompt

```bat
set BOT_TOKEN=PASTE_YOUR_NEW_TOKEN_HERE
python bot.py
```

The `set` command applies only to the current Command Prompt window.
Run both commands in the same window.

## Set token on Windows PowerShell

```powershell
$env:BOT_TOKEN="PASTE_YOUR_NEW_TOKEN_HERE"
python bot.py
```

## Use

- Send `/start` and choose Tamil or English.
- Use the menu for PDF creation, QR generation, MP3 downloads, and **📥 Social Download**.
- For social media, paste an Instagram or TikTok link after choosing **📥 Social Download**. You can also use `/social <link>`.
- For MP3, choose **🎵 Download MP3**, then send a song name or YouTube link. You can also use `/mp3 <song name or link>`.
- Social downloads may contain several files; the bot sends each file separately. Files larger than 50 MB cannot be sent.

Downloads depend on yt-dlp and the platform's current availability and access rules. Private, login-restricted, expired, or otherwise unavailable content cannot be downloaded; Stories and Highlights are supported only when publicly accessible to the downloader. Use downloaded content only when you have the right to do so and in accordance with the platform's terms.

## Important

- Revoke any bot token that has been shared or exposed.
- Do not commit tokens, `botdata.pkl`, or `bot_files/` to GitHub.
- The initial DNS error `getaddrinfo failed` means Windows could not resolve/reach Telegram at that moment. Check internet/DNS/firewall if it repeats.
- MP3 downloading depends on YouTube availability, yt-dlp compatibility, FFmpeg, and applicable platform terms and permissions.
>>>>>>> bd973a8 (Initial commit)
