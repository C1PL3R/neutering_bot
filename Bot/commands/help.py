from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command

from commands.effects import get_random_success_effect

class HelpCommand:
    def __init__(self):
        self.router_help = Router()

        self.router_help.message.register(self.help_handler, Command("help"))

    async def help_handler(self, message: Message):
        await message.answer("Тут допомога!", message_effect_id=get_random_success_effect())