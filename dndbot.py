import os
import re
import asyncio
import random
import aiohttp
import discord
import base64
import uuid
from discord.ext import commands
from discord import FFmpegPCMAudio
from dotenv import load_dotenv
from characters import CLASS_MAP

load_dotenv(override=True)
TOKEN = os.getenv('DISCORD_TOKEN').strip() if os.getenv('DISCORD_TOKEN') else None
ELEVENLABS_API_KEY = os.getenv('ELEVENLABS_API_KEY').strip() if os.getenv('ELEVENLABS_API_KEY') else None
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY').strip() if os.getenv('GEMINI_API_KEY') else None

intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', case_insensitive=True, intents=intents)

# Game State
dnd_channel_id = None
dnd_message_id = None
players = {} # dict mapping user_id -> {'class': str, 'voice_id': str, 'name': str}
adventure_premise = ""
chat_history = []
GM_VOICE_ID = "bwCXcoVxWNYMlC6Esa8u"
audio_lock = None

CLASS_VOICES = {
    '🪕': ('bard', 'a5zfmqTslZJBP0jutmVY'),
    '🧙': ('mage', 'JoYo65swyP8hH6fVMeTO'),
    '🪓': ('barbarian', 'rHWSYoq8UlV0YIBKMryp'),
    '🏹': ('ranger', 'huSf6WJX1X9lGY6I9CfQ'),
    '🗡️': ('rogue', '9aXPPY7Wu5ZfZ2pKeMMm'),
    '🔮': ('warlock', 'NvA7c85NkZVpFBAHHQQ3'),
    '🛡️': ('paladin', 'JVVJ6VsnUPJAdfGmEBGP'),
    '🐻': ('druid', 'RDSy0QN68yhrjuOgqzQ4'),
    '✨': ('cleric', 'qqKpdUwkD3h8VyDLKQyz'),
    '⚔️': ('fighter', 'OTMqA7lryJHXgAnPIQYt')
}

async def auto_insert_audio_tags(text: str, class_name: str = "adventurer") -> str:
    """Uses Gemini 1.5 Flash to dynamically analyze the text and prepend an ElevenLabs audio tag."""
    if not GEMINI_API_KEY:
        print("Warning: No Gemini API Key found. Skipping auto-tagging.")
        return text

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={GEMINI_API_KEY}"
    headers = {
        "Content-Type": "application/json"
    }
    
    personalities = {
        "bard": "Sassy girl who loves being the center of attention and raising her voice.",
        "mage": "Wise old mage who sees the best in people.",
        "barbarian": "Irrational, spontaneous, crazy, aggressive, speaks loudly and proudly, ogre-like.",
        "ranger": "Stoic, observant, close to nature, speaks softly but firmly.",
        "rogue": "Sneaky, sarcastic, quick-witted, speaks in a hushed or mischievous tone.",
        "warlock": "Mysterious, dark, dramatic, speaks with an eerie or commanding presence.",
        "paladin": "Righteous, bold, speaks with authority and a heroic voice.",
        "druid": "Serene, wise, speaks with a deep connection to the earth and nature.",
        "cleric": "Devout, compassionate, speaks with a soothing and holy presence.",
        "fighter": "Disciplined, battle-hardened, speaks with a commanding, gruff voice."
    }
    
    character_context = personalities.get(class_name.lower(), "A standard adventurer.")
    
    system_prompt = (
        f"You are a text processing tool for a text-to-speech engine. Your job is ONLY to prepend an audio tag to the exact text provided.\n"
        f"DO NOT respond to the text. DO NOT rewrite the text. DO NOT change a single word of the original text.\n\n"
        f"Context for choosing the best tag:\n"
        f"The speaker is a {class_name.capitalize()} with this personality: {character_context}\n\n"
        "Task:\n"
        "1. Read the provided text.\n"
        "2. Choose multiple appropriate audio tags from the list below if needed based on the speaker's personality and the emotion of the text.\n"
        "3. Output the chosen tag followed exactly by the original text.\n\n"
        "Available tags include:\n"
        "- Core Emotions: [happy], [sad], [excited], [frustrated], [tired], [nervous], [angry], [awe], [nostalgic]\n"
        "- Character Direction: [heroic voice], [pirate voice], [robotic tone], [fantasy narrator], [classic film noir], [commercial voice]\n"
        "- Volume & Tone: [whispers], [whispering], [under breath], [soft], [quiet], [off mic], [shouting], [yelling], [loudly], [bellowing], [projected], [on MIC]\n"
        "- Text Emphasis: [emphasized], [stress on next word], [understated]\n"
        "- Pacing & Timing: [fast], [rushed], [rapid-fire], [slow], [dragging], [leisurely], [pause], [dramatic pause], [breathes], [awkward silence]\n"
        "- Hesitation: [stammers], [stutter], [drawn out], [timidly]\n"
        "- Non-Verbal: [gasp], [sigh], [gulps], [swallows], [coughs], [clears throat], [laughs], [chuckles], [wheezing], [sobs], [crying], [thinking], [hesitates]\n"
        "- Dynamics: [interrupting], [overlapping], [cuts in], [leans closer], [French accent], [British accent], [American accent]\n\n"
        "Remember: You must output the exact original text. If no tag strongly applies, output the exact original text unmodified."
    )
    
    data = {
        "system_instruction": {
            "parts": [{"text": system_prompt}]
        },
        "contents": [
            {"parts": [{"text": text}]}
        ],
        "generationConfig": {
            "temperature": 0.4
        }
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data, headers=headers) as response:
                if response.status == 200:
                    result = await response.json()
                    new_text = result["candidates"][0]["content"]["parts"][0]["text"].strip()
                    print(f"[Gemini Auto-Tag] Original: '{text}' -> Tagged: '{new_text}'")
                    print(new_text)
                    return new_text
                else:
                    error = await response.text()
                    print(f"Gemini API Error: {response.status} - {error}")
                    return text
    except Exception as e:
        print(f"Gemini Exception: {e}")
        return text

async def generate_gm_response(history: list, premise: str, party_comp: dict) -> str:
    """Uses Gemini to generate the Game Master's response based on the chat history."""
    if not GEMINI_API_KEY:
        return "The GM is silent. (No Gemini API Key found)"

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={GEMINI_API_KEY}"
    headers = {"Content-Type": "application/json"}
    
    party_str = ", ".join([f"The {p['character'].gender} {p['character'].class_name}" for p in party_comp.values()])
    
    system_prompt = (
        "You are the Game Master for a dramatic and engaging Dungeons & Dragons adventure.\n"
        f"Initial Premise: {premise}\n"
        f"Party Composition: {party_str}\n\n"
        "Your role:\n"
        "- Narrate the environment, NPC dialogue, and the results of player actions.\n"
        "- Progress the story based on the latest player discussions.\n"
        "- End your narration with a hook or a question about what the players do next.\n"
        "- Keep the storytelling narration SHORT and PUNCHY (maximum 3-5 short paragraphs).\n"
        "- DO NOT add audio tags (like [laughing]) as you are just the narrator.\n"
        "- If the chat history shows that a player rolled a d20 for an action, take the roll result into account as per D&D rules (e.g., a natural 20 is a critical success, a 1 is a critical miss) and explicitly announce the roll outcome in your storytelling.\n"
        "- Occasionally have an aside where you break character and provide your own brief commentary on how the adventure/characters are doing. Put this at the very end of your response.\n"
        "- If the players' actions become increasingly questionable or chaotic, let your out-of-character frustration grow.\n"
        "- Remember this is a roleplaying game among friends: you are permitted to swear and curse all you want in your frustration or commentary."
    )
    
    # Format the history into text for the prompt
    history_text = "\n".join(history[-20:]) # Keep last 20 messages
    prompt_text = f"Here is the recent history of the adventure:\n{history_text}\n\nGame Master, what happens next?"

    data = {
        "system_instruction": {
            "parts": [{"text": system_prompt}]
        },
        "contents": [
            {"parts": [{"text": prompt_text}]}
        ],
        "generationConfig": {
            "temperature": 0.7
        }
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data, headers=headers) as response:
                if response.status == 200:
                    result = await response.json()
                    new_text = result["candidates"][0]["content"]["parts"][0]["text"].strip()
                    return new_text
                else:
                    return f"GM API Error: {response.status}"
    except Exception as e:
        return f"GM Exception: {e}"

async def generate_scene_image(prompt: str, party_comp: dict) -> str:
    """Uses Google's Imagen API to generate a scene image."""
    if not GEMINI_API_KEY:
        return None

    url = f"https://generativelanguage.googleapis.com/v1beta/models/imagen-4.0-generate-001:predict?key={GEMINI_API_KEY}"
    headers = {"Content-Type": "application/json"}
    
    party_str = ", ".join([f"a {p['character'].gender} {p['character'].class_name}" for p in party_comp.values()])
    
    # Truncate prompt if too long to avoid token limits
    safe_prompt = prompt[:1000]
    full_prompt = (f"A cute Maplestory chibi style illustration of a fantasy Dungeons and Dragons scene. "
                   f"The scene features ONLY the following heroes: {party_str}, "
                   f"along with any enemies or NPCs mentioned. "
                   f"The characters should be drawn as adorable chibis in the Maplestory art style. "
                   f"Scene description: {safe_prompt}")
    
    data = {
        "instances": [{"prompt": full_prompt}],
        "parameters": {"sampleCount": 1}
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data, headers=headers) as response:
                if response.status == 200:
                    result = await response.json()
                    b64_img = result["predictions"][0]["bytesBase64Encoded"]
                    img_data = base64.b64decode(b64_img)
                    filename = "scene.png"
                    with open(filename, "wb") as f:
                        f.write(img_data)
                    return filename
                else:
                    print(f"Imagen API Error: {response.status}")
                    return None
    except Exception as e:
        print(f"Imagen Exception: {e}")
        return None

async def generate_tts(text: str, voice_id: str) -> str:
    """Generates TTS audio using ElevenLabs API and returns the filename."""
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "Accept": "audio/mpeg",
        "Content-Type": "application/json",
        "xi-api-key": ELEVENLABS_API_KEY
    }
    data = {
        "text": text,
        "model_id": "eleven_v3", # Uses ElevenLabs v3 for advanced audio tag processing
        "voice_settings": {
            "stability": 0.5,
            "similarity_boost": 0.75
        }
    }
    
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=data, headers=headers) as response:
            if response.status == 200:
                audio_data = await response.read()
                filename = f"output_{uuid.uuid4().hex}.mp3"
                with open(filename, "wb") as f:
                    f.write(audio_data)
                return filename
            else:
                error_msg = await response.text()
                print(f"ElevenLabs API Error: {response.status} {error_msg}")
                return None

@bot.event
async def on_ready():
    global audio_lock
    if audio_lock is None:
        audio_lock = asyncio.Lock()
    print(f'Bot is ready. Logged in as {bot.user}')

@bot.command(name='join', help='Joins your voice channel')
async def join(ctx):
    if ctx.author.voice is None:
        await ctx.send("You need to be in a voice channel first!")
        return
    
    voice_channel = ctx.author.voice.channel
    if ctx.voice_client is None:
        await voice_channel.connect()
        await ctx.send(f"Joined {voice_channel.name}")
    else:
        await ctx.voice_client.move_to(voice_channel)

@bot.command(name='leave', help='Leaves the voice channel')
async def leave(ctx):
    if ctx.voice_client:
        await ctx.voice_client.disconnect()
        await ctx.send("Left the voice channel.")
    else:
        await ctx.send("I'm not in a voice channel.")

@bot.command(name='dnd', help='Starts a DnD session. Usage: !dnd <premise>')
async def dnd(ctx, *, premise: str = "A mysterious adventure awaits."):
    global dnd_channel_id, dnd_message_id, players, adventure_premise, chat_history
    dnd_channel_id = ctx.channel.id
    players = {}
    adventure_premise = premise
    chat_history = []
    
    msg = await ctx.send(
        f"**Welcome to DnD!**\n"
        f"**Premise:** {premise}\n\n"
        "React with your class to join (one player per class):\n"
        "🪕 Bard\n"
        "🧙 Mage\n"
        "🪓 Barbarian\n"
        "🏹 Ranger\n"
        "🗡️ Rogue\n"
        "🔮 Warlock\n"
        "🛡️ Paladin\n"
        "🐻 Druid\n"
        "✨ Cleric\n"
        "⚔️ Fighter\n\n"
        "Once everyone has joined, anyone can type `!start` to begin the adventure!"
    )
    
    for emoji in CLASS_VOICES.keys():
        await msg.add_reaction(emoji)
        
    dnd_message_id = msg.id

@bot.event
async def on_raw_reaction_add(payload):
    global players
    if payload.message_id != dnd_message_id:
        return
    if payload.user_id == bot.user.id:
        return
        
    emoji = str(payload.emoji)
    if emoji not in CLASS_VOICES:
        return
        
    class_name, voice_id = CLASS_VOICES[emoji]
    
    channel = bot.get_channel(payload.channel_id)
    guild = bot.get_guild(payload.guild_id)
    user = guild.get_member(payload.user_id) if guild else bot.get_user(payload.user_id)
    
    if not user or not channel:
        return

    # Check if user already joined
    if payload.user_id in players:
        await channel.send(f"{user.mention}, you have already joined as a {players[payload.user_id]['class']}!")
        return
        
    # Check if class is taken
    for p in players.values():
        if p['class'] == class_name:
            await channel.send(f"Sorry {user.mention}, the {class_name} class is already taken!")
            return
            
    players[payload.user_id] = {
        'class': class_name,
        'voice_id': voice_id,
        'name': user.name,
        'character': CLASS_MAP[class_name](user.name)
    }
    
    await channel.send(f"{user.mention} has joined as the **{class_name.capitalize()}**!", embed=players[payload.user_id]['character'].get_embed())

@bot.command(name='start', help='Starts the adventure after players have joined.')
async def start(ctx):
    if ctx.channel.id != dnd_channel_id:
        return
    if not players:
        await ctx.send("No players have joined yet!")
        return
    await process_gm_action(ctx, is_start=True)

@bot.command(name='gm', help='Ask the GM what happens next.')
async def gm(ctx):
    if ctx.channel.id != dnd_channel_id:
        return
    await process_gm_action(ctx)

async def process_gm_action(ctx, is_start=False):
    global chat_history
    voice_client = ctx.guild.voice_client
    if voice_client is None:
        if ctx.author.voice:
            voice_client = await ctx.author.voice.channel.connect()
        else:
            await ctx.send("You need to be in a voice channel!")
            return

    async with ctx.channel.typing():
        if is_start:
            chat_history.append("The adventure begins.")
        
        # Get GM response
        gm_text = await generate_gm_response(chat_history, adventure_premise, players)
        
        # Log to chat internally
        chat_history.append(f"Game Master: {gm_text}")
        
        # Start generating audio and image concurrently
        audio_task = asyncio.create_task(generate_tts(gm_text, GM_VOICE_ID))
        image_task = asyncio.create_task(generate_scene_image(gm_text, players))
        
        filename, image_filename = await asyncio.gather(audio_task, image_task)
        
    async with audio_lock:
        while voice_client.is_playing():
            await asyncio.sleep(0.5)
            
        if image_filename:
            await ctx.send(file=discord.File(image_filename))

        if filename:
            audio_source = FFmpegPCMAudio(filename)
            voice_client.play(audio_source)
            
            # Wait for the audio to finish playing
            while voice_client.is_playing():
                await asyncio.sleep(0.5)

        # Send text after the TTS plays
        gm_prefix = "**Game Master:** "
        if len(gm_prefix) + len(gm_text) <= 2000:
            await ctx.send(f"{gm_prefix}{gm_text}")
        else:
            chunks = []
            text = gm_text
            limit = 2000 - len(gm_prefix)
            while len(text) > limit:
                split_at = text.rfind(' ', 0, limit)
                if split_at == -1:
                    split_at = limit
                chunks.append(text[:split_at])
                text = text[split_at:].lstrip()
                limit = 2000
            if text:
                chunks.append(text)
                
            for i, chunk in enumerate(chunks):
                if i == 0:
                    await ctx.send(f"{gm_prefix}{chunk}")
                else:
                    await ctx.send(chunk)
                
        if filename:
            try:
                os.remove(filename)
            except Exception:
                pass

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # Always process commands first
    await bot.process_commands(message)

    # Ignore command messages so they aren't spoken
    if message.content.startswith(bot.command_prefix):
        return

    # Handle TTS if in the active DnD channel and the user is a registered player
    if message.channel.id == dnd_channel_id and message.author.id in players:
        if not ELEVENLABS_API_KEY:
            await message.channel.send("Error: `ELEVENLABS_API_KEY` is not set!")
            return

        # Check voice connection
        voice_client = message.guild.voice_client
        if voice_client is None:
            if message.author.voice:
                voice_client = await message.author.voice.channel.connect()
            else:
                await message.channel.send(f"{message.author.mention}, you need to be in a voice channel so I can speak your lines!")
                return
        
        text = message.content

        # Strip any manual (scared) tags since OpenAI is handling this now
        match = re.match(r'^\((.*?)\)\s*(.*)', text, re.IGNORECASE)
        if match:
            text = match.group(2)

        if not text.strip():
            return

        voice_id = players[message.author.id]['voice_id']
        class_id = players[message.author.id]['class']
        class_name = players[message.author.id]['character'].class_name

        if re.search(r'\bi roll\b', text, re.IGNORECASE):
            roll = random.randint(1, 20)
            target = random.randint(5, 18)
            
            if roll == 20:
                outcome = "Nat 20! Critical Success!"
            elif roll == 1:
                outcome = "Critical Miss!"
            elif roll >= target:
                outcome = "Success!"
            else:
                outcome = "Fail!"

            chat_history.append(f"The {class_name} (Rolled a d20: {roll}, Target: {target}, Outcome: {outcome}): {text}")
            await message.channel.send(f"🎲 **The {class_name}** rolled a **{roll}**! (Target: **{target}**) - **{outcome}**")
        else:
            chat_history.append(f"The {class_name}: {text}")

        async with message.channel.typing():
            # 1. Ask Gemini to insert an audio tag if appropriate
            tagged_text = await auto_insert_audio_tags(text, class_id)


            # 2. Send the tagged text to ElevenLabs
            filename = await generate_tts(tagged_text, voice_id)
            
        if not filename:
            await message.channel.send("Failed to generate TTS audio.")
            return

        # Simple Queueing: wait if already playing something
        async with audio_lock:
            while voice_client.is_playing():
                await asyncio.sleep(0.5)

            audio_source = FFmpegPCMAudio(filename)
            voice_client.play(audio_source)
            await message.add_reaction("🔉")
            
            while voice_client.is_playing():
                await asyncio.sleep(0.5)
                
            try:
                os.remove(filename)
            except Exception:
                pass

if __name__ == "__main__":
    if not TOKEN:
        print("Error: DISCORD_TOKEN is missing from .env!")
    else:
        print("Starting bot...")
        bot.run(TOKEN)
