import os
import azure.cognitiveservices.speech as speechsdk
# import pygame
from pygame import mixer, _sdl2 as devicer
import pyaudio
import wave
from pydub import AudioSegment
import sounddevice as sd
import soundfile as sf
import numpy as np
import time
import asyncio
import discord
from discord import channel
from discord.ext import commands, tasks
from discord import FFmpegPCMAudio
from dotenv import load_dotenv


load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')
GUILD = os.getenv('DISCORD_GUILD')
GPT_API_KEY = os.getenv('DISCORD_GPT_API_KEY')

#initialize bot
bot = commands.Bot(command_prefix='!', case_insensitive=True)
print('Running...')

dir_path = os.path.dirname(os.path.realpath(__file__))



speech_config = speechsdk.SpeechConfig(subscription=os.environ.get('SPEECH_KEY'), region=os.environ.get('SPEECH_REGION'))
# audio_config = speechsdk.audio.AudioOutputConfig(use_default_speaker=True)
audio_config = speechsdk.audio.PullAudioOutputStream()

# Get text from the console and synthesize to the default speaker.
# print("Enter some text that you want to speak >")


voices = ['Davis', 'Tony', 'Jason', 'Guy', 'Jane', 'Nancy', 'Jenny', 'Aria']

# voicechoice = str(input('What voice: '))

player1voice = 'en-US-DavisNeural'
player2voice = 'en-US-NancyNeural'
player3voice = 'en-US-TonyNeural'
player4voice = 'en-US-JennyNeural'
global players
global characters
players = []
characters = []

@bot.event
async def on_ready():
    print('Bot is ready.')
    await bot.change_presence(activity=discord.Game(name='Dungeons and Dragons'))

@bot.command(name = 'start', help = 'Start the game.')
async def start(ctx):
    global players
    global characters
    # players.append(ctx.author.name)
    game_channel = ctx.channel
    if len(players) == 0:
        await ctx.send('There are no players to play the game. Use !dnd first.')
        return
    print('Running dnd')
    listPlayers = ''
    for i, player in enumerate(players):
        listPlayers = listPlayers + player + " (" + characters[i].upper() + ")" + "\n"
        #  + ' (' + characters[i].upper + ')' + '\n'
    game_channel = ctx.channel
    await ctx.send(f'# Welcome to Dungeons and Dragons!\n{listPlayers}')
    # for player in players:
    #     await ctx.send(player)
    # Grab the DnD channel
    # player = int(input('Enter a player: '))


    
    
    # text = "(sad) My garden looked dull"
    while True:
        user_message = await bot.wait_for('message', timeout = 3600.0)
        if user_message.author.bot or user_message.channel != game_channel:
            continue
        text = str(user_message.content)
        if user_message.author.name in players:
            playerNum = players.index(user_message.author.name)
        else:
            continue
        
        if characters[playerNum] == 'barbarian':
            voice_name = player1voice
            devicename = 'CABLE Input (VB-Audio Cable B)'
        elif characters[playerNum] == 'mage':
            voice_name = player2voice
            devicename = 'CABLE-A Input (VB-Audio Cable A)'
        elif characters[playerNum] == 'bard':
            voice_name = player3voice
            devicename = 'CABLE-C Input (VB-Audio Cable C)'
        # elif playerNum == 3:
        #     voice_name = player4voice
        #     devicename = 'CABLE-D Input (VB-Audio Cable D)'

        # The language of the voice that speaks.
        speech_config.speech_synthesis_voice_name=voice_name
        speech_synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=audio_config)

        # Check for emotion
        if text.startswith("(angry)"):
            voice_style = "angry"
            text = text.removeprefix("(angry)")
        elif text.startswith("(cheerful)"):
            voice_style = "cheerful"
            text = text.removeprefix("(cheerful)")
        elif text.startswith("(excited)"):
            voice_style = "excited"
            text = text.removeprefix("(excited)")
        elif text.startswith("(friendly)"):
            voice_style = "friendly"
            text = text.removeprefix("(friendly)")
        elif text.startswith("(hopeful)"):
            voice_style = "hopeful"
            text = text.removeprefix("(hopeful)")
        elif text.startswith("(sad)"):
            voice_style = "sad"
            text = text.removeprefix("(sad)")
        elif text.startswith("(shouting)"):
            voice_style = "shouting"
            text = text.removeprefix("(shouting)")
        elif text.startswith("(terrified)"):
            voice_style = "terrified"
            text = text.removeprefix("(terrified)")
        elif text.startswith("(unfriendly)"):
            voice_style = "unfriendly"
            text = text.removeprefix("(unfriendly)")
        elif text.startswith("(whispering)"):
            voice_style = "whispering"
            text = text.removeprefix("(whispering)")
        else:
            voice_style = "default"
        ssml_text = "<speak version='1.0' xmlns='https://www.w3.org/2001/10/synthesis' xmlns:mstts='https://www.w3.org/2001/mstts' xml:lang='en-US'>" \
            + "<voice name='" + voice_name + "'>" \
            + "<mstts:express-as style='" + voice_style + "'>" \
            + text \
            + "</mstts:express-as>" \
            + "</voice></speak>"
        
        file = characters[playerNum]+'.txt'
        with open(file, 'w') as file:
            # Write text to the file
            try:
                file.write(user_message.author.name.upper() + '\n' + text)
            except UnicodeEncodeError:
                continue
        
        speech_synthesis_result = speech_synthesizer.speak_ssml_async(ssml_text)
        result = speech_synthesis_result.get()
        stream = speechsdk.AudioDataStream(result)
        try:
            # Check if the file exists and delete it if it does
            stream.save_to_wav_file(os.getcwd()+"/output.wav")
        except Exception as e:
            return
        # speech_synthesizer.stop_speaking_async()
        # B - Player 1
        # A - Player 2
        # C - Player 3
        # 'CABLE Input (VB-Audio Cable B)'
        mixer.init(devicename = devicename) # Initialize it with the correct device
        mixer.music.load(os.getcwd()+"/output.wav") # Load the mp3
        mixer.music.play() # Play it
        while mixer.music.get_busy():  # wait for music to finish playing
            await asyncio.sleep(1)
        mixer.quit()
        await user_message.add_reaction("🔉")

@bot.command(name = 'dnd', help = 'Plays DnD and assigns users to players')
async def dnd(ctx):
    global players
    global characters
    global dnd_game_start
    message = await ctx.send('Welcome to DnD!\nIf would like to join as a player, react with the class you would like. Then type start when you are ready."')
    await message.add_reaction('🪓')
    await message.add_reaction('🧙')
    await message.add_reaction('🪕')
    

    message_completed = asyncio.Event()
    
    async def assignClass(character, user):
        if user.name not in players:
            players.append(user.name)
            characters.append(character)
            await ctx.send(f'{user.name} has chosen {character}!')
        else:
            await ctx.send(f'{user.name} has already joined.')

    # guild = await bot.fetch_guild(message.channel.guild.id)
    

    async def wait_for_reaction():
        reaction = None
        # def check(m):
        #     return not m.author.bot
        while not message_completed.is_set():            
            try:
                reaction, user = await bot.wait_for('reaction_add', timeout = 300.0)
                if user == bot.user:
                    continue
                if str(reaction) == '🪓':
                    await assignClass('barbarian', user)
                elif str(reaction) == '🧙':
                    await assignClass('mage', user)
                elif str(reaction) == '🪕':
                    await assignClass('bard', user)
                await message.remove_reaction(reaction, user)
                continue
            except:
                break

    async def wait_for_message():
        while True:
            try:
                user_message = await bot.wait_for('message', timeout = 300.0)
                m = str(user_message.content).lower().replace(" ","")
                if m == '!start':
                    message_completed.set()
                    return
                break
            except:
                break
    results = await asyncio.gather(wait_for_reaction(), wait_for_message())
    await message.clear_reactions()
bot.run(TOKEN)

