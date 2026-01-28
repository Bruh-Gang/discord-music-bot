import discord
import os
import asyncio
import youtube_dl
import random
import sys
import re
from dotenv import load_dotenv
from collections import deque

load_dotenv()

TOKEN = os.getenv('DISCORD_TOKEN')

client = discord.Client(intents=discord.Intents.all())

# queue for each server
q = {}
voice_clients = {}
is_paused = {}

# idk why this works but dont touch it
intents = discord.Intents.default()
intents.message_content = True

def get_q(guild_id):
	if guild_id not in q:
		q[guild_id] = deque()
	return q[guild_id]

# from stackoverflow lol
def get_audio_url(url):
    ydl_opts = {
        'format': 'bestaudio/best',
        'quiet': True,
        'no_warnings': True,
    }
    with youtube_dl.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        # dont ask
        if 'formats' in info:
            audio_url = info['formats'][0]['url']
        else:
            audio_url = info['url']
        return audio_url, info.get('title', 'unknown')

async def play_next(guild_id, channel):
    guild_q = get_q(guild_id)
    if len(guild_q) == 0:
        print('queue empty')
        await channel.send('queue finished')
        return
    
    s = guild_q.popleft()
    print(f'playing next: {s}')
    
    vc = voice_clients.get(guild_id)
    if vc is None:
        print('no voice client wtf')
        return
    
    try:
        # this is so scuffed but it works
        audio_url, title = get_audio_url(s)
        
        ffmpeg_options = {
            'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
            'options': '-vn',
        }
        
        def after_play(error):
            if error:
                print(f'player error: {error}')
            # idk why this works but dont touch it
            fut = asyncio.run_coroutine_threadsafe(play_next(guild_id, channel), client.loop)
            try:
                fut.result()
            except Exception as e:
                print(f'after_play error: {e}')
        
        vc.play(discord.FFmpegPCMAudio(audio_url, **ffmpeg_options), after=after_play)
        await channel.send(f'now playing: **{title}**')
        print(f'now playing: {title}')
    except Exception as e:
        print(f'error playing song: {e}')
        await channel.send(f'something broke lol: {e}')
        await play_next(guild_id, channel)

@client.event
async def on_ready():
    print(f'logged in as {client.user}')
    print('bot ready, waiting for commands')

@client.event
async def on_message(message):
    if message.author == client.user:
        return
    
    if message.guild is None:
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
        
        if guild_id not in voice_clients or not voice_clients[guild_id].is_connected():
            try:
                vc = await channel.connect()
                voice_clients[guild_id] = vc
                print(f'connected to {channel.name}')
            except Exception as e:
                await message.channel.send(f'cant connect to voice: {e}')
                return
        
        guild_q = get_q(guild_id)
        guild_q.append(url)
        print(f'added to queue, size now: {len(guild_q)}')
        
        vc = voice_clients[guild_id]
        if not vc.is_playing():
            await play_next(guild_id, message.channel)
        else:
            await message.channel.send(f'added to queue! position: {len(guild_q)}')
    
    if message.content == '!skip':
        vc = voice_clients.get(guild_id)
        if vc and vc.is_playing():
            vc.stop()
            # stop triggers after_play which calls play_next, hopefully lol
            await message.channel.send('skipped!')
        else:
            await message.channel.send('nothing playing rn')
    
    if message.content == '!pause':
        vc = voice_clients.get(guild_id)
        if vc is None:
            await message.channel.send('not in a voice channel')
            return
        
        if vc.is_playing():
            vc.pause()
            is_paused[guild_id] = True
            await message.channel.send('paused')
        elif vc.is_paused():
            vc.resume()
            is_paused[guild_id] = False
            await message.channel.send('resumed')
        else:
            await message.channel.send('nothing to pause lol')
    
    # !resume just in case people dont know !pause toggles
    if message.content == '!resume':
        vc = voice_clients.get(guild_id)
        if vc and vc.is_paused():
            vc.resume()
            await message.channel.send('resumed')
        else:
            await message.channel.send('wasnt paused??')
    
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
    
    if message.content == '!leave':
        if guild_id in voice_clients:
            await voice_clients[guild_id].disconnect()
            del voice_clients[guild_id]
            q[guild_id] = deque()
            await message.channel.send('left vc')
    
    # !stop clears queue too
    if message.content == '!stop':
        vc = voice_clients.get(guild_id)
        if vc:
            q[guild_id] = deque()
            vc.stop()
            await message.channel.send('stopped and cleared queue')
        else:
            await message.channel.send('not playing anything')

client.run(TOKEN)
