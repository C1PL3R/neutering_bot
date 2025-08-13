from aiogram import Bot, Dispatcher
from aiogram.types.bot_command import BotCommand

from logging import INFO, basicConfig
from dotenv import load_dotenv

import asyncio
import os

from commands.start import StartCommand
from commands.help import HelpCommand
from commands.record import RecordCommand
from commands.my_records import MyRecordsCommand

load_dotenv()

TOKEN = os.getenv("TOKEN")

class TelegramBot:
    def __init__(self):
        self.bot = Bot(token=TOKEN)
        self.dp = Dispatcher()

        router_start = StartCommand().router_start
        router_help = HelpCommand().router_help
        router_record = RecordCommand().router_record
        router_my_records = MyRecordsCommand().router_my_records

        self.dp.include_routers(router_start, router_help, router_record, router_my_records)

        self.command_list = [
            BotCommand(command="start", description="Запуск бота 🤖"),
            BotCommand(command="help", description="Допомога 🆘"),
            BotCommand(command="record", description="Записатися на процедуру 👨🏻‍⚕️"),
            BotCommand(command="my_records", description="Мої записи 👨🏻‍⚕️")
        ]    
    
    async def run(self):
        await self.bot.set_my_commands(self.command_list)
        await self.dp.start_polling(self.bot)


if __name__ == "__main__":
    basicConfig(level=INFO)
    bot = TelegramBot()
    try:
        asyncio.run(bot.run())
    except KeyboardInterrupt:
        print("Close connection!")