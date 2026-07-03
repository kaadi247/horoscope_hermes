# Hermes Horoscope POC

A proof-of-concept that connects a **Hermes agent** (Nous Research's Discord-based AI agent framework) running on a **GCP VM** to a simple Python script that emails a daily horoscope based on a user's birthday.

> Most of the time spent on this project went into debugging the setup, not writing the actual code. Because of that, `docs/SETUP_GUIDE.md` includes a documented list of the specific issues encountered and how each was resolved, in addition to the standard setup instructions. Reviewing that list before replicating this setup is recommended, since several of these issues are likely to recur.

## What this actually does

1. Someone messages the Hermes bot on Discord (or a cron job fires automatically).
2. A Python script takes a birthday, maps it to a zodiac sign, and picks a horoscope.
3. The script sends that horoscope via email (Gmail SMTP, using an app password — not a real account password).

## Repo structure

```
hermes-horoscope-poc/
├── README.md                  ← you are here
├── docs/
│   └── SETUP_GUIDE.md          ← full technical walkthrough + gotchas (start here to replicate)
├── scripts/
│   ├── horoscope.py             ← the core script (zodiac detection + email send)
│   └── horoscope_job.sh         ← thin wrapper for cron
├── .env.example                ← template for required secrets (no real values)
└── .gitignore                  ← keeps real .env out of version control
```

## Quick start (assumes Hermes is already installed — see SETUP_GUIDE.md if not)

```bash
git clone <this-repo>
cd hermes-horoscope-poc
cp .env.example .env
nano .env   # fill in your actual Gmail sender + app password

pip install python-dotenv --break-system-packages   # or via Hermes's own venv, see SETUP_GUIDE.md

python3 scripts/horoscope.py --birthday 1995-08-21 --to someone@example.com
```

## Known limitations (be upfront about these in any demo)

- **Horoscopes are templated, not AI-generated or astrologically sourced.** It's a 12-entry sign lookup, not real astrology. Say this plainly if asked — don't let it be assumed otherwise.
- **New sender domains land in spam.** A brand-new Gmail account has zero sending reputation. Fine for a POC, not fine for production without proper email deliverability work (SPF/DKIM, a real transactional email provider, etc.).
- **Hermes-native scheduling can be flaky** if routed through a free-tier model (we hit repeated `503 upstream capacity limits` errors on `stepfun/step-3.7-flash:free`). The plain `cron` scheduling path (documented in SETUP_GUIDE.md) is more reliable and doesn't depend on any AI model being available.
- **Recipient credentials should never be a personal account.** Use a dedicated throwaway account for anything a POC-stage agent can touch — see the security note in SETUP_GUIDE.md for why this matters.

## License / status

Internal POC — not production-ready. See "Next steps" in SETUP_GUIDE.md for what production-hardening would involve.
