# Technical Setup Guide

This is a full walkthrough of standing up Hermes on a GCP VM and wiring it to a horoscope-email script. It's written to be replicated end-to-end, but it also documents the specific failures encountered along the way — those are just as important as the happy path, since almost every step here had at least one non-obvious gotcha.

**Read the "Gotchas" callouts even if you think your setup will be different.** Several of these are Hermes/GCP-level quirks, not mistakes specific to this project, and you'll likely hit the same ones.

---

## 0. Prerequisites

- A GCP project with billing enabled and some quota headroom (see Gotcha #1 below — quota errors can *masquerade* as capacity errors).
- A Nous Portal account (for Hermes's model access — free tier available, see Gotcha #6 for its limitations).
- A Discord account, and permission to create a bot application.
- A dedicated/throwaway Gmail account for sending — **do not use a personal or production email account** (see the security note at the end of this section).

---

## 1. Provision the GCP VM

```bash
gcloud compute instances create hermes-agent-vm \
  --zone=us-central1-a \
  --machine-type=e2-standard-2
```

### ⚠️ Gotcha #1 — "Zone capacity" errors can actually be a quota problem, or genuinely be capacity

If you see:
```
ERROR: A n1-standard-1 VM instance is currently unavailable in the zone...
zonesAvailable: ''
```

Check **two separate things**, in this order, since the error message doesn't tell you which one it is:

1. **Quotas** — Console → IAM & Admin → Quotas → search "CPUs". Free trial accounts often have low global CPU caps.
2. **Genuine zone capacity** — this does happen, especially for older machine types like `n1-standard-1`. Try a different machine type (e.g. `e2-standard-2` or `e2-micro`) and/or a different zone/region before assuming it's your account's fault.

If you need to move an existing VM to a new zone, note that `gcloud compute instances move` **has been deprecated**. Use a machine image instead:

```bash
gcloud compute machine-images create <vm-name>-image \
  --source-instance=<vm-name> \
  --source-instance-zone=<original-zone>

gcloud compute instances create <new-vm-name> \
  --source-machine-image=<vm-name>-image \
  --zone=<new-zone> \
  --machine-type=e2-micro
```

### ⚠️ Gotcha #2 — Machine images capture the disk, not "running state"

A machine image is a snapshot of the VM's disk. If a process was only ever running in a foreground terminal (not as a service), **it will not be in the image**, and it will not be running on the new VM either. This bit us hard — see Gotcha #4.

---

## 2. Install Hermes

Hermes (by Nous Research) is a third-party agent framework, installed via a one-line script — **not** something you write yourself.

```bash
# System dependencies first (as a sudo-capable user, not the dedicated agent user)
sudo apt update && sudo apt upgrade -y
sudo apt install git nodejs npm ripgrep ffmpeg build-essential python3-dev -y
sudo npx playwright install-deps chromium

# Create a dedicated non-root user for Hermes (optional but recommended for isolation)
sudo useradd -m -s /bin/bash hermes
sudo su - hermes

# Install
curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash
source ~/.bashrc
hermes --version
```

### ⚠️ Gotcha #3 — Installer asks for `sudo` under a user that has no sudo rights

If you created a dedicated non-root user (e.g. `hermes`), and the installer prompts for `[sudo] password for hermes:` while installing system packages like `ripgrep`, `ffmpeg`, or build tools — **that user likely has no sudo access, and the prompt will never succeed.**

Fix: pre-install everything the installer might need, as a sudo-capable user, *before* running the installer as the dedicated user:

```bash
sudo apt install -y ripgrep ffmpeg build-essential python3-dev git nodejs npm curl wget
```

**Alternative (worked in practice, not guaranteed):** if the dedicated user was created without ever setting a password (e.g. via `useradd -m -s /bin/bash hermes` with no `passwd` step), the `[sudo] password for hermes:` prompt may accept a **blank password** — just press Enter with nothing typed. This isn't a real fix (the user still has no genuine sudo rights, and this is really Linux falling back to an empty-password check rather than granting access), and it won't work if a password was set at any point. The pre-install approach above is the more reliable option if this doesn't work for you.

---

## 3. Run the setup wizard

```bash
hermes setup
```

Choices made in this POC:
- **Quick Setup (Nous Portal)** — free OAuth login, no manual API keys.
- **Model:** the free-tier model offered through the Nous Portal account (`stepfun/step-3.7-flash:free`) — selected to avoid usage costs during the POC. Note this is also the model responsible for the capacity/reliability issues documented in Gotcha #6; a paid model such as `anthropic/claude-sonnet-4.6` is worth considering as an alternative if reliability matters more than avoiding cost, since free-tier models on shared infrastructure are more prone to capacity-limit errors under load.
- **Tool pool:** left everything enabled (web search, image gen, TTS/STT, browser automation) — all free through Nous Portal at time of writing.
- **Terminal backend:** Local.

### ⚠️ Gotcha #4 — "Local" backend does not guarantee commands run on your VM's real filesystem

This was the single biggest time-sink in this project. After setup, Hermes's terminal tool reported a **different hostname** than the actual VM (`hostname` returned the name of an old, deleted VM), and could not see files that definitely existed on disk.

Diagnostic sequence that eventually found it:
```bash
# On your real VM shell:
hostname
ls /home/hermes/some-directory/

# Ask Hermes to run the exact same commands via its terminal tool
# (message it on Discord): "Use your terminal tool to run: hostname && ls /home/hermes/some-directory/"
```

If the two disagree, Hermes's terminal tool is not executing where you think it is. We tried several targeted fixes (editing `terminal.backend`, clearing a `singularity_image` config value, checking for lingering container processes) — **none of them resolved it**. What *did* work was a full clean reinstall: back up `~/.hermes`, wipe it, reinstall from scratch, and set up a brand-new Discord bot application from zero.

```bash
mv ~/.hermes ~/.hermes.backup
curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash
```

**Honest note:** we never conclusively identified *why* the original install had this problem. If you hit this, don't burn excessive time on root-causing it — the clean reinstall is a reliable fix and is faster than chasing the underlying cause.

---

## 4. Connect Discord

During `hermes setup` (or `hermes setup gateway` if reconfiguring later):

1. Create a Discord bot application at [discord.com/developers/applications](https://discord.com/developers/applications).
2. **Bot tab** → enable **Message Content Intent** → copy the bot token (treat like a password — never commit it or paste it in chat/logs).
3. **OAuth2 → URL Generator** → scope: `bot` → permissions: `Send Messages`, `View Channels`, `Read Message History` → generate invite URL → open it → add to your server.
4. Feed Hermes the bot token, an allowed user ID (your Discord user ID — Settings → Advanced → Developer Mode → right-click your name → Copy ID), and a channel ID.
5. **Say yes to installing the gateway as a systemd service.** This is what makes Hermes survive terminal/SSH disconnects. Choose **User service**.
6. Enable linger for the service to survive full logout, not just terminal closure:
   ```bash
   sudo loginctl enable-linger hermes
   ```

### ⚠️ Gotcha #5 — "Platform 'Discord' requirements not met" despite a valid token

Symptom: bot shows offline in Discord, gateway logs show:
```
WARNING gateway.platform_registry: Platform 'Discord' requirements not met (pip install 'hermes-agent[messaging]')
ERROR gateway.run: Platform 'discord' is registered but adapter creation failed
```

Cause: the messaging extras (discord.py, etc.) simply weren't installed. Fresh installs may not include this by default.

Fix — install into Hermes's own virtualenv (not system pip, which likely isn't exposed):
```bash
find /home/hermes/.hermes -name "uv" 2>/dev/null   # locate uv, Hermes's package manager
/home/hermes/.hermes/bin/uv pip install 'hermes-agent[messaging]' \
  --python /home/hermes/.hermes/hermes-agent/venv/bin/python3
```

### ⚠️ Gotcha #5b — `hermes gateway start` can silently do nothing

If you fix the above and re-run `hermes gateway start`, and the gateway log doesn't show a new timestamp at all, there is likely a **zombie process still running from before the fix**. `hermes gateway start` may just detect *a* process is alive and report success without actually restarting it.

Diagnose:
```bash
ps aux | grep -i hermes
```

If you see an old `gateway run` process, kill it **by exact PID**, not by a guessed `pkill -f` pattern (pattern matching is fragile — the real invocation is often `python -m hermes_cli.main gateway run`, not `hermes_cli/main.py gateway run`, and a wrong pattern will silently match nothing):

```bash
kill -9 <PID>
ps aux | grep -i hermes   # confirm it's actually gone before restarting
hermes gateway start
```

Confirm success by tailing the log and looking for a fresh timestamp plus a line like:
```
INFO hermes_plugins.discord_platform.adapter: [Discord] Connected as YourBotName#1234
INFO gateway.run: ✓ discord connected
```

**Rule of thumb from this project: treat every "✓" message from the Hermes CLI as unverified until you see independent confirmation (a fresh log timestamp, a `ps aux` hit, or an actual Discord response) — several of these checkmarks were misleading during setup.**

---

## 5. The horoscope script

See `scripts/horoscope.py`. Key design choices:

- **No LLM call for content** — horoscopes are a static 12-entry dictionary keyed by zodiac sign. This was a deliberate fallback after hitting API quota/key issues under time pressure; it removes an external dependency and a point of failure. A more "real" version could call an LLM here, at the cost of another thing that can break during a live demo.
- **Recipient is a CLI argument, not hardcoded** — so Hermes (or cron) can pass any destination email at call time.
- **Sender credentials come from `.env`**, loaded via `python-dotenv`. Only a Gmail **app password** is used, never the real account password.

Install its one dependency into Hermes's venv (system `pip`/`pip3` are typically not available inside the Hermes install):

```bash
/home/hermes/.hermes/bin/uv pip install python-dotenv \
  --python /home/hermes/.hermes/hermes-agent/venv/bin/python3
```

Run directly:
```bash
/home/hermes/.hermes/hermes-agent/venv/bin/python3 \
  /home/hermes/horoscope/horoscope.py \
  --birthday 1995-08-21 --to someone@example.com
```

### ⚠️ Gotcha (security) — never put real personal credentials in an agent's `.env`

Early in this project, personal email credentials were briefly used for a different (unrelated) agent task, and the agent took unintended autonomous action in that inbox. **Always use a dedicated, throwaway account for anything an agent can access**, and treat any credential that touches an agent's config as compromised the moment it's typed anywhere near it — rotate it immediately if there's ever doubt about where it was pasted (including into a chat window with an AI assistant).

---

## 6. Triggering it — two paths

### Path A: Ask Hermes to run it (via Discord)

```
Use your terminal tool to run: /home/hermes/.hermes/hermes-agent/venv/bin/python3 /home/hermes/horoscope/horoscope.py --birthday 1995-08-21 --to someone@example.com
```

Good for demos where showing Hermes as the orchestrator matters.

### Path B: Plain `cron` (recommended for reliability)

```bash
crontab -e
```
Add:
```
10 14 * * * /home/hermes/.hermes/hermes-agent/venv/bin/python3 /home/hermes/horoscope/horoscope.py --birthday 1995-08-21 --to someone@example.com >> /home/hermes/horoscope/cron.log 2>&1
```
(`10 14 * * *` = minute 10, hour 14 → 2:10 PM, every day.)

Verify it saved: `crontab -l`. Verify cron itself is active: `systemctl status cron`.

**This path does not depend on Hermes, Discord, or any AI model being available or healthy** — it's the more production-reliable option for anything actually time-sensitive.

### ⚠️ Gotcha #6 — Hermes's own scheduling tool can hit free-tier model capacity limits

Attempting to have Hermes schedule its own cron job (via natural language, using its internal `cronjob` tool) surfaced two separate issues:

1. **Path format:** the tool expects a filename relative to `~/.hermes/scripts/`, not an absolute path. Error message was explicit and actionable:
   ```
   Script path must be relative to ~/.hermes/scripts/. Got absolute or home-relative path...
   ```
2. **Model capacity:** repeated `503` errors from `stepfun/step-3.7-flash:free` — an apparent free-tier auxiliary/background model — with messages like `upstream capacity limits`. This is external infrastructure flakiness, not something fixable from the client side. If reliability matters, prefer Path B (plain cron) or investigate upgrading off whichever free-tier model Hermes routes background tasks through (`hermes config | grep model` to check current routing).

---

## 7. Cost management between uses

A running VM costs money even when idle. Options, roughly best-to-worst for "used occasionally, want to preserve setup":

```bash
# Stop (keeps disk, stops compute billing — recommended default)
gcloud compute instances stop <vm-name> --zone=<zone>
gcloud compute instances start <vm-name> --zone=<zone>

# Snapshot the *working* state before doing anything destructive
gcloud compute machine-images create <vm-name>-working-image \
  --source-instance=<vm-name> --source-instance-zone=<zone>
```

Avoid deleting the VM and relying on an old machine image unless that image was captured **after** all the gotchas above were resolved — an image from before Gotcha #5 (missing messaging package) will reintroduce that exact bug on rebuild.

---

## Next steps for productionizing

- Replace the throwaway Gmail SMTP sender with a real transactional email provider (SendGrid, Mailgun, Resend) for deliverability (SPF/DKIM) and to avoid spam-folder placement.
- Decide whether horoscope content should be templated (current), sourced from a real astrology API, or LLM-generated — each has different cost/authenticity tradeoffs, worth a product conversation rather than an engineering default.
- Move off any free-tier model for Hermes's background/auxiliary tasks if native Hermes scheduling needs to be reliable.
- Consider whether the dedicated `hermes` Linux user should have narrower filesystem permissions, since it currently has broad terminal access to the VM.
