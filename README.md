# Discord Ready-Check Timer Bot

A Discord bot that starts a countdown and tracks player reactions.
`/timer 8` waits for **8 people** to react within **8 hours**.

---

## Quick Start

### 1. Create a Discord Application & Bot

1. Go to https://discord.com/developers/applications and click **New Application**.
2. Name it (e.g. "Ready Check Bot"), then go to the **Bot** tab.
3. Click **Add Bot** → confirm.
4. Under **Privileged Gateway Intents**, enable:
   - **Server Members Intent**
   - **Message Content Intent**
5. Click **Reset Token** and copy your token — you'll need it in step 4.

### 2. Invite the Bot to Your Server

In the **OAuth2 → URL Generator** tab:
- Scopes: `bot`, `applications.commands`
- Bot Permissions: `Send Messages`, `Embed Links`, `Add Reactions`, `Read Message History`

Copy the generated URL and open it to add the bot to your server.

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Your Bot Token

**Linux / macOS:**
```bash
export DISCORD_TOKEN="your_token_here"
```

**Windows (Command Prompt):**
```cmd
set DISCORD_TOKEN=your_token_here
```

**Or** create a `.env` file and load it (install `python-dotenv` and add `load_dotenv()` at the top of `bot.py`):
```
DISCORD_TOKEN=your_token_here
```

### 5. Run the Bot

```bash
python bot.py
```

You should see:
```
✅ Logged in as YourBot#1234 (ID: ...)
   Slash commands synced. Use /timer <number> in your server.
```

---

## Usage

| Command | Description |
|---|---|
| `/timer 8` | Require 8 players to react within 8 hours |
| `/timer 4` | Require 4 players to react within 4 hours |

- The bot posts an embed with a live progress bar (🟩 per ready player).
- Players react with ✅ to mark themselves ready.
- If all react in time → **green embed + ping of all players**.
- If time runs out → **red embed + cancellation message**.
- Players can un-react to remove themselves from the count.

---

## Customization

Open `bot.py` and change the top of the file:

```python
READY_EMOJI = "✅"   # Change to any emoji your server uses
```

To decouple player count from hours (e.g. always use 24h), edit the
`timedelta(hours=players)` line in `timer_command` and `TimerSession.__init__`.

---

## Keeping It Running

For 24/7 uptime, host on:
- **Railway** / **Render** (free tier available)
- A VPS (DigitalOcean, Linode, etc.)
- A Raspberry Pi at home

Use a process manager like `screen`, `tmux`, or `systemd` to keep the process alive.
