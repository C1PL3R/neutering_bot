from aiogram import Router, F
from aiogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery
from aiogram.filters import Command

from commands.effects import get_random_success_effect, get_random_fail_effect
from database.database import DatabaseManager


class AdminPanelCommand:
    def __init__(self):
        self.router_admin_panel = Router()

        self.db = DatabaseManager()

        self.router_admin_panel.message.register(self.admin_panel_handler, Command("admin_panel"))

        self.procedure_dict = {
            "neuter_surgical": "Хірургічна кастрація",
            "neuter_chemical": "Хімічна кастрація",
            "neuter_immuno": "Імунна кастрація",
            "neuter_radiation": "Радіологічна кастрація"
        }

    async def admin_panel_handler(self, message: Message):
        pass