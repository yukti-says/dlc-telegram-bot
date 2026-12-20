# DLC English Learning – Telegram Auto-Poster

A free Telegram bot that posts 3 times a day to **@dlc_english_learning** using Python, the Telegram Bot API and GitHub Actions.

| Time (IST) | Post | Content file |
|---|---|---|
| 8:05 AM | Word of the Day | `content/words.csv` |
| 1:05 PM | Quiz poll (shows the answer after voting) | `content/quizzes.csv` |
| 7:05 PM | Common Mistake | `content/mistakes.csv` |

Every day the bot moves to the next row of each file. After the last row it starts again from row 1.
Day 1 is set by `START_DATE` at the top of `bot.py`.

## How it works

1. GitHub Actions (`.github/workflows/post.yml`) starts a job at each scheduled time.
2. The job runs `bot.py --slot morning|afternoon|evening`.
3. `bot.py` picks today's row from the right CSV and sends it with `sendMessage` or `sendPoll` (quiz).

## Project files

```
bot.py                        the bot (reads CSV, sends to Telegram)
requirements.txt              Python library needed (requests)
content/words.csv             Word of the Day
content/quizzes.csv           quiz polls
content/mistakes.csv          common mistakes
.github/workflows/post.yml    the schedule
```

## Setup

1. Create a bot with **@BotFather** (`/newbot`) and keep the token secret.
2. Make the bot an **admin** of the channel with permission to post messages.
3. In this repo: **Settings → Secrets and variables → Actions → New repository secret** → name `BOT_TOKEN`, value = the token.
   (Optional: `CHANNEL_ID` secret; default is `@dlc_english_learning`.)
4. **Actions** tab → *Telegram daily posts* → **Run workflow** → pick a slot → Run. Green tick = posted.

Never put the token inside any file in this repo.

## Test on your laptop

```bash
pip install -r requirements.txt
python bot.py --slot morning --day 1 --dry-run   # preview only, sends nothing
```

## Adding more content

Edit the CSV files (Excel / Google Sheets → save as **CSV UTF-8**) and commit them.
- Quiz `correct` column = A, B, C or D.
- Quiz limits: question ≤ 300 characters, each option ≤ 100, explanation ≤ 200.
- If a cell contains a comma, wrap the text in double quotes.

## Good to know

- GitHub uses UTC for schedules: **UTC = IST − 5:30**. If you change a `cron` line, change the matching line in the "Work out which slot" step too.
- Scheduled runs can start a few minutes late.
- This repo is public, so GitHub pauses schedules after 60 days with no commits. Adding new content at least every ~2 months keeps it running.

## Common errors

| Error | Fix |
|---|---|
| `chat not found` | Check CHANNEL_ID spelling, including the @ |
| `not enough rights` / `need administrator rights` | Make the bot a channel admin that can post |
| `Unauthorized` | Token is wrong – copy it again from BotFather |
| `BOT_TOKEN is not set` | Add the `BOT_TOKEN` secret |
