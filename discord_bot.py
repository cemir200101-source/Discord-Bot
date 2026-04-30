import discord
from discord.ext import commands
import sqlite3
from google import genai

# --- VERİTABANI BAĞLANTISI ---
db = sqlite3.connect("server_database.db")
cursor = db.cursor()
cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        message_number INTEGER DEFAULT 0
    )
""")
db.commit()

# --- GEMINI SETTINGS ---
gemini_client = genai.Client(api_key="[YOUR_GEMINI_API_KEY]")

# --- BOT SETTINGS ---
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="-", intents=intents)

@bot.event
async def on_ready():
    print(f"Bot '{bot.user}' ready!")

@bot.event
async def on_member_join(member):
    channel = member.guild.system_channel
    if channel:
        await channel.send(f"{member.mention} Just now joined to the server, and total number of users are {member.guild.member_count}!")

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # 1. Veritabanı Güncelleme
    cursor.execute("""
        INSERT INTO users (user_id, username, message_number) VALUES (?, ?, 1)
        ON CONFLICT(user_id) DO UPDATE SET
        message_count = message_number + 1,
        username = ?
    """, (message.author.id, message.author.name, message.author.name))
    db.commit()

    # 2. Etiketlenme Kontrolü
    if bot.user.mentioned_in(message):
        clean_message = message.content.replace(f"<@!{bot.user.id}>", "").replace(f"<@{bot.user.id}>", "").strip()

        if clean_message == "":
            await message.reply("You tagged me for an empty message?")
        else:
            async with message.channel.typing():
                cursor.execute("SELECT message_number FROM users WHERE user_id = ?", (message.author.id,))
                row = cursor.fetchone()
                m_sayisi = row[0] if row else 0

                prompt = f"You are an unpredictable Discord assistant, and you generally answer calmly but for users that ask too many questions in a short time, you can go crazy. Kullanıcı: {message.author.name}. " \
                         f" Question: {clean_message}"
                
                response = gemini_client.models.generate_content(
                    model="gemini-2.0-flash",
                    contents=prompt
                )
                await message.reply(response.text)

    await bot.process_commands(message)

@bot.command()
async def stats(ctx):
    cursor.execute("SELECT message_number FROM users WHERE user_id = ?", (ctx.author.id,))
    result = cursor.fetchone()

    if result:
        await ctx.send(f"{ctx.author.name}, sent {result[0]} messages in total!")
    else:
        await ctx.send("sent 0 messages yet")


bot.run("[YOUR_DISCORD_BOT_TOKEN]")