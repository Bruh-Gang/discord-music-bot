import discord
import os
import asyncio
import youtube_dl
import random
import sys
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv('DISCORD_TOKEN')

client = discord.Client(intents=discord.Intents.all())

@client.event
async def on_ready():
    print(f'logged in as {client.user}')
    print('ready')

@client.event
async def on_message(message):
    if message.author == client.user:
        return
    
    if message.content == '!ping':
        await message.channel.send('pong')
    
    if message.content.startswith('!play'):
        url = message.content[6:]
        print(f'trying to play: {url}')
        
        if message.author.voice is None:
            await message.channel.send('ur not in a voice channel lol')
            return
        
        channel = message.author.voice.channel
        
        vc = await channel.connect()
        
        ydl_opts = {
            'format': 'bestaudio/best',
        }
        
        with youtube_dl.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            url2 = info['formats'][0]['url']
            print(url2)
        
        # TODO: fix this later - sometimes it doesnt play
        vc.play(discord.FFmpegPCMAudio(url2))
        await message.channel.send(f'playing {info["title"]}')

client.run(TOKEN)
