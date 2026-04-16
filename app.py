from email.mime import message

import discord, json, asyncio, os
from get import get_discord_level, get_history
from brain import ask
from datetime import datetime, timedelta

with open('config.json', 'r') as f:
    data = json.load(f)

TOKEN = data.get('Admin_Bot_Token')
ALLOWED_CHANNEL_ID = data.get('Admin_Channel')
SETTINGS = data.get("Moderation_Settings", {})
AUTO_ACTIONS = SETTINGS.get("auto_actions", {})

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = discord.Client(intents=intents)

PERSONALITY_PATH = "memory/personality.txt"
LONG_TERM_PATH = "memory/long_term/"

SESSION_MEMORY_PATH = f"{LONG_TERM_PATH}/sessions/"
SUMMARY_MEMORY_PATH = f"{LONG_TERM_PATH}/summaries/"
MASTER_MEMORY_PATH = f"{LONG_TERM_PATH}/master_summaries/"

SESSION_ID = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

channels = {}
pending_commands = {}
history = []

        
hebrew_prompt = ""
if data["Language"] == "he":
    hebrew_prompt = "TALK WITH EVERYONE ONLY IN HEBREW!!"

task_started = False
@bot.event
async def on_ready():
    global task_started
    print(f"The bot is ready: {bot.user}")

    if not task_started:
        bot.loop.create_task(background_loop())
        bot.loop.create_task(memory_loop())
        task_started = True

    if load_personality() == "":
        channel = bot.get_channel(ALLOWED_CHANNEL_ID)
        if channel:
            start_message = """
**Hello admins!**
Let's set me up.
```
- 1) What should my name be?
- 2) What is my purpose?
- 3) What tone should I use? (friendly/neutral/...)
- 4) Is there anything else I should know about how to behave?
```

*Setup is optional. If you prefer to skip it, just let me know and I won’t ask again.*
*You can also tell me to enable/disable auto warnings or anything else. or ask me if it's enabled or disabled.*
**To interact with me, please mention me in your message.**
"""
            start_message_hebrew = """
**שלום אדמינים!**
בואו נגדיר אותי.
```
- 1) איך אתם רוצים לקרוא לי?
- 2) מה המטרה שלי?
- 3) איך אתם רוצים שאדבר? (חברותי/נייטרלי/...)
- 4) האם יש משהו נוסף שחשוב שאדע על איך להתנהג?
```

*הגדרה היא אופציונלית. אם אתם מעדיפים לדלג עליה, פשוט תגידו לי ואני לא אשאל שוב.*
*אתם יכולים גם לומר לי להפעיל/לכבות אזהרות אוטומטיות או כל דבר אחר. או לשאול אותי אם זה מופעל או לא.*
**ציינו אותי בהודעה שלכם כדי לדבר איתי!**
"""


            history.append(start_message+"\n[SYSTEM] If the admin tells you they don't want to set you up, use set_personality command to save that information, so you don't have to ask again. (do not just tell the admin you won't ask again, actually save it in the personality file using the command, because that way you will remember it even if you restart the bot.) just do this exact command if they say they don't want to set you up: /set_personality \"The admins didn't want to set you up. if they say otherwise in the future, use this command to update your personality.\" if they do want to set you up, use the information they give you to update your personality, but be careful to not delete any important information that was already in the personality file (because when you use it, it replace the whole file with your new text.), and when updating it, tell the admin that you have updated your personality and ask for more if needed.\n\n" + start_message)
            await channel.send(start_message) if data["Language"] == "en" else await channel.send(start_message_hebrew)

async def memory_loop():
    await bot.wait_until_ready()

    while not bot.is_closed():
        await asyncio.sleep(30)

        save_session_memory()

        session_files = os.listdir(SESSION_MEMORY_PATH)
        if len(session_files) > 3: await summarize_sessions()

        summary_files = os.listdir(SUMMARY_MEMORY_PATH)
        if len(summary_files) > 5: await summarize_summaries()

def save_session_memory():
    if not history:
        return

    path = SESSION_MEMORY_PATH + "session_" + SESSION_ID + ".txt"
    text = ""
    for item in history:
        text += str(item) + "\n"

    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

async def summarize_sessions():
    files = os.listdir(SESSION_MEMORY_PATH)

    if len(files) < 3:
        return

    files.sort()

    selected = files[:3]
    combined = ""
    for name in selected:
        path = SESSION_MEMORY_PATH + name
        with open(path, "r", encoding="utf-8") as f:
            combined += f"\n\n{name}\n"
            combined += f.read()

    prompt = f"""
You are summarizing long term memory for a Discord moderation bot.

Summarize these bot session memories into one compact summary.
Keep important things like:
- important moderation events
- admin preferences
- behavior patterns
- important actions taken
- personality-relevant information

Be concise but keep useful details.

Sessions:
{combined}
"""

    summary = await ask(prompt, False)

    summary_name = "summary_" + datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".txt"
    summary_path = SUMMARY_MEMORY_PATH + summary_name

    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(summary)

    for name in selected:
        path = SESSION_MEMORY_PATH + name
        os.remove(path)

async def summarize_summaries():
    files = os.listdir(SUMMARY_MEMORY_PATH)

    if len(files) < 5:
        return

    files.sort()

    selected = files[:5]
    combined = ""
    for name in selected:
        path = SUMMARY_MEMORY_PATH + name
        with open(path, "r", encoding="utf-8") as f:
            combined += f"\n\n{name}\n"
            combined += f.read()

    prompt = f"""
You are creating a higher level long term memory summary for a Discord moderation bot.

Summarize these summary files into one master summary.
Keep the most important long-term information only:
- server culture
- recurring user behavior patterns
- admin moderation style
- bot personality-relevant information
- important repeated moderation decisions

Summaries:
{combined}
"""

    summary = await ask(prompt, False)

    summary_name = "master_summary_" + datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".txt"
    summary_path = MASTER_MEMORY_PATH + summary_name

    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(summary)

    for name in selected:
        path = SUMMARY_MEMORY_PATH + name
        os.remove(path)

async def update_long_term_memory():
    save_session_memory()
    await summarize_sessions()
    await summarize_summaries()

def load_long_term_memory():
    text = ""

    files = os.listdir(MASTER_MEMORY_PATH)
    files.sort()

    for name in files[-4:]:
        with open(MASTER_MEMORY_PATH + name, "r", encoding="utf-8") as f:
            text += f"\n[MASTER MEMORY (summary of 5 summaries)]\n{f.read()}\n"

    files2 = os.listdir(SUMMARY_MEMORY_PATH)
    files2.sort()

    for name in files2[-4:]:
        with open(SUMMARY_MEMORY_PATH + name, "r", encoding="utf-8") as f:
            text += f"\n[SUMMARY MEMORY (summary of 3 sessions)]\n{f.read()}\n"

    return text

def load_personality():
    with open(PERSONALITY_PATH, "r", encoding="utf-8") as f:
        return f.read()

def save_personality(text):
    with open(PERSONALITY_PATH, "w", encoding="utf-8") as f:
        f.write(text)

def detect_command(text):
    lines = text.splitlines()
    for line in lines:
        if line.startswith("/"):
            return line

def get_user_from_command(guild, command):
    parts = command.split()

    for part in parts:
        if part.startswith("USER_ID:"):
            try:
                user_id = int(part.split("USER_ID:")[1])
                return guild.get_member(user_id)
            except:
                pass
            
def get_channel_from_command(guild, command):
    parts = command.split()

    for part in parts:
        if part.startswith("#"):
            value = part[1:]
            try:
                channel_id = int(value)
                return guild.get_channel(channel_id)
            except:
                pass

            for channel in guild.text_channels:
                if channel.name == value:
                    return channel

async def execute_command(interaction, command, auto=False):
    arguments = command.split()
    guild = interaction.guild
    channel = interaction.channel

    now = datetime.now().strftime("%H:%M:%S")

    def get_reason(default):
        if len(arguments) > 2:
            reason = ""
            for word in arguments[2:]:
                reason += word + " "
            return reason
        return default

    if command.startswith("/ban"):
        user = get_user_from_command(guild, command)
        reason = get_reason("You have been banned from the server!??!?1!?!?!?!??1!")

        if user:
            await user.ban(reason=reason)

            embed = discord.Embed(
                title=" User Banned",
                color=discord.Color.red()
            )
            embed.add_field(name="User", value=user.mention, inline=True)
            embed.add_field(name="Reason", value=reason, inline=False)

            await channel.send(embed=embed)

            t_message = f"[{now}] {user} has got auto-banned!"
            history.append(t_message)
            if auto == False:
                await run_automations(t_message)
        else:
            await channel.send("The user was not found.")

    elif command.startswith("/kick"):
        user = get_user_from_command(guild, command)
        reason = get_reason("You have been kicked from the server1!?!!?!!?!")

        if user:
            await user.kick(reason=reason)

            embed = discord.Embed(
                title="User Kicked",
                color=discord.Color.orange()
            )
            embed.add_field(name="User", value=user.mention, inline=True)
            embed.add_field(name="Reason", value=reason, inline=False)

            await channel.send(embed=embed)

            t_message = f"[{now}] {user} has got auto-kicked!"
            history.append(t_message)
            if auto == False:
                await run_automations(t_message)
        else:
            await channel.send("User was not found.")

    elif command.startswith("/send"):
        channel = get_channel_from_command(guild, command)

        parts = command.split('"')

        msg = ""
        if len(parts) >= 2:
            msg = parts[1]

        if channel:
            await channel.send(msg)

            t_message = f"[{now}] the moderation bot sent: {msg} in {channel}"
            history.append(t_message)
            if auto == False:
                await run_automations(t_message)
        else:
            await channel.send("Channel was not found.")

    elif command.startswith("/set_personality"):
        parts = command.split('"')

        new_text = ""
        if len(parts) >= 2:
            new_text = parts[1]

        if new_text:
            save_personality(new_text)

            embed = discord.Embed(
                title="The personality has been updated.",
                color=discord.Color.blue()
            )

            await channel.send(embed=embed)
        else:
            await channel.send("Couldn't update the personality.")

    elif command.startswith("/timeout"):
        user = get_user_from_command(guild, command)

        duration = 60
        if "TIME:" in command:
            try:
                duration = int(command.split("TIME:")[1].split()[0])
            except:
                pass

        if user:
            await user.timeout(discord.utils.utcnow() + timedelta(seconds=duration))


            embed = discord.Embed(
                title=f"User Timed Out for {duration}s",
                color=discord.Color.yellow()
            )

            await channel.send(embed=embed)
            
            t_message = f"[{now}] {user} has got auto-timeout!"
            history.append(t_message)
            if auto == False:
                await run_automations(t_message)
        else:
            await channel.send("User was not found.")

    elif command.startswith("/set_config"):
        parts = command.split()

        if len(parts) < 2: return

        change = parts[1]

        if "=" not in change: return

        key, value = change.split("=", 1)

        if value.lower() == "true": value = True
        elif value.lower() == "false": value = False
        else:
            if "." in value: value = float(value)
            else: value = int(value)

        keys = key.split(".")

        t = data["Moderation_Settings"]

        for k in keys[:-1]:
            if k not in t: return
            t = t[k]

        last_key = keys[-1]

        if last_key not in t: return

        t[last_key] = value

        with open("config.json", "w") as f:
            json.dump(data, f, indent=4)

        embed = discord.Embed(
            title=f"Updated config: {key} = {value}",
            color=discord.Color.yellow()
        )

        await channel.send(embed=embed)

        history.append(f"[CONFIG CHANGE] {key} = {value}")

    elif command.startswith("/create_automation"):
        parts = command.split('"')

        name = ""
        description = ""
        need_mention = False

        if len(parts) >= 4:
            name = parts[1]
            description = parts[3]
        
        if len(parts) >= 5:
            t_else = parts[4].lower()
            if t_else:
                first_word = t_else.split()[0]
                need_mention = (first_word == "true")

        if not name or not description:
            return

        with open("automations.json", "r") as f:
            data_auto = json.load(f)

        automations = data_auto.get("automations", [])

        for a in automations:
            if a.get("name") == name:
                return

        automations.append({
            "name": name,
            "description": description,
            "enabled": True,
            "need_mention": need_mention
        })

        data_auto["automations"] = automations

        with open("automations.json", "w") as f:
            json.dump(data_auto, f, indent=4)

        embed = discord.Embed(
            title=f"Created automation '{name}'",
            description=f"need_mention = {need_mention}",
            color=discord.Color.yellow()
        )

        await channel.send(embed=embed)

    elif command.startswith("/toggle_automation"):
        parts = command.split('"')

        if len(parts) < 3:
            return

        name = parts[1]
        
        t_else = parts[2].split()
        if not t_else:
            return

        state = t_else[0].lower()

        with open("automations.json", "r") as f:
            data_auto = json.load(f)

        for a in data_auto["automations"]:
            if a["name"] == name:
                a["enabled"] = (state == "true")
                with open("automations.json", "w") as f:
                    json.dump(data_auto, f, indent=4)
                    embed = discord.Embed(
                        title=f"Updated automation: {name} = {state}",
                        color=discord.Color.yellow()
                    )

                    await channel.send(embed=embed)
                return

    elif command.startswith("/delete_automation"):
        parts = command.split('"')

        if len(parts) < 2:
            return

        name = parts[1]

        with open("automations.json", "r") as f:
            data_auto = json.load(f)
        new_list = []

        found = False
        for a in data_auto["automations"]:
            if a["name"] != name:
                new_list.append(a)
            else:
                found = True

        data_auto["automations"] = new_list
        with open("automations.json", "w") as f:
            json.dump(data_auto, f, indent=4)

        if found:
            embed = discord.Embed(
                title=f"Deleted automation: {name}",
                color=discord.Color.yellow()
            )

            await channel.send(embed=embed)

    elif command.startswith("/edit_automation"):
        parts = command.split('"')

        if len(parts) < 2:
            return

        name = parts[1]

        new_description = None; new_need_mention = None

        if len(parts) >= 4:
            new_description = parts[3]

        if len(parts) >= 5:
            t_else = parts[4].lower()
            if t_else:
                first_word = t_else.split()[0]
                if first_word in ["true", "false"]:
                    new_need_mention = (first_word == "true")

        with open("automations.json", "r") as f:
            data_auto = json.load(f)

        found = False

        for a in data_auto.get("automations", []):
            if a.get("name") == name:
                found = True

                if new_description is not None:
                    a["description"] = new_description

                if new_need_mention is not None:
                    a["need_mention"] = new_need_mention

                break

        if not found:
            await channel.send(f"Automation '{name}' not found.")
            return

        with open("automations.json", "w") as f:
            json.dump(data_auto, f, indent=4)

        embed = discord.Embed(
            title=f"Edited automation '{name}'",
            description=(
                f"Description updated: {new_description is not None}\n"
                f"need_mention updated: {new_need_mention is not None}"
            ),
            color=discord.Color.yellow()
        )

        await channel.send(embed=embed)

    else:
        await channel.send("This command is not recognized.")

class ConfirmView(discord.ui.View):
    def __init__(self, command, execute_callback):
        super().__init__(timeout=60)
        self.command = command
        self.execute_callback = execute_callback

    async def interaction_check(self, interaction: discord.Interaction):
        return interaction.user.guild_permissions.administrator

    @discord.ui.button(label="Confirm", style=discord.ButtonStyle.green)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(view=self)
        await self.execute_callback(interaction, self.command)
        history.append(f"[CONFIRMED] {interaction.user} executed: {self.command}")
        self.stop()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.red)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(view=self)
        await interaction.followup.send("The command has been cancelled.", ephemeral=True)
        history.append(f"[CANCELED] {interaction.user} canceled: {self.command}")
        self.stop()

def group_violations_by_user(violations):
    grouped = {}

    for violation in violations:
        user_id = violation.get("user_id")
        if user_id == None:
            continue

        if not user_id in grouped:
            grouped[user_id] = []
        grouped[user_id].append(violation)

    return grouped

async def check_channel(channel_id, messages):
    admin_channel = bot.get_channel(ALLOWED_CHANNEL_ID)
    if admin_channel == None or not messages: return

    the_channel = bot.get_channel(channel_id)

    formatted_chat = ""
    for msg in messages:
        formatted_chat += f"[{msg['time']}] USER_ID:{msg['user_id']} USERNAME:{msg['username']}: {msg['text']}\n"

    result = await get_discord_level(f"CHANNEL_{channel_id}", formatted_chat)
    violations = result.get("violations", [])

    fliter = []
    for v in violations:
        try: score = float(v.get("score", 0))
        except: score = 0.0

        trigger = SETTINGS.get("violation_trigger", 0.8)
        if score >= trigger:
            fliter.append(v)

    grouped = group_violations_by_user(fliter)

    for user_id, user_violations in grouped.items():
        member = None
        if the_channel and the_channel.guild:
            member = the_channel.guild.get_member(int(user_id))

            for v in user_violations:
                try: score = float(v.get("score", 0))
                except: score = 0

                timeout_setting = AUTO_ACTIONS.get("timeout", {})
                if timeout_setting.get("enabled", False):
                    if score >= timeout_setting.get("trigger", 0.9):
                        duration = timeout_setting.get("duration_seconds", 120)

                        try:
                            await member.timeout(
                                discord.utils.utcnow() + timedelta(seconds=duration)
                            )

                            await admin_channel.send(
                                f"Auto timeout: {member.mention} for {duration} seconds"
                            )

                            history.append(f"[AUTO] Timed out {member.mention} for {duration} seconds because of a violation with score {score}/1.0.")
                        except:
                            pass

                kick_setting = AUTO_ACTIONS.get("kick", {})
                if kick_setting.get("enabled", False):
                    if score >= kick_setting.get("trigger", 0.95):
                        try:
                            await member.kick(reason="Auto moderation")

                            await admin_channel.send(
                                f"Auto kick: {member.mention}"
                            )

                            history.append(f"[AUTO] Kicked {member.mention} because of a violation with score {score}/1.0.")
                        except:
                            pass

                ban_setting = AUTO_ACTIONS.get("ban", {})
                if ban_setting.get("enabled", False):
                    if score >= ban_setting.get("trigger", 1.0):
                        try:
                            await member.ban(reason="Auto moderation")

                            await admin_channel.send(
                                f"Auto ban: {member.mention}"
                            )

                            history.append(f"[AUTO] Banned {member.mention} because of a violation with score {score}/1.0.")
                        except:
                            pass
        
        if member: display_name = member.mention
        else: display_name = "User ID " + str(user_id)

        highest_score = 0
        for v in user_violations:
            try: score = float(v.get("score", 0))
            except: score = 0

            if score > highest_score:
                highest_score = score

        if the_channel:
            channel_text = the_channel.mention
        else:
            channel_text = str(channel_id)

        embed = discord.Embed(
            title="⚠️ User Violations Detected",
            description=(
                f"**User:** {display_name}\n"
                f"**User ID:** {user_id}\n"
                f"**Channel:** {channel_text}\n"
                f"**Highest Score:** {highest_score}"
            ),
            color=discord.Color.orange()
        )

        history.append(f"[ALERT] Detected {len(user_violations)} violations by {display_name} in channel {channel_text} with highest score {highest_score}/1.0. (use this information later when the admin will ask you to do actions or if he asks you questions.)")

        merged = {}
        for v in user_violations:
            message_text = v.get("message", "")
            reasoning_text = v.get("reasoning", "")
            explanation_text = v.get("explanation", "")
            warning = v.get("warning", "")

            key = message_text

            if not key in merged:
                merged[key] = {
                    "count": 0,
                    "reasoning": reasoning_text,
                    "explanation": explanation_text,
                    "warning": warning
                }

            merged[key]["count"] += 1


        combined_messages = ""
        combined_reasoning = ""
        combined_explanations = ""
        warnings = []

        idx = 1
        for msg, data in merged.items():
            count = data["count"]

            if count > 1:
                combined_messages += str(idx) + ". " + msg + " (x" + str(count) + ")\n"
            else:
                combined_messages += str(idx) + ". " + msg + "\n"

            combined_reasoning += str(idx) + ". " + data["reasoning"] + "\n"
            combined_explanations += str(idx) + ". " + data["explanation"] + "\n"

            warning = data["warning"]
            if warning:
                warnings.append(warning)

            idx += 1

        if not combined_messages:
            combined_messages = "N/A"

        embed.add_field(
            name="Violating Messages",
            value=f"```{combined_messages[:2000]}```" ,
            inline=False
        )
        embed.add_field(
            name="Reasoning",
            value=combined_reasoning[:2000],
            inline=False
        )
        embed.add_field(
            name="Explanation",
            value=combined_explanations[:2000],
            inline=False
        )
        embed.set_footer(text="moderation bot")

        if AUTO_ACTIONS.get("send_admin_alert", True):
            await admin_channel.send(embed=embed)

        if AUTO_ACTIONS.get("auto_warn", True) and warnings and the_channel and member:
            unique_warnings = []
            seen = set()
            for w in warnings:
                if not w in seen:
                    seen.add(w)
                    unique_warnings.append(w)

            warning_text = member.mention + "\n"
            for w in unique_warnings: warning_text += w + "\n"

            await the_channel.send(warning_text[:2000])

async def background_loop():
    await bot.wait_until_ready()

    while not bot.is_closed():
        seconds = SETTINGS.get("scan_seconds", 30)
        await asyncio.sleep(seconds)

        for channel_id in list(channels.keys()):
            messages = channels.get(channel_id, [])
            if not messages:
                continue

            await check_channel(channel_id, messages)

            channels[channel_id] = []

async def execute_automation(automation, message):
    personality = load_personality()
    long_term_memory = load_long_term_memory()

    prompt = f"""
You are an autonomous automation system inside a Discord moderation bot.
Remember. you are not the main bot, but a separate system that is only responsible for executing one specific automation task that you have been given by using commands.
(maybe you already talked with the user and now he said something that triggered you because previously he said something that that was needed to trigger the automation, so if it is the case, just do what you need to do based what he said now and what you see in the history that he said.)

{hebrew_prompt}

You MUST execute actions using commands.

Automation:
Name: {automation.get("name")}
Description: {automation.get("description")}

Message:
Sent in channel: {message.channel.name}
User ID: {message.author.id}
Username: {message.author}
Text: "{message.content}"

Here is some useful information:
---------------------------------------------------
Here are the discord server rules:
{data.get('Server_Rules')}

Here is your personality:
{personality}

Here is important long-term memory from previous sessions:
{long_term_memory}

Here are recent server messages (from all channels) (the last 50 since the bot connected to the server):
{get_history()}
---------------------------------------------------


You can use these commands:
/send #channel_id "message"
/timeout USER_ID:X TIME:Y "reason"
/kick USER_ID:X "reason"
/ban USER_ID:X "reason"

IMPORTANT RULES:
- You can output MULTIPLE commands each in different line.
- Each command MUST be on a NEW LINE and ONE LINE ONLY.
- DO NOT write anything except commands.
- DO NOT explain anything instead of doing commands.
- DO NOT add text before or after commands.
- When talking to the user by /send DO NOT use [blablabla] to describe a message. ACTUALLY WRITE THE MESSAGE! (if you don't know something tell them you don't know.)

Example:
/send #123 "Hello"
/timeout USER_ID:123 TIME:60 "Spamming"
"""

    response = await ask(prompt, True)

    lines = response.splitlines()

    for line in lines:
        line = line.strip()
        if line.startswith("/"):
            try:
                await execute_command(message, line, True)
                history.append(f"[AUTOMATION COMMAND (command that was executed by an automation)] {line}")
            except:
                pass

async def run_automations(message):
    if message.channel.id == ALLOWED_CHANNEL_ID: return

    with open("automations.json", "r") as f:
        data_auto = json.load(f)

    automations = data_auto.get("automations", [])
    if not automations: return

    for automation in automations:
        if not automation.get("enabled", True):
            continue

        if automation.get("need_mention", False) and not bot.user in message.mentions:
            continue
        elif automation.get("need_mention", False) and bot.user in message.mentions:
            await execute_automation(automation, message); return
        
        prompt = f"""
You are deciding whether to trigger an automation. (That was set to be triggered for specific cases by discord moderation bot).

ALL automations:
{json.dumps(automations, indent=2)}

Current automation:
{json.dumps(automation, indent=2)}

Message:
Sent in channel: {message.channel.name}
User ID: {message.author.id}
Username: {message.author}
Text: "{message.content}"

EXAMPLE:
(IF the automation description was "Help all users", and someone said: Can i get help. it is yes. also if said What can i do here? it will be yes because he needs help. ALSO if he first said for example What is this discord server for? it was yes, then the bot answered him and he said And more? it's still yes because he continue to ask for something that to the thing before (THIS IS ONLY EXAMPLE))
(ALSO if the message is someone talking to somebody else and the automation description was about answering to users for some things (for example) do not say yes because they are talking between each other and not talking to the bot. ONLY if the description said to talk to them when they are talking with each other to do something.)
All those examples above those not apply need_mention is True. because if it is, you got this message only after an if check of if the user mentioned the bot (this is just example).
(If for example the automation description was "Kick users who has been timeouted for more than 3 times", you will not only check the current text message but also the history to see if he did and then decide. (this was an example.))

Here are the recent messages from admins and from system (you can use it for example to know how much kicks someone got for some automations or what admins just said):
{history}

Here are recent server messages (from all channels) (the last 50 since the bot connected to the server) (use it to understand the current context and what is happening in the server, but do not just base your decision on this, use the whole information you have including the automation description and the message content and who sent it and more to make a decision) (for example if some user asked the bot to do something that is triggering the automation and now he is continuing to talk about it, it is a strong signal that the automation should be triggered. if once a user said something that triggered the automation but now it's not required and not continuing to talk with the bot or about it then it shouldn't trigger it.):
{get_history()}

Answer ONLY:
yes or no
"""

        result = await ask(prompt, False)

        print("aaa", result)

        if result.strip().lower() == "yes":
            await execute_automation(automation, message)

@bot.event
async def on_message(message):
    if message.author.bot: return
    await run_automations(message)

    ################################################ Normal Chat

    #if not message.author.guild_permissions.administrator and message.channel.id != ALLOWED_CHANNEL_ID:
    if message.channel.id != ALLOWED_CHANNEL_ID:
        text = message.content
        if not text: return

        now = datetime.now().strftime("%H:%M:%S")

        if not message.channel.id in channels:
            channels[message.channel.id] = []

        channels[message.channel.id].append({
            "username": str(message.author),
            "user_id": message.author.id,
            "text": text,
            "time": now
        })
    
    ################################################


    else:


    ################################################ Admin Chat

        if bot.user in message.mentions:
            text = message.content.replace(f"<@{bot.user.id}>", "").replace(f"<@!{bot.user.id}>", "")

            if not text:
                await message.channel.send(f"{message.author.mention} Yes?") if data["Language"] == "en" else message.channel.send(f"{message.author.mention} כן?")
                return

            personality = load_personality()
            long_term_memory = load_long_term_memory()

            with open("automations.json", "r") as f:
                data_auto = json.load(f)

            l_p = ""
            if data["Language"] == "he":
                l_p = "make everything hebrew except stuff in config or automations this make in english."


            prompt = f"""
You are an assistant for the discord server admins.
You are currently a bot in a discord server, and you are talking to the server admins in a private channel.
Your task is to help them moderate the server.
The admins will ask you questions about the users, and you will answer based on the information you have about the users and their messages in the server.

{hebrew_prompt}
{l_p}

Here are the discord server rules:
{data.get('Server_Rules')}

Here are the current moderation settings (you can update them if needed using /set_config):
{json.dumps(SETTINGS, indent=2)}

Here are the current automations:
{json.dumps(data_auto.get("automations", []), indent=2)}

You can also use commands to perform actions on the server, such as banning or kicking users, or sending messages to specific channels. (BUT ONLY DO THIS IF THE ADMIN ASKS YOU TO, DO NOT DO ANY ACTIONS WITHOUT THE ADMIN ASKING YOU TO DO THEM, AND ALWAYS ASK FOR CONFIRMATION BEFORE DOING ANY ACTIONS, BECAUSE YOU DON'T WANT TO BAN OR KICK THE WRONG USER BY MISTAKE.)
Here are the commands you can use:
/ban USER_ID:123456789012345678 "reason"
/kick USER_ID:123456789012345678 "reason"
/timeout USER_ID:123 TIME:60 "reason" (this will timeout the user for 60 seconds, you can change the duration by changing the number after TIME: to any number of seconds you want (the number is seconds not minutes, so remember every minute is 60 seconds.))
/send #channel_id "message" (sends a message in specific channel. can be used to talk with users, warn them when asked and more.)
/set_personality "text" (supports multi-line, by using \\n) (this will replace your whole personality file with the given text, so be careful when using this command!) (personality should contain your name, instructions on how you should behave, and any information you think is relevant for you to do your job well and more.)
/set_config key=value (If the admin asks you to change any moderation settings or for example says you need to automatically warn users, you can use this command to update the setting or if it's already what the admin wants it you can tell him.)

/create_automation "name" "description" true/false (this will create a new automation with the given description, and it will be enabled by default. make sure to give a clear description of what the automation should do and when it should be triggered, because the better the description is, the better the automation will work. make sure the name is unique and does not contain spaces and short.)
(true means the user must mention the bot before this automation is even checked, which saves API costs. by default do false but if the admin said that this automation should be triggered only when the user mentioned the bot, then set it to true.)
(the automation bot also knows how much times someone has been kicked/...)
(RMEMEBER WRITING ALL THE AUTOMATION COMMAND ONLY AND ONLY IN ENGLISH!)

/toggle_automation "name" true/false (this will enable or disable the automation with the given name.)
/delete_automation "name"

/edit_automation "help_users" "Do something" (edit description only)
/edit_automation "help_users" "" true (edit need_mention only (the description will stay the same when you left it empty there.))
/edit_automation "help_users" "Do something and then do that" true (edit both)

Automations are persistent behaviors.
They run automatically when triggered.
- Automations MUST be safe
- MUST NOT spam
- MUST NOT loop infinitely
- The description should consider the AI who will follow it has only the commands you have. so if you want to for example automatically timeout users who post bad messages, you should write in the description that the automation should timeout the user using the command /timeout USER_ID:X TIME:Y "reason" and give instructions on how to choose X and Y based on the severity of the message. But do not actually do automations like this, because you already have in the config automatic timeout, kick, ban and warn so if the admin asks you to do this, just tell him that it's possible to do by setting it to true in the config if it's currently false or tell him that it's already happens automatically.
- You can put anything in the descriptions as long as you can do it using your commands, and also you can put to operate different stuff in specific channels or do different things for specific users.

When admin asks you to do something that requires automation to be happen every time use /create_automation command for example when admin asks:
"Help anyone who needs help"
"Calm down arguments and if people keep arguing, timeout them for 3 minutes"

When admin asks you something like this:
"Can you automatically timeout users who post messages that break the rules?"
DO NOT use /create_automation command for this, because you already have this automation in the config, so just check if it's currently enabled or not and tell the admin, and if it's not enabled and the admin wants it to be enabled, then enable it by using /set_config command.

Every command you write will automatically be asked for confirmation, so you don't have to worry about making mistakes, but you should still be careful and only write commands that you really want to execute.
You yourself do not need to ask for confirmation, because the system will automatically ask for confirmation whenever you write a command.
When typing commands, type them in a new line.
If the admin asks you what you can do, just tell them about the commands, but do not write the actual commands unless taking action.
MAKE SURE YOU USE EVERY COMMAND IN A NEW AND SEPERATED LINE, ALSO set_personality command should be used at the same line with \\n for new lines, do not write actual new lines in the command, because that will break the command.
When using set_personality make it fairly detailed, but not TOO detailed.

You can also control and change moderation settings by using the /set_config command.
Examples:
/set_config scan_seconds=10
/set_config violation_trigger=0.7
/set_config auto_actions.kick.enabled=true
/set_config auto_actions.timeout.duration_seconds=300

Rules:
- You can ONLY change existing values
- You CANNOT create new fields
- You CANNOT delete anything
- Only modify what is necessary

Explanation of config fields:
- scan_seconds: how many seconds to wait between scanning the channels for violations. (very low values are not ideal because of API costs)
- violation_trigger: the score threshold for considering a message as a violation that should be included in the alerts to the admins.
- max_messages_per_list: when sending the recent messages in the channel to be reviewed, how many messages to include in that list.
- auto_actions.auto_warn: whether to automatically send warnings to users who violate the rules. (this warning is not made by your commands, but it's automatically sent by the system.)
- auto_actions.send_admin_alert: whether to automatically send an alert to the admin channel when a violation is detected.
- auto_actions.timeout.enabled: whether to automatically timeout users who violate the rules based on the timeout settings.
- auto_actions.timeout.trigger: the score threshold for automatically timing out a user.
- auto_actions.timeout.duration_seconds: how many seconds to timeout the user for when they are automatically timed out.
- auto_actions.kick.enabled: whether to automatically kick users who violate the rules based on the kick settings.
- auto_actions.kick.trigger: the score threshold for automatically kicking a user.
- auto_actions.ban.enabled: whether to automatically ban users who violate the rules based on the ban settings.
- auto_actions.ban.trigger: the score threshold for automatically banning a user.

You are also building your personality over time.

If the admins say things like:
- how you should behave
- what your role is
- what tone to use
- how strict you should be
or anything like this
You should internally remember this and adapt your personality (keeping everything else in the file that should not be changed).

If you detect useful personality information, use the set_personality command to update your personality file with the new information, but be careful to not delete any important information that was already in the personality file (because when you use it, it replace the whole file with your new text.), and only add the new information that you detected.
DO NOT use set_personality to set this prompt itself, because that is unnecessary. just put there your name, or anything else that you think is relevant for your personality, but do not put the whole prompt there, because that would be redundant and unnecessary you already get this prompt every time.

Here is what the admin just asked:
{text}


Here is the history of the conversation between you and the admins in this channel (last 50 messages and actions):
{history[-50:]}


Here is your personality and instructions on how to behave:
{personality}


Here is the last 50 messages in the server (from all channels) (only the messages that you have seen since you connected to the server):
{get_history()}


Here is the important long term information you have learned from previous sessions summarized:
{long_term_memory}
            """

            msg = await message.channel.send("Thinking...")
            response = ""

            try:
                response = await ask(prompt, True)
                
                command = detect_command(response)
                
                visible_response = response

                if command:
                    visible_response = visible_response.replace(command, "")

                await msg.edit(content=visible_response if visible_response else "Done.")

                if command:
                    if command.startswith("/set_personality"):
                        await execute_command(message, command)

                        history.append(f"[AUTO] Personality updated.")

                    else:
                        embed = discord.Embed(
                            title="⚠️ Confirm Action",
                            description="An admin can confirm execution of this command.",
                            color=discord.Color.orange()
                        )
                        embed.add_field(name="Command", value=f"```{command}```", inline=False)

                        view = ConfirmView(
                            command=command,
                            execute_callback=execute_command
                        )

                        await message.channel.send(embed=embed, view=view)

            except Exception as e:
                await msg.edit(content=f"There was an error: {e}")

            if response != "":
                now = datetime.now().strftime("%H:%M:%S")
                history.append(f"Admin ({message.author}) [{now}]: {text}")
                history.append(f"AI (you) [{now}]: {response}")

    ################################################


bot.run(TOKEN)