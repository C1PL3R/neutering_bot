from aiogram import Router, F
from aiogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery
from aiogram.filters import Command

from commands.effects import get_random_success_effect, get_random_fail_effect
from database.database import DatabaseManager


class MyRecordsCommand:
    def __init__(self):
        self.router_my_records = Router()

        self.db = DatabaseManager()

        self.router_my_records.message.register(self.my_records_handler, Command("my_records"))
        self.router_my_records.callback_query.register(self.record_info_query, F.data.startswith("record_info:"))
        self.router_my_records.callback_query.register(self.delete_record_query, F.data.startswith("delete_record:"))
        self.router_my_records.callback_query.register(self.edit_record_query, F.data.startswith("edit_record:"))
        self.router_my_records.callback_query.register(self.back_to_menu_my_records_query, F.data == "back_to_menu_my_records")
        self.router_my_records.callback_query.register(self.confirm_delete_record_query, F.data.startswith("confirm_delete_record:"))

        self.procedure_dict = {
            "neuter_surgical": "Хірургічна кастрація",
            "neuter_chemical": "Хімічна кастрація",
            "neuter_immuno": "Імунна кастрація",
            "neuter_radiation": "Радіологічна кастрація"
        }

    async def my_records_handler(self, message: Message):
        query = "SELECT * FROM records WHERE user_id = :id AND is_cancelled = false"
        values = {"id": message.from_user.id}

        rows = await self.db.fetch_all_query(query=query, values=values)

        if not rows:
            keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text=f"У вас немає записів!", callback_data=f"empty_records")]
            ]
        )
        else:
            keyboard = InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(
                        text=f"Запис на {row['day']}.{row['month']}.{row['year']} {row['hour']}:00",
                        callback_data=f"record_info:{row['id']}:{row['user_id']}:{row['day']}:{row['month']}:{row['year']}:{row['hour']}:{row['procedure']}"
                    )]
                    for row in rows
                ]
            )

        await message.answer(f"Тут ви можете переглянути всі ваші записи!", 
                             message_effect_id=get_random_success_effect(), 
                             reply_markup=keyboard)
        
        
    async def record_info_query(self, callback: CallbackQuery):
        record_id = int(callback.data.split(":")[1])
        user_id = int(callback.data.split(":")[2])
        day = int(callback.data.split(":")[3])
        month = callback.data.split(":")[4]
        year = int(callback.data.split(":")[5])
        hour = callback.data.split(":")[6]
        procedure = callback.data.split(":")[7]

        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(
                    text="✏️ Редагувати запис ✏️",
                    callback_data=f"edit_record:{record_id}:{user_id}:{day}:{month}:{year}:{hour}:{procedure}"
                )],
                
                [InlineKeyboardButton(
                    text="❌ Відмінити запис ❌",
                    callback_data=f"delete_record:{record_id}:{user_id}"
                )],
                [InlineKeyboardButton(
                    text="🔙 Назад 🔙",
                    callback_data=f"back_to_menu_my_records"
                )],
            ]
        )

        await callback.message.edit_text(f"Ваш запис на {day}.{month}.{year} {hour}:00:\n\nПроцедура: <b>{self.procedure_dict[procedure]}</b>", 
                                         parse_mode="HTML",
                                         reply_markup=keyboard)


    async def back_to_menu_my_records_query(self, callback: CallbackQuery):
        query = "SELECT * FROM records WHERE user_id = :id AND is_cancelled = false"
        values = {"id": callback.from_user.id}

        rows = await self.db.fetch_all_query(query=query, values=values)

        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(
                    text=f"Запис на {row['day']}.{row['month']}.{row['year']} {row['hour']}:00",
                    callback_data=f"record_info:{row['id']}:{row['user_id']}:{row['day']}:{row['month']}:{row['year']}:{row['hour']}:{row['procedure']}"
                )]
                for row in rows
            ]
        )

        await callback.message.edit_text(f"Тут ви можете переглянути всі ваші записи!", 
                             reply_markup=keyboard)
        

    async def delete_record_query(self, callback: CallbackQuery):
        record_id = int(callback.data.split(":")[1])
        user_id = int(callback.data.split(":")[2])

        # query = "DELETE FROM records WHERE id = :id AND user_id = :user_id"
        # values = {"id": record_id, "user_id": user_id}

        # await self.db.execute_query(query=query, values=values)


        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(
                    text=f"❗❗Так, видалити запис❗❗",
                    callback_data=f"confirm_delete_record:{record_id}:{user_id}"
                )],
                [InlineKeyboardButton(
                    text="✅✅ Ні, відмінити видалення ✅✅",
                    callback_data=f"back_to_menu_my_records"
                )],
            ]
        )

        await callback.message.edit_text("❗❗Ви підтверджуєте видалення?  <b><u>Запис видаляється назавжди, його відновити не вдасться</u></b>❗❗", reply_markup=keyboard, parse_mode="HTML")


    async def confirm_delete_record_query(self, callback: CallbackQuery):
        record_id = int(callback.data.split(":")[1])
        user_id = int(callback.data.split(":")[2])

        query = "UPDATE records SET is_cancelled = true WHERE id = :id AND user_id = :user_id"
        values = {"id": record_id, "user_id": user_id}

        await self.db.execute_query(query=query, values=values)

        await callback.message.edit_text("Ви видалили запис, його не вдасться відновити!")


    async def edit_record_query(self, callback: CallbackQuery):
        record_id = int(callback.data.split(":")[1])
        user_id = int(callback.data.split(":")[2])
        day = int(callback.data.split(":")[3])
        month = callback.data.split(":")[4]
        year = int(callback.data.split(":")[5])
        hour = callback.data.split(":")[6]
        procedure = callback.data.split(":")[7]

        await callback.message.edit_text(f"Вітаємо у меню редагування запису на\n Процедуру: {procedure}\nДату: {day}.{month:02}.{year}\nЧас: {hour}:00!\n\n❗Увага❗ <u><b>Ви не можете змінити процедуру</b></u>, але <u>ви можете змінити дату та час!</u> Якщо Ви хочете змінити процедуру, то будь ласка ❗ видаліть ❗ цей запис та створіть новий!")

    