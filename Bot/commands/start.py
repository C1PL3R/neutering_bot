from aiogram import Router, F
from aiogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery
from aiogram.filters import Command, StateFilter
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from datetime import datetime
from email_validator import validate_email, EmailNotValidError


from database.database import DatabaseManager
from commands.effects import get_random_success_effect, get_random_fail_effect

import asyncio
import re


class RegistrationStates(StatesGroup):
    """
    Стани реєстрації
    """
    write_real_full_name = State()
    waiting_for_real_full_name_confirmation = State()
    write_phone_number = State()
    waiting_for_phone_number_confirmation = State()
    write_email = State()
    waiting_for_email_confirmation = State()
    write_date_of_birth = State()
    waiting_for_date_of_birth_confirmation = State()
    final_confirmation = State()
    waiting_for_final_confirmation = State()
    

class StartCommand:
    def __init__(self):
        """
        Ініціалізація бота:
        - Реєструємо маршрутизатор (Router)
        - Підключаємо базу даних
        - Реєструємо всі хендлери повідомлень і callback'ів для процесу реєстрації
        """

        self.router_start = Router()

        self.db = DatabaseManager()

        self.router_start.message.register(self.start_handler, Command("start"))
        self.router_start.message.register(self.cancel_handler, Command("cancel"))

        self.router_start.message.register(self.process_real_full_name, RegistrationStates.write_real_full_name)
        self.router_start.callback_query.register(self.confirm_real_full_name, F.data.startswith("confirm_real_full_name:"), StateFilter(RegistrationStates.waiting_for_real_full_name_confirmation))
        self.router_start.callback_query.register(self.reject_real_full_name, F.data == "reject_real_full_name", StateFilter(RegistrationStates.waiting_for_real_full_name_confirmation))

        self.router_start.message.register(self.process_phone_number, RegistrationStates.write_phone_number)
        self.router_start.callback_query.register(self.confirm_phone_number, F.data.startswith("confirm_phone_number:"), StateFilter(RegistrationStates.waiting_for_phone_number_confirmation))
        self.router_start.callback_query.register(self.reject_phone_number, F.data == "reject_phone_number", StateFilter(RegistrationStates.waiting_for_phone_number_confirmation))

        self.router_start.message.register(self.process_email, RegistrationStates.write_email)
        self.router_start.callback_query.register(self.confirm_email, F.data.startswith("confirm_email:"), StateFilter(RegistrationStates.waiting_for_email_confirmation))
        self.router_start.callback_query.register(self.reject_email, F.data == "reject_email", StateFilter(RegistrationStates.waiting_for_email_confirmation))

        self.router_start.message.register(self.process_date_of_birth, RegistrationStates.write_date_of_birth)
        self.router_start.callback_query.register(self.confirm_date_of_birth, F.data.startswith("confirm_date_of_birth:"), StateFilter(RegistrationStates.waiting_for_date_of_birth_confirmation))
        self.router_start.callback_query.register(self.reject_date_of_birth, F.data == "reject_date_of_birth", StateFilter(RegistrationStates.waiting_for_date_of_birth_confirmation))

        self.router_start.callback_query.register(self.confirm_final, F.data == "confirm_final", StateFilter(RegistrationStates.waiting_for_final_confirmation))
        self.router_start.callback_query.register(self.reject_final, F.data == "reject_final", StateFilter(RegistrationStates.waiting_for_final_confirmation))


    async def add_user(self, user_id, tg_name, tg_nickname, real_full_name, phone_number, email, date_of_birth):
        """
        Додавання користувача в базу даних
        Args:
            user_id (int): ID користувача
            tg_name (str): Повне ім'я користувача
            tg_nickname (str): Нікнейм користувача (посилання на профіль у Telegram)
            real_full_name (str): Реальне повне ім'я користувача (використовується для запису на процедури)
            phone_number (str): Номер телефону користувача
            email (str): Електронна адреса користувача
            date_of_birth (str): Дата народження користувача
        Returns:
            Нічого не повертає, просто вихід з функції
        """

        date_obj = datetime.strptime(date_of_birth, '%d.%m.%Y').date()
        query = """
            INSERT INTO users (tg_id, tg_name, tg_nickname, real_full_name, phone_number, email, date_of_birth)
            VALUES (:tg_id, :tg_name, :tg_nickname, :real_full_name, :phone_number, :email, :date_of_birth)
            ON CONFLICT (tg_id) DO UPDATE SET
                tg_name = EXCLUDED.tg_name,
                tg_nickname = EXCLUDED.tg_nickname,
                real_full_name = EXCLUDED.real_full_name,
                phone_number = EXCLUDED.phone_number,
                email = EXCLUDED.email,
                date_of_birth = EXCLUDED.date_of_birth
        """
        values = [{
                "tg_id": user_id,
                "tg_name": tg_name,
                "tg_nickname": tg_nickname,
                "real_full_name": real_full_name,
                "phone_number": phone_number,
                "email": email,
                "date_of_birth": date_obj
            }]
        
        await self.db.execute_many_query(query, values)

        return


    async def check_user(self, user_id):
        """
        Перевірка присутності користувача у БД
        Args:
            user_id (int): ID користувача
        Returns:
            bool: True, якщо користувач знайдений в БД, False, якщо користувач не знайдений
        """
        try:
            query = "SELECT * FROM users WHERE tg_id = :tg_id AND is_banned = false AND is_active = true"
            values = {"tg_id": user_id}

            await self.db.connect_db()

            result = await self.db.database.fetch_one(query=query, values=values)

            await self.db.disconnect_db()

            return int(result["tg_id"]) == int(user_id) if result else False
        except Exception as e:
            print(f"Помилка при перевірці користувача: {e}")
            return False


    async def start_handler(self, message: Message, state: FSMContext):
        """
        Обробка команди /start та перевірка наявності у БД користувача, якщо немає - початкова реєстрація користувача та переводить FSM у стан очікування введення імені та прізвища
        Args:
            message (Message): Повідомлення, що надіслав користувач
            state (FSMContext): Контекст стану, що використовується для реєстрації користувача
        Returns:
            None
        """
        is_user_registered = await self.check_user(message.from_user.id)

        if is_user_registered:
            
            await message.answer("👋 Доброго дня, це бот для запису на процедуру 😈 кастрації!\n"
                                 "✅ Ви вже зареєстровані! ✅", 
                                 message_effect_id=get_random_success_effect())
            return
        else:
            await message.answer("👋 Доброго дня, це бот для запису на процедуру 😈 кастрації, давайте для початку пройдемо просту 📝 реєстрацію!\n"
                                 "Напишіть своє <b><u>Ім'я та Прізвище</u></b> для запису на процедуру (<u>максимум 150 символів</u>).", 
                                 message_effect_id=get_random_success_effect(), parse_mode="HTML")
            
            await state.set_state(RegistrationStates.write_real_full_name)


    def is_valid_ukrainian_phone(self, phone: str) -> bool:
        """
        Перевірка валідності українського номера телефону
        Args:
            phone (str): Номер телефону
        Returns:
            bool: True, якщо номер валідний, False, якщо номер невалідний
        """
        pattern = r"^0\d{9}$"
        return re.match(pattern, phone) is not None
    

    def is_valid_email(self, email: str) -> bool:
        """
        Перевірка валідності електронної пошти
        Args:
            email (str): Електронна пошта
        Returns:
            bool: True, якщо електронна пошта валідна, False, якщо електронна пошта невалідна
        """
        try:
            validate_email(email)
            return True
        except EmailNotValidError:
            return False
        
        
    def is_valid_date(self, date_str: str) -> bool:
        """
        Перевірка валідності дати
        Args:
            date_str (str): Дата у форматі dd.mm.yyyy
        Returns:
            bool: True, якщо дата валідна, False, якщо дата невалідна
        """
        try:
            date_obj = datetime.strptime(date_str, '%d.%m.%Y')
            if date_obj.year < 1900 or date_obj >= datetime.now():
                return False
            return True
        except ValueError:
            return False
        

    async def process_real_full_name(self, message: Message, state: FSMContext):
        """
        Обробляє введене користувачем ім'я та прізвище та переводить FSM у стан очікування підтвердження введеного ім'я та прізвища.

        Args:
            message (Message): Повідомлення від користувача.
            state (FSMContext): Контекст FSM, що використовується для реєстрації користувача.

        Returns:
            None
        """
        full_name = message.text.strip()

        if len(full_name) > 150:
            await message.answer("🚫 <b><u>Ім'я та прізвище</u> занадто довгі, будь ласка, введіть коротше.</b> 🚫", 
                                 parse_mode="HTML", message_effect_id=get_random_fail_effect())
            return 

        if not full_name:
            await message.answer("🚫 <b><u>Ім'я та прізвище</u> не можуть бути порожніми.</b> 🚫", 
                                 parse_mode="HTML", 
                                 message_effect_id=get_random_fail_effect())
            return

        pattern = r"^[А-Яа-яЇїІіЄєҐґ' -]+$"

        if not re.match(pattern, full_name):
            await message.answer("🚫 <b><u>Ім'я або прізвище</u> містить недопустимі символи. Використовуйте лише українські букви, пробіли, апострофи та дефіси.</b> 🚫",
                                 parse_mode="HTML",
                                 message_effect_id=get_random_fail_effect())
            return 
        
        try:
            name = full_name.split(" ")[0]
            surname = full_name.split(" ")[1]
        except IndexError:
            await message.answer("🚫 <b><u>Ім'я та прізвище</u> повинні бути розділені пробілом.</b> 🚫",
                                 parse_mode="HTML",
                                 message_effect_id=get_random_fail_effect())
            return


        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Так ✅", callback_data=f"confirm_real_full_name:{full_name}"),
                InlineKeyboardButton(text="❌ Ні ❌", callback_data="reject_real_full_name"),
            ]
        ])
        
        await message.answer(f"❔ Ваше ім'я: <b>{message.text}</b>. Все вірно?",
                                                        reply_markup=keyboard, parse_mode="HTML", 
                                                        message_effect_id=get_random_success_effect())
        
        await state.set_state(RegistrationStates.waiting_for_real_full_name_confirmation)


    async def confirm_real_full_name(self, callback: CallbackQuery, state: FSMContext): 
        """
        Обробляє підтвердження ім'я та прізвища користувача та переводить FSM у стан введення номера телефону.

        Args:
            callback (CallbackQuery): Повідомлення від користувача.
            state (FSMContext): Контекст FSM, що використовується для реєстрації користувача.

        Returns:
            None
        """

        full_name = callback.data.split(":")[1]

        await state.update_data(real_full_name=full_name)
       
        await callback.message.edit_text(
            "🙏 Дякую за надане <b>ім'я та прізвище</b> (воно потрібне для запису).\n"
            "Тепер ⌨️ напишіть Ваш <b><u>Контактний Номер Телефону</u></b> в форматі:\n"
            "❗ без коду країни/регіону\n"
            "❗ починаючи з 0, наприклад, 0XXXXXXXXX ❗\n"
            "❗ Телефон має бути українським ❗",
            parse_mode="HTML"
        )        
        await state.set_state(RegistrationStates.write_phone_number)


    async def reject_real_full_name(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє відмову від введеного ім'я та прізвища користувача та переводить FSM у стан введення ім'я та прізвища.

        Args:
            callback (CallbackQuery): Повідомлення від користувача.
            state (FSMContext): Контекст FSM, що використовується для реєстрації користувача.

        Returns:
            None
        """
        await callback.message.edit_text("🔁 Напишіть Cвоє ім'я <b>ще раз</b>. 🔁", parse_mode="HTML")

        await state.set_state(RegistrationStates.write_real_full_name)


    async def process_phone_number(self, message: Message, state: FSMContext):
        """
        Обробляє введений користувачем номер телефону та переводить FSM у стан очікування підтвердження номера телефону.

        Args:
            message (Message): Повідомлення від користувача.
            state (FSMContext): Контекст FSM, що використовується для реєстрації користувача.

        Returns:
            None
        """
        phone_number = message.text.strip()

        if not self.is_valid_ukrainian_phone(phone_number):
            await message.answer("Ваш <b>Контактний Номер Телефону</b> має бути у форматі:\n"
                                 "❗ без коду країни/регіону\n"
                                 "❗ починаючи з 0, наприклад, 0XXXXXXXXX ❗",
                                 "❗ Телефон має бути українським ❗", parse_mode="HTML", 
                                 message_effect_id=get_random_fail_effect())
            return

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Так ✅", callback_data=f"confirm_phone_number:{phone_number}"),
                InlineKeyboardButton(text="❌ Ні ❌", callback_data="reject_phone_number"),
            ]
        ])
        
        await message.answer(f"❔ Ваш номер телефону: <b>{message.text}</b>\n" 
                              "Все вірно?",
                            reply_markup=keyboard, parse_mode="HTML", 
                            message_effect_id=get_random_success_effect())
        
        await state.set_state(RegistrationStates.waiting_for_phone_number_confirmation)
        
    
    async def confirm_phone_number(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє підтвердження номера телефону користувача та переводить FSM у стан введення електронної пошти.

        Args:
            callback (CallbackQuery): Callback від користувача.
            state (FSMContext): Контекст FSM, що використовується для реєстрації користувача.

        Returns:
            None
        """
        phone_number = callback.data.split(":")[1]
        await state.update_data(phone_number=phone_number)

        await callback.message.edit_text("🙏 Дякую, за наданий Вами <b>контактний номер телефону</b>!\n"
                                         "Тепер напишіть свою <b><u>електронну пошту</u></b> ❗(<u>максимум 50 символів</u>)❗", 
                                         parse_mode="HTML")
        
        await state.set_state(RegistrationStates.write_email)


    async def reject_phone_number(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє відмову від введеного номера телефону користувача та переводить FSM у стан введення номера телефону.

        Args:
            callback (CallbackQuery): Callback від користувача.
            state (FSMContext): Контекст FSM, що використовується для реєстрації користувача.

        Returns:
            None
        """ 
        await callback.message.edit_text("🔁 Напишіть Cвій номер телефону <b>ще раз</b> 🔁", 
                                         parse_mode="HTML")

        await state.set_state(RegistrationStates.write_phone_number)


    async def process_email(self, message: Message, state: FSMContext):
        """
        Обробляє електронну пошту користувача та переводить FSM у стан підтвердження електронної пошти.

        Args:
            message (Message): Повідомлення від користувача.
            state (FSMContext): Контекст FSM, що використовується для реєстрації користувача.

        Returns:
            None
        """
        email = message.text.strip()

        if len(email) > 50:
            await message.answer("❗ Електронна пошта <u>занадто довга</u>, будь ласка, введіть <b>коротшу</b>. ❗",
                                 parse_mode="HTML", 
                                 message_effect_id=get_random_fail_effect())
            return
        if not self.is_valid_email(email):
            await message.answer("❗ Ваша електронна пошта <u>написана не правильно</u>. Спробуєте ще раз. ❗",
                                 parse_mode="HTML", 
                                 message_effect_id=get_random_fail_effect())
            return
                  
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Так ✅", callback_data=f"confirm_email:{email}"),
                InlineKeyboardButton(text="❌ Ні ❌", callback_data="reject_email"),
            ]
        ])
        
        await message.answer(f"❔ Ваша електронна пошта: <b>{message.text}</b>. Все вірно?",
                                                        reply_markup=keyboard, parse_mode="HTML", 
                                                        message_effect_id=get_random_success_effect())
        
        await state.set_state(RegistrationStates.waiting_for_email_confirmation)

    
    async def confirm_email(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє підтвердження електронної пошти користувача та переводить FSM у стан введення дати народження.

        Args:
            callback (CallbackQuery): Callback від користувача.
            state (FSMContext): Контекст FSM, що використовується для реєстрації користувача.

        Returns:
            None
        """
        email = callback.data.split(":")[1]

        await state.update_data(email=email)

        await callback.message.edit_text(f"🙏 Дякую, за надану Вами <b>електронну пошту</b>: <b>{email}</b>.\n"
                                         "Тепер напишіть Вашу <b><u>дату народження</u></b> (в форматі <u>ДД.ММ.РРРР</u>)\n\n"
                                         "❗ Якщо ви <u><b>неповнолітня особа</b></u> з вами зв'яжеться майстер для уточнення контактів батьків ❗", 
                                      parse_mode="HTML")

        await state.set_state(RegistrationStates.write_date_of_birth)


    async def reject_email(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє відхилення електронної пошти користувача та перевоидть FSM у стан повторного введення електронної пошти.

        Args:
            callback (CallbackQuery): Callback від користувача.
            state (FSMContext): Контекст FSM, що використовується для реєстрації користувача.

        Returns:
            None
        """
        await callback.message.edit_text("🔁 Напишіть Cвою електронну пошту <b>ще раз</b> 🔁", 
                                         parse_mode="HTML")

        await state.set_state(RegistrationStates.write_email)


    async def process_date_of_birth(self, message: Message, state: FSMContext):
        """
        Обробляє введення дати народження користувача та переводить FSM у стан підтвердження дати народження.

        Args:
            message (Message): Повідомлення від користувача.
            state (FSMContext): Контекст FSM, що використовується для реєстрації користувача.

        Returns:
            None
        """
        date_of_birth = message.text.strip()

        if not self.is_valid_date(date_of_birth):
            await message.answer("❗ Ваша дата народження <u>написана не правильно</u>. Спробуєте <b>ще раз</b> ❗", 
                                 parse_mode="HTML")
            return

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Так ✅", callback_data=f"confirm_date_of_birth:{date_of_birth}"),
                InlineKeyboardButton(text="❌ Ні ❌", callback_data="reject_date_of_birth"),
            ]
        ])
        
        await message.answer(f"❔ Ваша дата народження: <b>{message.text}</b>. Все вірно?",
                                                        reply_markup=keyboard, parse_mode="HTML", 
                                                        message_effect_id=get_random_success_effect())
        
        await state.set_state(RegistrationStates.waiting_for_date_of_birth_confirmation)


    async def confirm_date_of_birth(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє підтвердження дати народження користувача та
        через 1 секунду відправляє повідомлення про перехід до остаточного підтвердження всіх введених даних.
        Також переводить FSM у стан остаточного підтвердження всіх введених даних.

        Args:
            callback (CallbackQuery): Callback від користувача.
            state (FSMContext): Контекст FSM, що використовується для реєстрації користувача.

        Returns:
            None
        """

        date_of_birth = callback.data.split(":")[1]

        await state.update_data(date_of_birth=date_of_birth)

        await callback.message.edit_text("🙏 Дякую, за надану Вами <b>дату народження</b>!",
                                         parse_mode="HTML")
        
        await asyncio.sleep(1)
        
        data = await state.get_data()

        full_name = data.get("real_full_name")
        phone_number = data.get("phone_number")
        email = data.get("email")
        date_of_birth = data.get("date_of_birth")

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Так ✅", callback_data="confirm_final"),
                InlineKeyboardButton(text="❌ Ні ❌", callback_data="reject_final"),
            ]
        ])

        await callback.message.answer(f"Ваше 👤 ім'я та прізвище: <b>{full_name}</b>.\n"
                                      f"Ваш 📱 номер телефону: <b>{phone_number}</b>.\n"
                                      f"Ваша 📧 електронна пошта: <b>{email}</b>.\n"
                                      f"Ваша 🎂 дата народження: <b>{date_of_birth}</b>.\n\n"
                                      "❔ Чи всі дані вказані правильно?",
                             reply_markup=keyboard, 
                             parse_mode="HTML", 
                             message_effect_id=get_random_success_effect())
        
        await state.set_state(RegistrationStates.waiting_for_final_confirmation)

    
    async def reject_date_of_birth(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє відмову від введеної дати народження користувача та переводить FSM у стан введення дати народження.

        Args:
            callback (CallbackQuery): Callback від користувача.
            state (FSMContext): Контекст FSM, що використовується для реєстрації користувача.

        Returns:
            None
        """
        await callback.message.edit_text("🔁 Напишіть Cвою дату народження <b>ще раз</b> 🔁",
                                         parse_mode="HTML")
        
        await state.set_state(RegistrationStates.write_date_of_birth)        


    async def confirm_final(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє підтвердження всіх введених даних користувача та переводить FSM у стан завершення реєстрації.

        Args:
            callback (CallbackQuery): Callback від користувача.
            state (FSMContext): Контекст FSM, що використовується для реєстрації користувача.

        Returns:
            None
        """

        data = await state.get_data()

        real_full_name = data.get("real_full_name")
        phone_number = data.get("phone_number")
        email = data.get("email")
        date_of_birth = data.get("date_of_birth")

        await self.add_user(user_id=callback.from_user.id, 
                            tg_name = f"{callback.from_user.first_name or ''} {callback.from_user.last_name or ''}".strip(), 
                            tg_nickname=callback.from_user.username, 
                            real_full_name=real_full_name,
                            phone_number=phone_number,
                            email=email,
                            date_of_birth=date_of_birth)

        await callback.message.edit_text("😘 Дякую за реєстрацію! 😘",
                                         parse_mode="HTML")
        
        await state.clear()

    
    async def reject_final(self, callback: CallbackQuery, state: FSMContext):
        """
        Обробляє відмову від всіх введених даних користувача та переводить FSM у стан введення ім'я та прізвища.

        Args:
            callback (CallbackQuery): Callback від користувача.
            state (FSMContext): Контекст FSM, що використовується для реєстрації користувача.

        Returns:
            None
        """
        await callback.message.edit_text("😢 Нажаль, ви знайшли помилку в реєстраціі 🥲 давайте спробуємо знову.\n"
                                         "⌨️ Напишіть своє <b><u>Ім'я та Прізвище</u></b> для запису на процедуру (<u>максимум 150 символів</u>).", 
                                         parse_mode="HTML")

        await state.set_state(RegistrationStates.write_real_full_name)
        

    async def cancel_handler(self, message: Message, state: FSMContext):
        """
        Скасовує реєстрацію
        Args:
            message (Message): повідомлення
            state (FSMContext): контекст стану
        Returns:
            None
        """
        await state.clear()
        await message.answer("❗ Ви скасували реєстрацію ❗", message_effect_id=get_random_fail_effect())


