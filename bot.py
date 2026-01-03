import discord
import os

client = discord.Client()

@client.event
async def on_ready():
    print('bot is online')

@client.event
async def on_message(message):
    if message.content == '!ping':
        await message.channel.send('pong')

client.run('TOKEN_HERE')
