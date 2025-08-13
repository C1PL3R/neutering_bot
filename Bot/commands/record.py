from aiogram import Router, F
from aiogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.filters import Command, StateFilter
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from datetime import datetime, date, time
from calendar import monthcalendar

from database.database import DatabaseManager
from commands.effects import get_random_success_effect, get_random_fail_effect


class CreateRecordStates(StatesGroup):
    """Клас для станів FSM для створення запису."""
    procedure_selection = State()
    year_selection = State()
    month_selection = State()
    day_selection = State()
    hour_selection = State()
    payment_selection = State()
    waiting_for_record_data_confirmation = State()


class RecordCommand:
    def __init__(self):
        """
        Ініціалізація бота:
        - Реєструємо маршрутизатор (Router)
        - Підключаємо базу даних
        - Реєструємо всі хендлери повідомлень і callback'ів для процесу створення запису
        """
        self.router_record = Router()

        self.db = DatabaseManager()

        self.router_record.message.register(self.record_handler, Command("record"))

        self.router_record.callback_query.register(self.procedure_selection_query, F.data.startswith("procedure:"), StateFilter(CreateRecordStates.procedure_selection))
        self.router_record.callback_query.register(self.year_selection_query, F.data.startswith("year:"), StateFilter(CreateRecordStates.year_selection))
        self.router_record.callback_query.register(self.month_selection_query, F.data.startswith("month:"), StateFilter(CreateRecordStates.month_selection))
        self.router_record.callback_query.register(self.day_selection_query, F.data.startswith("day:"), StateFilter(CreateRecordStates.day_selection))
        self.router_record.callback_query.register(self.hour_selection_query, F.data.startswith("hour:"), StateFilter(CreateRecordStates.hour_selection))
        self.router_record.callback_query.register(self.payment_selection_query, F.data.startswith("payment:"), StateFilter(CreateRecordStates.payment_selection))

        self.router_record.callback_query.register(self.back_to_procedure_selection_query, F.data == "back_to_procedure_selection", StateFilter(CreateRecordStates.procedure_selection, CreateRecordStates.year_selection))
        self.router_record.callback_query.register(self.back_to_year_selection_query, F.data == "back_to_year_selection", StateFilter(CreateRecordStates.year_selection, CreateRecordStates.month_selection))
        self.router_record.callback_query.register(self.back_to_month_selection_query, F.data == "back_to_month_selection", StateFilter(CreateRecordStates.month_selection, CreateRecordStates.day_selection))
        self.router_record.callback_query.register(self.back_to_day_selection_query, F.data == "back_to_day_selection", StateFilter(CreateRecordStates.day_selection, CreateRecordStates.hour_selection))
        self.router_record.callback_query.register(self.back_to_hour_selection_query, F.data.startswith("back_to_hour_selection"), StateFilter(CreateRecordStates.hour_selection, CreateRecordStates.payment_selection))
        self.router_record.callback_query.register(self.back_to_payment_selection_query, F.data == "back_to_payment_selection", StateFilter(CreateRecordStates.payment_selection, CreateRecordStates.hour_selection))


        self.router_record.callback_query.register(self.yes_query, F.data == "yes", StateFilter(CreateRecordStates.waiting_for_record_data_confirmation))
        self.router_record.callback_query.register(self.no_query, F.data == "no", StateFilter(CreateRecordStates.waiting_for_record_data_confirmation))

        self.router_record.callback_query.register(self.day_off_query, F.data == "day_off_query", StateFilter(CreateRecordStates.day_selection))
        self.router_record.callback_query.register(self.empty_btn_query, F.data == "empty_btn_query", StateFilter(CreateRecordStates.day_selection))
        self.router_record.callback_query.register(self.unavailable_day_query, F.data == "unavailable_day", StateFilter(CreateRecordStates.day_selection))


        self.MONTHS = {
            "1": ["Січень", "❄️ Січень ❄️"], 
            "2": ["Лютий", "❄️ Лютий ❄️"],
            "3": ["Березень", "🌺 Березень 🌺"],
            "4": ["Квітень", "🌺 Квітень 🌺"],
            "5": ["Травень", "🌺 Травень 🌺"],
            "6": ["Червень", "🔆 Червень 🔆"],
            "7": ["Липень", "🔆 Липень 🔆"], 
            "8": ["Серпень", "🔆 Серпень 🔆"], 
            "9": ["Вересень", "🍂 Вересень 🍂"],
            "10": ["Жовтень", "🍂 Жовтень 🍂"],
            "11": ["Листопад", "🍂 Листопад 🍂"],
            "12": ["Грудень", "❄️ Грудень ❄️"]
        }

        self.procedure_dict = {
            "neuter_surgical": "Хірургічна кастрація",
            "neuter_chemical": "Хімічна кастрація",
            "neuter_immuno": "Імунна кастрація",
            "neuter_radiation": "Радіологічна кастрація"
        }


    async def record_handler(self, message: Message, state: FSMContext):
        """
        Обробляє команду /record та переводить FSM у стан вибору процедури

        Args:
            message (Message): Об'єкт повідомлення
            state (FSMContext): Об'єкт стану

        Returns:
            None
        """
        neuter_surgical = InlineKeyboardButton(text="Хірургічна", callback_data="procedure:neuter_surgical")
        neuter_chemical =InlineKeyboardButton(text="Хімічна", callback_data="procedure:neuter_chemical")
        neuter_immuno = InlineKeyboardButton(text="Імунна", callback_data="procedure:neuter_immuno")
        neuter_radiation = InlineKeyboardButton(text="Радіологічна", callback_data="procedure:neuter_radiation")
        
        type_of_neutering_btn = InlineKeyboardMarkup(inline_keyboard=[
            [neuter_surgical],
            [neuter_chemical],
            [neuter_immuno],
            [neuter_radiation]
        ])

        await message.answer("Давайте почнемо запис на процедуру! Виберіть тип кастрації", 
            message_effect_id=get_random_success_effect(), 
            reply_markup=type_of_neutering_btn)
        
        await state.set_state(CreateRecordStates.procedure_selection)


    async def procedure_selection_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє вибір процедури та переводить FSM у стан вибору року

        Args:
            callback (CallbackQuery): Об'єкт повідомлення
            state (FSMContext): Об'єкт стану

        Returns:
            None
        """
        procedure = callback.data.split(":")[1]

        await state.update_data(procedure=procedure)

        current_year = datetime.now().year

        keyboard = self.create_year_keyboard(current_year, end_year=current_year + 3)

        markup = InlineKeyboardMarkup(inline_keyboard=keyboard)

        await callback.message.edit_text(
            text=f"Ви обрали процедуру: <b>{self.procedure_dict[procedure]}</b>. А тепер виберіть рік!", 
            parse_mode="HTML",
            reply_markup=markup)  

        await state.set_state(CreateRecordStates.year_selection)
        

    async def year_selection_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє вибір року та переводить FSM у стан вибору місяця

        Args:
            callback (CallbackQuery): Об'єкт повідомлення
            state (FSMContext): Об'єкт стану

        Returns:
            None
        """
        
        data = await state.get_data()
        procedure = data["procedure"]

        year = int(callback.data.split(":")[1])

        await state.update_data(year=year)

        keyboard = self.create_month_keyboard(year)

        markup = InlineKeyboardMarkup(inline_keyboard=keyboard)
        
        await callback.message.edit_text(
            text=f"Ви обрали процедуру: <b>{self.procedure_dict[procedure]}</b> та дату: <b>{year}</b>. А тепер виберіть місяць!", 
            parse_mode="HTML",
            reply_markup=markup)
        
        await state.set_state(CreateRecordStates.month_selection)
        
    
    async def month_selection_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє вибір місяця та переводить FSM у стан вибору дня

        Args:
            callback (CallbackQuery): Об'єкт повідомлення
            state (FSMContext): Об'єкт стану
            
        Returns:
            None
        """

        data = await state.get_data()
        procedure = data["procedure"]
        year = data["year"]

        month = int(callback.data.split(':')[1])

        await state.update_data(month=month)

        keyboard = await self.create_days_keyboard(year, month)

        markup = InlineKeyboardMarkup(inline_keyboard=keyboard)
        await callback.message.edit_text(
            text=f"Ви обрали процедуру: <b>{self.procedure_dict[procedure]}</b> та дату: <b>{month:02}.{year}</b>. А тепер виберіть день!\n\n"
            "Примітка:\n"
            "❌ - вихідний день;\n"
            "⛔ - Недоступні дні",
            parse_mode="HTML",
            reply_markup=markup)
        
        await state.set_state(CreateRecordStates.day_selection)
        
    
    async def day_selection_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє вибір дня та переводить FSM у стан вибору часу

        Args:
            callback (CallbackQuery): Об'єкт повідомлення
            state (FSMContext): Об'єкт стану

        Returns:
            None
        """

        data = await state.get_data()
        procedure = data["procedure"]
        year = data["year"]
        month = data["month"]

        day = int(callback.data.split(":")[1])
        
        await state.update_data(day=day)

        keyboard = self.create_hour_keyboard(year, month, day)

        markup = InlineKeyboardMarkup(inline_keyboard=keyboard)

        await callback.message.edit_text(
            text=f"Ви обрали процедуру: <b>{self.procedure_dict[procedure]}</b> та дату: <b>{day}.{month:02}.{year}</b>. А тепер виберіть час!", 
            parse_mode="HTML",
            reply_markup=markup)
        
        await state.set_state(CreateRecordStates.hour_selection)
                

    async def hour_selection_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє вибір часу та переводить FSM у стан вибору способу оплати

        Args:    
            callback (CallbackQuery): Об'єкт повідомлення
            state (FSMContext): Об'єкт стану

        Returns:
            None
        """

        data = await state.get_data()
        procedure = data["procedure"]
        year = data["year"]
        month = data["month"]
        day = data["day"]

        hour = int(callback.data.split(":")[1])

        await state.update_data(hour=hour)

        keyboard = self.create_payment_keyboard()

        markup = InlineKeyboardMarkup(inline_keyboard=keyboard)
        

        await callback.message.edit_text(
            text=f"Ви обрали процедуру: <b>{self.procedure_dict[procedure]}</b> та дату: <b>{day}.{month:02}.{year}</b> та час: <b>{hour}:00</b>. А тепер виберіть спосіб оплати!", 
            parse_mode="HTML",
            reply_markup=markup)
        
        await state.set_state(CreateRecordStates.payment_selection)
        

    async def payment_selection_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє вибір способу оплати та переводить FSM у стан очікування остаточного підтвердження всіх даних для створення запису

        Args:
            callback (CallbackQuery): Об'єкт повідомлення
            state (FSMContext): Об'єкт стану

        Returns:
            None
        """

        data = await state.get_data()
        procedure = data["procedure"]
        year = data["year"]
        month = data["month"]
        day = data["day"]
        hour = data["hour"]

        payment = callback.data.split(":")[1]

        await state.update_data(payment=payment)

        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="✅ Так ✅",
                        callback_data=f"yes"
                    ),
                    InlineKeyboardButton(
                        text="❌ Ні ❌",
                        callback_data=f"no"
                    )
                ]
            ] + [
                [InlineKeyboardButton(text="🔙 Назад 🔙", callback_data=f"back_to_payment_selection")]
            ]
        )

        payment_dict = {
            'cash': 'Готівка',
            'card': 'Картка'
        }

        await callback.message.edit_text(
            text=f"Ви обрали процедуру: <b>{self.procedure_dict[procedure]}</b> та дату: <b>{day}.{month:02}.{year}</b> та час: <b>{hour}:00</b> та спосіб оплати: <b>{payment_dict[payment]}</b>.\n\nВи підтверджуєте свій запис?\nЯкщо ТАК, то запис на процедуру буде успішно записано, якщо НІ, то запис буде відмінениий.", 
            parse_mode="HTML", 
            reply_markup=keyboard)
        
        await state.set_state(CreateRecordStates.waiting_for_record_data_confirmation)
        
    
    async def back_to_procedure_selection_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє натискання кнопки "Назад" і повертає користувача
        на етап вибору процедури в процесі створення запису.

        1. Генерує клавіатуру з доступними процедурами.
        2. Оновлює текст повідомлення з новою клавіатурою.
        3. Переводить FSM у стан `procedure_selection`.

        Args:
            callback (CallbackQuery): Callback-запит від Telegram.
            state (FSMContext): Контекст стану FSM.

        Returns:
            None
        """

        neuter_surgical = InlineKeyboardButton(text="Хірургічна", callback_data="procedure:neuter_surgical")
        neuter_chemical =InlineKeyboardButton(text="Хімічна", callback_data="procedure:neuter_chemical")
        neuter_immuno = InlineKeyboardButton(text="Імунна", callback_data="procedure:neuter_immuno")
        neuter_radiation = InlineKeyboardButton(text="Радіологічна", callback_data="procedure:neuter_radiation")
        
        type_of_neutering_btn = InlineKeyboardMarkup(inline_keyboard=[
            [neuter_surgical],
            [neuter_chemical],
            [neuter_immuno],
            [neuter_radiation]
        ])

        await callback.message.edit_text(
            text="Давайте почнемо запис на процедуру! Виберіть тип кастрації", 
            reply_markup=type_of_neutering_btn)
        
        await state.set_state(CreateRecordStates.procedure_selection)
        

    async def back_to_year_selection_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє натискання кнопки "Назад" і повертає користувача
        на етап вибору року в процесі створення запису.

        1. Отримує збережені у FSM дані про процедуру.
        2. Генерує клавіатуру з трьома наступними роками від поточного.
        3. Оновлює текст повідомлення з новою клавіатурою.
        4. Переводить FSM у стан `year_selection`.

        Args:
            callback (CallbackQuery): Callback-запит від Telegram.
            state (FSMContext): Контекст стану FSM.

        Returns:
            None
        """

        data = await state.get_data()
        procedure = data["procedure"]

        current_year = datetime.now().year
        keyboard = self.create_year_keyboard(current_year, end_year=current_year + 3)
        markup = InlineKeyboardMarkup(inline_keyboard=keyboard)

        await callback.message.edit_text(
            text=f"Ви обрали процедуру: <b>{self.procedure_dict[procedure]}</b>. А тепер виберіть рік!",
            parse_mode="HTML",
            reply_markup=markup
        )
        await state.set_state(CreateRecordStates.year_selection)


    async def back_to_month_selection_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє натискання кнопки "Назад" і повертає користувача
        на етап вибору місяця в процесі створення запису.

        1. Отримує збережені у FSM дані про процедуру та рік.
        2. Генерує клавіатуру з доступними місяцями.
        3. Оновлює текст повідомлення з новою клавіатурою.
        4. Переводить FSM у стан `month_selection`.

        Args:
            callback (CallbackQuery): Callback-запит від Telegram.
            state (FSMContext): Контекст стану FSM.

        Returns:
            None
        """

        data = await state.get_data()
        procedure = data["procedure"]
        year = data["year"]

        keyboard = self.create_month_keyboard(year)
        markup = InlineKeyboardMarkup(inline_keyboard=keyboard)

        await callback.message.edit_text(
            text=f"Ви обрали процедуру: <b>{self.procedure_dict[procedure]}</b> та дату: <b>{year}</b>. А тепер виберіть місяць!",
            parse_mode="HTML",
            reply_markup=markup
        )
        await state.set_state(CreateRecordStates.month_selection)


    async def back_to_day_selection_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє натискання кнопки "Назад" і повертає користувача
        на етап вибору дня в процесі створення запису.

        1. Отримує збережені у FSM дані про процедуру, рік та місяць.
        2. Генерує клавіатуру з доступними днями.
        3. Оновлює текст повідомлення з новою клавіатурою.
        4. Переводить FSM у стан `day_selection`.

        Args:
            callback (CallbackQuery): Callback-запит від Telegram.
            state (FSMContext): Контекст стану FSM.

        Returns:
            None
        """

        data = await state.get_data()
        procedure = data["procedure"]
        year = data["year"]
        month = data["month"]

        keyboard = await self.create_days_keyboard(year=year, month=month)
        markup = InlineKeyboardMarkup(inline_keyboard=keyboard)

        await callback.message.edit_text(
            text=f"Ви обрали процедуру: <b>{self.procedure_dict[procedure]}</b> та дату: <b>{month:02}.{year}</b>. А тепер виберіть день!\n\n"
                 "Примітка:\n"
                 "❌ - вихідний день;\n"
                 "⛔ - Недоступні дні",
            parse_mode="HTML",
            reply_markup=markup
        )
        await state.set_state(CreateRecordStates.day_selection)


    async def back_to_hour_selection_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє натискання кнопки "Назад" і повертає користувача
        на етап вибору години в процесі створення запису.

        1. Отримує збережені у FSM дані про процедуру, рік, місяць та день.
        2. Генерує клавіатуру з доступними годинами.
        3. Оновлює текст повідомлення з новою клавіатурою.
        4. Переводить FSM у стан `hour_selection`.

        Args:
            callback (CallbackQuery): Callback-запит від Telegram.
            state (FSMContext): Контекст стану FSM.

        Returns:
            None
        """
        data = await state.get_data()
        procedure = data["procedure"]
        year = data["year"]
        month = data["month"]
        day = data["day"]

        keyboard = self.create_hour_keyboard(year, month, day)
        markup = InlineKeyboardMarkup(inline_keyboard=keyboard)

        await callback.message.edit_text(
            text=f"Ви обрали процедуру: <b>{self.procedure_dict[procedure]}</b> та дату: <b>{day}.{month:02}.{year}</b>. А тепер виберіть час!",
            parse_mode="HTML",
            reply_markup=markup
        )
        await state.set_state(CreateRecordStates.hour_selection)


    async def back_to_payment_selection_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє натискання кнопки "Назад" і повертає користувача
        на етап вибору способу оплати в процесі створення запису.

        1. Отримує збережені у FSM дані про процедуру, рік, місяць, день та годину.
        2. Генерує клавіатуру з доступними способами оплати.
        3. Оновлює текст повідомлення з новою клавіатурою.
        4. Переводить FSM у стан `payment_selection`.

        Args:
            callback (CallbackQuery): Callback-запит від Telegram.
            state (FSMContext): Контекст стану FSM.

        Returns:
            None
        """
        data = await state.get_data()
        procedure = data["procedure"]
        year = data["year"]
        month = data["month"]
        day = data["day"]
        hour = data["hour"]
        

        keyboard = self.create_payment_keyboard()
        markup = InlineKeyboardMarkup(inline_keyboard=keyboard)

        await callback.message.edit_text(
            text=f"Ви обрали процедуру: <b>{self.procedure_dict[procedure]}</b> та дату: <b>{day}.{month:02}.{year}</b> та час: <b>{hour}:00</b>. А тепер виберіть спосіб оплати!", 
            parse_mode="HTML",
            reply_markup=markup)

    
    async def yes_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє підтвердження запису та очищає FSM.

        Args:
            callback (CallbackQuery): Callback від користувача.
            state (FSMContext): Об'єкт стану.

        Returns:
            None
        """

        data = await state.get_data()
        procedure = data["procedure"]
        year = data["year"]
        month = data["month"]
        day = data["day"]
        hour = data["hour"]
        payment = data["payment"]

        query = "SELECT 1 FROM records WHERE date = :date AND time = :time"
        values = {"date": date(year=year, month=month, day=day), "time": time(hour, 0, 0)}

        records = await self.db.fetch_one_query(query=query, values=values)

        if records:
            await callback.answer("Запис вже існує на цей час!", show_alert=True)
            return
        
        
        await self.add_record(user_id=callback.from_user.id, 
                              date=date(year=year, month=month, day=day), 
                              procedure=procedure, hour=time(hour, 0, 0),
                              payment=payment)
        
        payment_dict = {
            'cash': 'Готівка',
            'card': 'Картка'
        }
        
        await callback.message.edit_text(
            text=f"Ви успішно записані на процедуру: <b>{self.procedure_dict[procedure]}</b> на <b>{hour}:00 {day}.{month:02}.{year}</b> спосіб оплати: <b>{payment_dict[payment]}</b>",
            parse_mode="HTML")
        
        await state.clear()

    
    async def no_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє відмову від запису та очищає FSM.

        Args:
            callback (CallbackQuery): Callback від користувача.
            state (FSMContext): Об'єкт стану.

        Returns:
            None
        """
        await callback.message.edit_text("Ваш запис відмінений!")

        await state.clear()


    async def day_off_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє натискання на вихідний день і відображає повідомлення.

        Args:
            callback (CallbackQuery): Callback від користувача.
            state (FSMContext): Об'єкт стану.

        Returns:
            None
        """

        await callback.answer("Це вихідний день. Виберіть інший день.", show_alert=True)


    async def empty_btn_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє натискання на пусту кнопку і відображає повідомлення.

        Args:
            callback (CallbackQuery): Callback від користувача.
            state (FSMContext): Об'єкт стану.

        Returns:
            None
        """
        await callback.answer("Це пуста кнопка :]", show_alert=True)


    async def unavailable_day_query(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє натискання на недоступний день та повідомляє користувача.

        Args:
            callback (CallbackQuery): Callback від користувача.
            state (FSMContext): Контекст FSM для поточного стану.

        Returns:
            None
        """
        await callback.answer("Цей день недоступний, виберіть інший день!", show_alert=True)


    async def add_record(self, user_id: int, hour, date, procedure: str, payment: str):
        """
        Додає запис до бази даних.

        Args:
            user_id (int): ID користувача.
            hour (time): Час запису.
            date (date): Дата запису.
            procedure (str): Назва процедури.
            payment (str): Спосіб оплати.

        Returns:
            None
        """

        query = "INSERT INTO records (user_id, date, time, procedure, payment_method) VALUES (:user_id, :date, :time, :procedure, :payment)"
        values = [
            {
                "user_id": user_id, 
                "date": date,
                "time": hour, 
                "procedure": procedure,
                "payment": payment
            }
        ]
        await self.db.execute_many_query(query, values)


    def create_year_keyboard(self, start_year: int, end_year: int):
        """
        Створює розмітку кнопок для вибору року.

        Args:
            start_year (int): Початковий рік.
            end_year (int): Кінцевий рік.

        Returns:
            InlineKeyboardMarkup: Об'єкт клавіатури.
        """
        builder = InlineKeyboardBuilder()

        for year in range(start_year, end_year + 1):
            builder.add(InlineKeyboardButton(text=str(year), callback_data=f"year:{year}"))
        
        builder.adjust(4)

        builder.row(InlineKeyboardButton(text="🔙 Назад 🔙", callback_data=f"back_to_procedure_selection"))

        return builder.export()


    def create_month_keyboard(self, year: int):
        """
        Створює розмітку кнопок для вибору місяця.

        Args:
            year (int): Рік.

        Returns:
            InlineKeyboardMarkup: Об'єкт клавіатури.
        """

        builder = InlineKeyboardBuilder()
        
        if year == datetime.now().year:
            current_month = datetime.now().month
        else:
            current_month = 1

        for i in range(current_month, 13):
            builder.add(InlineKeyboardButton(text=self.MONTHS[str(i)][1], callback_data=f"month:{i}"))
        
        builder.adjust(3)

        builder.row(InlineKeyboardButton(text="🔙 Назад 🔙", callback_data=f"back_to_year_selection"))

        return builder.export() 
    

    async def create_days_keyboard(self, year: int, month: int):
        """
        Створює розмітку кнопок для вибору дня.

        Args:
            year (int): Рік.
            month (int): Місяць.

        Returns:
            InlineKeyboardMarkup: Об'єкт клавіатури.
        """

        builder = InlineKeyboardBuilder()

        unavailable_days = []

        days_in_month = monthcalendar(year, month)

        if year == datetime.now().year and month == datetime.now().month:
            current_day = datetime.now().day
            unavailable_days = range(1, current_day + 1)


        for week in days_in_month:
            for index, day in enumerate(week):
                if day == 0:
                    builder.add(InlineKeyboardButton(text=" ", callback_data=f"empty_btn_query"))
                else:
                    if index in (5,6):
                        builder.add(InlineKeyboardButton(text=f"❌{day}", callback_data="day_off_query"))
                    elif day in unavailable_days:
                        builder.add(InlineKeyboardButton(text=f"⛔{day}", callback_data="unavailable_day"))
                    else:
                        builder.add(InlineKeyboardButton(text=str(day), callback_data=f"day:{day}"))
        
        builder.adjust(7)
        
        builder.row(InlineKeyboardButton(text="🔙 Назад 🔙", callback_data=f"back_to_month_selection"))
        
        return builder.export()


    def create_hour_keyboard(self, year: int, month: int, day: int):
        """
        Створює розмітку кнопок для вибору часу.

        Args:
            year (int): Рік.
            month (int): Місяць.
            day (int): День.

        Returns:
            InlineKeyboardMarkup: Об'єкт клавіатури.
        """

        builder = InlineKeyboardBuilder()

        for hour in range(9, 21):
            builder.add(InlineKeyboardButton(text=str(hour)+":00", callback_data=f"hour:{hour}"))
        
        builder.adjust(6)

        builder.row(InlineKeyboardButton(text="🔙 Назад 🔙", callback_data=f"back_to_day_selection"))

        return builder.export()


    def create_payment_keyboard(self):
        """
        Створює розмітку кнопок для вибору способу оплати.

        Returns:
            InlineKeyboardMarkup: Об'єкт клавіатури.
        """
        
        builder = InlineKeyboardBuilder()

        builder.add(InlineKeyboardButton(text="💳 Картка 💳", callback_data=f"payment:card"))
        builder.add(InlineKeyboardButton(text="💰 Готівка 💰", callback_data=f"payment:cash"))

        builder.adjust(2)

        builder.row(InlineKeyboardButton(text="🔙 Назад 🔙", callback_data=f"back_to_hour_selection"))

        return builder.export()
    

