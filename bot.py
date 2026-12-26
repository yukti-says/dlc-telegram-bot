"""
DLC English Learning - Telegram auto-poster
Posts 3 times a day to a Telegram channel:
  morning   -> Word of the Day        (content/words.csv)
  afternoon -> Quiz poll              (content/quizzes.csv)
  evening   -> Common Mistake         (content/mistakes.csv)

Usage:
  python bot.py --slot morning             # send today's morning post
  python bot.py --slot afternoon --dry-run # only print, don't send
  python bot.py --slot evening --day 5     # send row number 5 (for testing)

Needs two environment variables (never write them inside the code):
  BOT_TOKEN   -> token from @BotFather
  CHANNEL_ID  -> e.g. @dlc_english_learning
"""

import argparse
import csv
import html
import os
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

# ---------- Settings you can change ----------
START_DATE = date(2026, 12, 20)  # day 1 of posting; row 1 of each CSV posts on this date
IST = timezone(timedelta(hours=5, minutes=30))
CONTENT_DIR = Path(__file__).parent / "content"
# ---------------------------------------------

API_URL = "https://api.telegram.org/bot{token}/{method}"


def load_rows(filename):
    """Read a CSV file and return a list of rows (each row is a dict)."""
    path = CONTENT_DIR / filename
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = [row for row in csv.DictReader(f) if any((v or "").strip() for v in row.values())]
    if not rows:
        sys.exit(f"ERROR: {filename} has no rows.")
    return rows


def pick_row(rows, day_number):
    """Pick today's row. After the last row, it starts again from row 1."""
    return rows[(day_number - 1) % len(rows)]


def today_day_number():
    """Day 1 = START_DATE, day 2 = next day, and so on (Indian time)."""
    today_ist = datetime.now(IST).date()
    return (today_ist - START_DATE).days + 1


def e(text):
    """Escape text so characters like < > & don't break Telegram's HTML."""
    return html.escape((text or "").strip(), quote=False)


# ---------- Building each type of post ----------

def val(row, key):
    """Get a column value safely (older rows may not have the newer columns)."""
    return (row.get(key) or "").strip()


DLC_LINK = "📲 Learn vocabulary the story way with DLC: dlcthelearningclub.in"


def build_word_post(row):
    lines = [
        "🌅 <b>Word of the Day</b>",
        "",
        f"📖 <b>{e(row['word'])}</b> <i>({e(row['part_of_speech'])})</i>",
        f"➡️ Meaning: {e(row['meaning'])}",
        f"🇮🇳 Hindi: {e(row['hindi'])}",
    ]
    if val(row, "synonyms"):
        lines.append(f"✅ Synonyms: {e(val(row, 'synonyms'))}")
    if val(row, "antonyms"):
        lines.append(f"❌ Antonyms: {e(val(row, 'antonyms'))}")
    lines += ["", f"✍️ Example: <i>{e(row['example'])}</i>"]
    if val(row, "memory_trick"):
        lines += ["", f"🧠 Yaad rakhne ki trick: {e(val(row, 'memory_trick'))}"]
    if val(row, "tip"):
        lines += ["", f"💡 Tip: {e(val(row, 'tip'))}"]
    if val(row, "exams"):
        lines += ["", f"🎯 Useful for: {e(val(row, 'exams'))}"]
    lines += [
        "",
        "Use this word in a sentence in the comments! 👇",
        DLC_LINK,
        "#WordOfTheDay #SSCEnglish #DLCEnglish",
    ]
    return "\n".join(lines)


def build_quiz(row):
    options = [row[k].strip() for k in ("option_a", "option_b", "option_c", "option_d") if (row.get(k) or "").strip()]
    letter = row["correct"].strip().upper()
    correct_index = "ABCD".index(letter)
    if correct_index >= len(options):
        sys.exit(f"ERROR: correct answer {letter} has no matching option: {row['question']}")
    topic = val(row, "topic")
    question = ("🧠 Quiz [" + topic + "]: " if topic else "🧠 Quiz: ") + row["question"].strip()
    explanation = row["explanation"].strip()
    # Telegram limits: question 300 chars, each option 100, explanation 200
    if len(question) > 300 or len(explanation) > 200 or any(len(o) > 100 for o in options):
        sys.exit(f"ERROR: quiz text too long (question<=300, option<=100, explanation<=200): {row['question']}")
    return {
        "question": question,
        "options": options,
        "correct_option_id": correct_index,
        "explanation": explanation,
    }


def build_mistake_post(row):
    lines = [
        "🌙 <b>Common Mistake</b> (Error Spotting practice)",
        "",
        f"❌ Wrong: <s>{e(row['wrong'])}</s>",
        f"✅ Right: <b>{e(row['right'])}</b>",
        "",
        f"📝 Rule: {e(row['explanation'])}",
        "",
        "🎯 Error Spotting and Sentence Improvement come in SSC, Bank and Railway exams.",
        "Did you make this mistake too? 😄",
        "#ErrorSpotting #SpokenEnglish #DLCEnglish",
    ]
    return "\n".join(lines)


# ---------- Sending to Telegram ----------

def call_telegram(method, payload):
    token = os.environ.get("BOT_TOKEN")
    if not token:
        sys.exit("ERROR: BOT_TOKEN is not set.")
    response = requests.post(API_URL.format(token=token, method=method), json=payload, timeout=30)
    data = response.json()
    if not data.get("ok"):
        # Telegram tells us what went wrong, e.g. bot is not admin of the channel
        sys.exit(f"Telegram error: {data.get('description')}")
    return data


def main():
    parser = argparse.ArgumentParser(description="DLC English Telegram auto-poster")
    parser.add_argument("--slot", required=True, choices=["morning", "afternoon", "evening"])
    parser.add_argument("--dry-run", action="store_true", help="print the post instead of sending it")
    parser.add_argument("--day", type=int, help="force a specific row number (for testing)")
    args = parser.parse_args()

    day = args.day or today_day_number()
    if day < 1:
        print(f"Posting starts on {START_DATE}. Nothing to send yet.")
        return

    channel = os.environ.get("CHANNEL_ID") or "@dlc_english_learning"

    if args.slot == "morning":
        method = "sendMessage"
        payload = {"chat_id": channel, "text": build_word_post(pick_row(load_rows("words.csv"), day)), "parse_mode": "HTML"}
    elif args.slot == "afternoon":
        quiz = build_quiz(pick_row(load_rows("quizzes.csv"), day))
        method = "sendPoll"
        payload = {"chat_id": channel, "type": "quiz", "is_anonymous": True, **quiz}
    else:
        method = "sendMessage"
        payload = {"chat_id": channel, "text": build_mistake_post(pick_row(load_rows("mistakes.csv"), day)), "parse_mode": "HTML"}

    print(f"Day {day} | slot: {args.slot} | method: {method}")
    if args.dry_run:
        if method == "sendPoll":
            print(payload["question"])
            for i, opt in enumerate(payload["options"]):
                mark = "  <- correct" if i == payload["correct_option_id"] else ""
                print(f"  {'ABCD'[i]}) {opt}{mark}")
            print("Explanation:", payload["explanation"])
        else:
            print(payload["text"])
        print("\n(dry run - nothing was sent)")
        return

    call_telegram(method, payload)
    print("Posted successfully ✅")


if __name__ == "__main__":
    main()
