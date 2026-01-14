import discord
import os
import asyncio
import youtube_dl
import random
import sys
from dotenv import load_dotenv
from collections import deque

load_dotenv()

TOKEN = os.getenv('DISCORD_TOKEN')

client = discord.Client(intents=discord.Intents.all())

# queue for each server
q = {}
voice_clients = {}

def get_q(guild_id):
	if guild_id not in q:
		q[guild_id] = deque()
	return q[guild_id]

# from stackoverflow lol
def get_audio_url(url):
    ydl_opts = {
        'format': 'bestaudio/best',
        'quiet': True,
    }
    with youtube_dl.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        return info['formats'][0]['url'], info['title']

async def play_next(guild_id, channel):
    guild_q = get_q(guild_id)
    if len(guild_q) == 0:
        print('queue empty')
        return
    
    s = guild_q.popleft()
    print(f'playing next: {s}')
    
    vc = voice_clients.get(guild_id)
    if vc is None:
        print('no voice client??')
        return
    
    # this is so scuffed but it works
    audio_url, title = get_audio_url(s)
    
    def after_play(error):
        if error:
            print(f'error: {error}')
        asyncio.run_coroutine_threadsafe(play_next(guild_id, channel), client.loop)
    
    vc.play(discord.FFmpegPCMAudio(audio_url), after=after_play)
    await channel.send(f'now playing: **{title}**')

@client.event
async def on_ready():
    print(f'logged in as {client.user}')
    print('bot ready')

@client.event
async def on_message(message):
    if message.author == client.user:
        return
    
    guild_id = message.guild.id
    
    if message.content == '!ping':
        await message.channel.send('pong')
    
    if message.content.startswith('!play'):
        url = message.content[6:].strip()
        print(f'play command: {url}')
        
        if not url:
            await message.channel.send('give me a url dummy')
            return
        
        if message.author.voice is None:
            await message.channel.send('ur not in a voice channel lol')
            return
        
        channel = message.author.voice.channel
        
        # connect if not already
        if guild_id not in voice_clients or not voice_clients[guild_id].is_connected():
            vc = await channel.connect()
            voice_clients[guild_id] = vc
        
        guild_q = get_q(guild_id)
        guild_q.append(url)
        print(f'added to queue, queue size: {len(guild_q)}')
        
        vc = voice_clients[guild_id]
        if not vc.is_playing():
            await play_next(guild_id, message.channel)
        else:
            await message.channel.send(f'added to queue! position: {len(guild_q)}')
    
    if message.content == '!queue':
        guild_q = get_q(guild_id)
        if len(guild_q) == 0:
            await message.channel.send('queue is empty')
        else:
            # TODO: show song titles not urls, fix this later
            msg = 'queue:\n'
            for i, item in enumerate(guild_q):
                msg += f'{i+1}. {item}\n'
            await message.channel.send(msg)

client.run(TOKEN)
