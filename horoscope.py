"""
Horoscope email sender — POC for Hermes agent integration.

Takes a birthday, determines zodiac sign, and emails a templated horoscope
to a specified recipient. See docs/SETUP_GUIDE.md for full setup context.

Usage:
    python3 horoscope.py --birthday 1995-08-21 --to someone@example.com
"""

import os
import smtplib
from email.mime.text import MIMEText
from datetime import date, datetime
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

ZODIAC_RANGES = [
    ((1, 20), (2, 18), "Aquarius"),
    ((2, 19), (3, 20), "Pisces"),
    ((3, 21), (4, 19), "Aries"),
    ((4, 20), (5, 20), "Taurus"),
    ((5, 21), (6, 20), "Gemini"),
    ((6, 21), (7, 22), "Cancer"),
    ((7, 23), (8, 22), "Leo"),
    ((8, 23), (9, 22), "Virgo"),
    ((9, 23), (10, 22), "Libra"),
    ((10, 23), (11, 21), "Scorpio"),
    ((11, 22), (12, 21), "Sagittarius"),
    ((12, 22), (1, 19), "Capricorn"),
]

# NOTE: templated, not AI-generated or sourced from real astrological data.
# Be upfront about this in any demo — see README "Known limitations".
HOROSCOPES = {
    "Aries": "Today brings a surge of energy and confidence your way. Trust your instincts when making decisions, as your intuition is especially sharp. A conversation with someone close may open unexpected doors. Embrace the momentum — you're moving in the right direction.",
    "Taurus": "Stability is your strength today, and others will look to you for grounding. Financial matters deserve a second look — a small adjustment now pays off later. Take time to appreciate the simple pleasures around you. Your patience is about to be rewarded.",
    "Gemini": "Your curiosity leads you somewhere interesting today. A new idea or piece of information could shift your perspective significantly. Communication flows easily — use it to reconnect with someone you've been meaning to reach. Stay flexible and the day will surprise you.",
    "Cancer": "Your emotional intelligence is your superpower today. Someone in your circle needs your warmth and you'll know exactly what to say. Focus on home and comfort — small nurturing acts ripple outward. Trust that what you're building has deep roots.",
    "Leo": "The spotlight finds you naturally today, so step into it with confidence. Creative energy is at a peak — don't let that idea sit in your head any longer. People are drawn to your warmth and generosity right now. Lead with your heart and watch things fall into place.",
    "Virgo": "Details you've been tracking carefully are about to matter. Your methodical approach gives you an edge today where others miss the bigger picture. Don't second-guess the work you've put in — it's solid. Allow yourself a moment of pride in your own precision.",
    "Libra": "Balance is calling your name today — not just in decisions, but in how you spend your energy. A relationship dynamic shifts in a positive direction if you initiate the conversation. Beauty and aesthetics lift your mood; make space for art, music, or something that delights the senses. You're closer to harmony than you think.",
    "Scorpio": "Your perception cuts through noise today and you see situations with unusual clarity. Trust what you sense beneath the surface of a situation — your instincts are rarely this sharp. Transformation is a theme; something small ends so something better can begin. Lean into depth rather than distraction.",
    "Sagittarius": "Adventure calls, even if it's just a mental journey today. An idea or conversation expands your worldview in an unexpected way. Your optimism is contagious — bring it into a group setting and watch energy shift. Keep your eyes open for an opportunity that arrives disguised as coincidence.",
    "Capricorn": "Your discipline and focus are paying dividends today. A long-term goal comes a meaningful step closer — acknowledge the progress, not just the distance left. Someone respects your work more than they've let on. Take a brief rest tonight; you've earned it and you'll need the energy for what's ahead.",
    "Aquarius": "Original thinking is your gift today and an unconventional approach solves something others have been stuck on. Community and collaboration energize you — reach out to your network. A cause or idea you care about gains traction. Stay true to your vision even if it looks different from everyone else's.",
    "Pisces": "Your intuition and empathy are heightened today — use them wisely. Creative and spiritual pursuits bring real fulfillment right now. Someone may come to you for guidance, and your gentle wisdom is exactly what they need. Honor your need for quiet moments; your inner world is rich and worth visiting.",
}


def get_zodiac_sign(birthday: date) -> str:
    m, d = birthday.month, birthday.day
    for (start_m, start_d), (end_m, end_d), sign in ZODIAC_RANGES:
        if start_m == end_m:
            if m == start_m and start_d <= d <= end_d:
                return sign
        elif start_m < end_m:
            if (m == start_m and d >= start_d) or (m == end_m and d <= end_d) or (start_m < m < end_m):
                return sign
        else:
            if (m == start_m and d >= start_d) or (m == end_m and d <= end_d):
                return sign
    raise ValueError(f"Could not determine zodiac sign for {birthday}")


def send_email(subject: str, body: str, recipient: str):
    sender = os.environ["GMAIL_SENDER"]
    password = os.environ["GMAIL_APP_PASSWORD"]
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.sendmail(sender, recipient, msg.as_string())
    print(f"Email sent to {recipient}")


def send_daily_horoscope(birthday_str: str, recipient: str):
    birthday = datetime.strptime(birthday_str, "%Y-%m-%d").date()
    sign = get_zodiac_sign(birthday)
    today = date.today()
    horoscope = HOROSCOPES[sign]
    subject = f"Your Daily Horoscope for {sign} — {today.strftime('%B %d, %Y')}"
    send_email(subject, horoscope, recipient)
    print(f"Horoscope for {sign}:\n{horoscope}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--birthday", required=True, help="YYYY-MM-DD")
    parser.add_argument("--to", required=True, help="recipient email")
    args = parser.parse_args()
    send_daily_horoscope(args.birthday, args.to)
