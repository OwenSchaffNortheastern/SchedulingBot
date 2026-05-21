import discord
from discord.ext import commands
from discord import app_commands
import asyncio
from datetime import datetime, timedelta

# ── Configuration ──────────────────────────────────────────────────────────────
READY_EMOJI = "✅"   # Emoji users react with to mark themselves ready

# ── Bot Setup ──────────────────────────────────────────────────────────────────
intents = discord.Intents.default()
intents.message_content = True
intents.reactions = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree

# Tracks active timers: { message_id: TimerSession }
active_timers: dict[int, "TimerSession"] = {}


class TimerSession:
    def __init__(self, channel: discord.TextChannel, required: int, message_id: int, allowed_ids=None, hours: int = 8):
        self.channel = channel
        self.required = required
        self.message_id = message_id
        self.allowed_ids = allowed_ids
        self.reactors: set[int] = set()
        self.completed = False
        self.hours = hours
        self.deadline = datetime.utcnow() + timedelta(hours=hours)
        self.task = None

    @property
    def count(self) -> int:
        return len(self.reactors)

    def progress_bar(self) -> str:
        filled = self.count
        empty = self.required - filled
        bar = "🟩" * filled + "⬜" * empty
        return f"{bar}  `{filled}/{self.required}`"


# ── Slash Command ──────────────────────────────────────────────────────────────
@tree.command(name="timer", description="Start a ready-check timer. Waits N hours for N people to react.")
@app_commands.describe(hours="How many hours before the timer expires")
async def timer_command(interaction: discord.Interaction, hours: int,
                        player1: discord.Member = None, player2: discord.Member = None,
                        player3: discord.Member = None, player4: discord.Member = None,
                        player5: discord.Member = None, player6: discord.Member = None,
                        player7: discord.Member = None, player8: discord.Member = None,
                        player9: discord.Member = None, player10: discord.Member = None,
                        player11: discord.Member = None, player12: discord.Member = None,
                        player13: discord.Member = None, player14: discord.Member = None,
                        player15: discord.Member = None, player16: discord.Member = None,
                        player17: discord.Member = None, player18: discord.Member = None,
                        player19: discord.Member = None, player20: discord.Member = None):
    if hours < 0 or hours > 72:
        await interaction.response.send_message(
            "❌ Hour count must be between 0 and 72.", ephemeral=True
        )
        return
    raw = [player1, player2, player3, player4, player5, player6, player7,
           player8, player9, player10, player11, player12, player13, player14,
           player15, player16, player17, player18, player19, player20]
    allowed = [m for m in raw if m is not None]
    required = len(allowed) if allowed else 0
    if required == 0:
        await interaction.response.send_message(
            "❌ You must specify at least one player.", ephemeral=True
        )
        return
    allowed_ids = {m.id for m in allowed}
    allowed_mentions = " ".join(m.mention for m in allowed)
    deadline_str = (datetime.utcnow() + timedelta(hours=hours)).strftime("%H:%M UTC")

    embed = discord.Embed(
        title="⏱️ Ready Check",
        description=(
            f"**{required} players** needed — react with {READY_EMOJI} to mark yourself ready!\n\n"
            f"{('⬜' * required)}  `0/{required}`\n\n"
            f"Required: {allowed_mentions}\n\n"
            f"⏰ Deadline: **{deadline_str}** ({hours}h from now)"
        ),
        color=discord.Color.orange(),
        timestamp=datetime.utcnow(),
    )
    embed.set_footer(text=f"Started by {interaction.user.display_name}")

    await interaction.response.send_message(content=allowed_mentions, embed=embed)
    message = await interaction.original_response()
    await message.add_reaction(READY_EMOJI)

    session = TimerSession(interaction.channel, required, message.id, allowed_ids, hours)
    active_timers[message.id] = session

    # Start the countdown task
    session.task = asyncio.create_task(run_timer(session, message))


# ── Timer Task ─────────────────────────────────────────────────────────────────
async def run_timer(session: TimerSession, message: discord.Message):
    """Waits for the deadline, then fires the timeout if not already completed."""
    total_seconds = session.hours * 3600
    await asyncio.sleep(total_seconds)

    if not session.completed:
        session.completed = True
        active_timers.pop(session.message_id, None)

        # Edit the original embed to show timed-out state
        try:
            msg = await session.channel.fetch_message(session.message_id)
            embed = discord.Embed(
                title="⌛ Timer Expired",
                description=(
                    f"Only **{session.count}/{session.required}** players readied up in time.\n\n"
                    f"{session.progress_bar()}"
                ),
                color=discord.Color.red(),
                timestamp=datetime.utcnow(),
            )
            embed.set_footer(text="Better luck next time!")
            await msg.edit(embed=embed)
        except discord.NotFound:
            pass

        sim_helper = discord.utils.get(session.channel.guild.roles, name="Sim Helper")
        role_mention = sim_helper.mention if sim_helper else "@Sim Helper"
        not_ready = session.allowed_ids - session.reactors
        late_mentions = " ".join(f"<@{uid}>" for uid in not_ready)
        await session.channel.send(
            f"⌛ Too late {late_mentions}! Only `{session.count}/{session.required}` players were ready. "
            f"{role_mention} Time to sim anyway."
        )


async def refresh_embed(session: TimerSession):
    """Update the progress embed after each reaction change."""
    try:
        msg = await session.channel.fetch_message(session.message_id)
        remaining_secs = max(0, (session.deadline - datetime.utcnow()).total_seconds())
        h, rem = divmod(int(remaining_secs), 3600)
        m = rem // 60
        deadline_str = f"{h}h {m}m remaining"

        embed = discord.Embed(
            title="⏱️ Ready Check",
            description=(
                f"**{session.required} players** needed — react with {READY_EMOJI} to mark yourself ready!\n\n"
                f"{session.progress_bar()}\n\n"
                f"⏰ {deadline_str}"
            ),
            color=discord.Color.orange(),
            timestamp=datetime.utcnow(),
        )
        embed.set_footer(text=msg.embeds[0].footer.text if msg.embeds else "")
        await msg.edit(embed=embed)
    except (discord.NotFound, IndexError):
        pass


async def check_completion(session: TimerSession):
    """Fires the all-ready announcement if threshold is met."""
    if session.count >= session.required and not session.completed:
        session.completed = True
        if session.task:
            session.task.cancel()
        active_timers.pop(session.message_id, None)

        try:
            msg = await session.channel.fetch_message(session.message_id)
            embed = discord.Embed(
                title="✅ All Players Ready!",
                description=(
                    f"All **{session.required}/{session.required}** players have readied up!\n\n"
                    f"{session.progress_bar()}"
                ),
                color=discord.Color.green(),
                timestamp=datetime.utcnow(),
            )
            embed.set_footer(text="Let's go!")
            await msg.edit(embed=embed)
        except discord.NotFound:
            pass

        # Mention everyone who reacted
        sim_helper = discord.utils.get(session.channel.guild.roles, name="Sim Helper")
        role_mention = sim_helper.mention if sim_helper else "@Sim Helper"
        await session.channel.send(
            f"🟢 **All players readied up!** {role_mention} get to work!"
        )


# ── Reaction Events ────────────────────────────────────────────────────────────
@bot.event
async def on_raw_reaction_add(payload: discord.RawReactionActionEvent):
    if payload.user_id == bot.user.id:
        return
    session = active_timers.get(payload.message_id)
    if not session:
        return
    if str(payload.emoji) != READY_EMOJI:
        return

    if session.allowed_ids and payload.user_id not in session.allowed_ids:
        return  # This person doesn't count
    session.reactors.add(payload.user_id)   
    await refresh_embed(session)
    await check_completion(session)


@bot.event
async def on_raw_reaction_remove(payload: discord.RawReactionActionEvent):
    if payload.user_id == bot.user.id:
        return
    session = active_timers.get(payload.message_id)
    if not session or session.completed:
        return
    if str(payload.emoji) != READY_EMOJI:
        return

    session.reactors.discard(payload.user_id)
    await refresh_embed(session)


# ── Startup ────────────────────────────────────────────────────────────────────
@bot.event
async def on_ready():
    await tree.sync()
    print(f"✅ Logged in as {bot.user} (ID: {bot.user.id})")
    print(f"   Slash commands synced. Use /timer <number> in your server.")


if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    load_dotenv()
    token = os.environ.get("DISCORD_TOKEN")
    if not token:
        print("❌  Set the DISCORD_TOKEN environment variable before running.")
        raise SystemExit(1)
    bot.run(token)
