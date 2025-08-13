import os
import asyncio
from dotenv import load_dotenv
from databases import Database

load_dotenv()

class DatabaseManager:
    """
    Клас для управління базою даних.
    """
    def __init__(self):
        """
        Ініціалізація класу DatabaseManager:
        - Отримання URL бази даних з змінних середовища
        - Підключення до бази даних
        Args:
            database_url: URL бази даних
            database: Об'єкт бази даних
        Returns:
            None
        """
        self.database_url = os.getenv("DATABASE_URL")
        if not self.database_url:
            raise ValueError("DATABASE_URL не знайдено у .env файлі.")
        
        self.database = Database(self.database_url)


    async def connect_db(self):
        """
        Підключення до бази даних.
        Args:
            None
        Returns:
            None
        """
        await self.database.connect()
        

    async def disconnect_db(self):
        """
        Відключення від бази даних.
        Args:
            None
        Returns:
            None
        """
        await self.database.disconnect()


    async def create_table(self):
        """
        Створення таблиць в базі даних (users та records).
        Args:
            None
        Returns:
            None
        """
        try:
            await self.connect_db()
            await self.database.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    tg_id BIGINT UNIQUE NOT NULL,
                    tg_name VARCHAR(100) NOT NULL,
                    tg_nickname VARCHAR(32) NOT NULL UNIQUE,
                    real_full_name VARCHAR(150) NOT NULL,
                    phone_number VARCHAR(20) NOT NULL UNIQUE,
                    email VARCHAR(50) NOT NULL UNIQUE,
                    date_of_birth DATE NOT NULL,
                    is_active BOOLEAN DEFAULT TRUE,
                    is_banned BOOLEAN DEFAULT FALSE,
                    is_admin BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
                );
                """
            )
            print("Таблиця users створена або вже існує.")

            await self.database.execute(
                """
                CREATE TABLE IF NOT EXISTS records (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    procedure VARCHAR NOT NULL,
                    date DATE NOT NULL,
                    time TIME NOT NULL,
                    is_cancelled BOOLEAN DEFAULT FALSE,
                    is_done BOOLEAN DEFAULT FALSE,
                    is_paid BOOLEAN DEFAULT FALSE,
                    is_confirmed BOOLEAN DEFAULT FALSE,
                    payment_method VARCHAR(10) DEFAULT 'cash' CHECK (payment_method IN ('cash', 'card')),
                    rating SMALLINT CHECK (rating BETWEEN 1 AND 5) DEFAULT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(tg_id) ON DELETE CASCADE
                );
                """
            )

            print("Таблиця records створена або вже існує.")

        except Exception as e:
            print(f"Помилка при створенні таблиці: {e}")
        finally:
            await self.disconnect_db()


    async def drop_table(self, table_name: str):
        """
        Видалення таблиці з бази даних.
        Args:
            table_name: Назва таблиці
        Returns:
            None
        """
        try:
            await self.connect_db()
            await self.database.execute(f"DROP TABLE IF EXISTS {table_name};")

            print(f"Таблиця {table_name} видалена, якщо існувала.")
        except Exception as e:
            print(f"Помилка при видаленні таблиці: {e}")
        finally:
            await self.disconnect_db()


    async def execute_query(self, query, values):
        """
        Виконує SQL-запит для вставки або оновлення одного запису у базі даних.

        Args:
            query (str): SQL-запит.
            values (list[dict]): Список параметрів для запиту.

        Returns:
            None
        """
        try:
            await self.connect_db()
            await self.database.execute(query, values)

            print("Дані успішно записані.", values)
        except Exception as e:
            print(f"Помилка при записі даних: {e}")
        finally:
            await self.disconnect_db()


    async def execute_many_query(self, query, values):
        """
        Виконує SQL-запит для вставки або оновлення кількох записів у базі даних.

        Args:
            query (str): SQL-запит.
            values (list[dict]): Список параметрів для запиту.

        Returns:
            None
        """
        try:
            await self.connect_db()
            await self.database.execute_many(query, values)

            print("Дані успішно записані.\n", values)
        except Exception as e:
            print(f"Помилка при записі даних: {e}")
        finally:
            await self.disconnect_db()


    async def fetch_one_query(self, query, values):
        """
        Виконує SQL-запит для отримання одного запису з бази даних.

        Args:
            query (str): SQL-запит.
            values (dict): Параметри запиту у форматі словника.

        Returns:
            Record | None: Отриманий запис або None, якщо дані відсутні.
        """
        try:
            await self.connect_db()
            response = await self.database.fetch_one(query, values)

            print("Дані успішно отримані.")
            return response
        except Exception as e:
            print(f"Помилка при отриманні даних: {e}")
        finally:
            await self.disconnect_db()

    
    async def fetch_all_query(self, query, values):
        """
        Виконує SQL-запит для отримання кількох записів з бази даних.

        Args:
            query (str): SQL-запит.
            values (dict): Параметри запиту у форматі словника.

        Returns:
            Record | None: Отриманий запис або None, якщо дані відсутні.
        """
        try:
            await self.connect_db()

            response = await self.database.fetch_all(query, values)

            print("Дані успішно отримані.")
            return response

        except Exception as e:
            print(f"Помилка при отриманні даних: {e}")
        finally:
            await self.disconnect_db()  


if __name__ == "__main__":
    async def main():
        db = DatabaseManager()

        await db.drop_table("records")
        # await db.drop_table("users")
        
        await db.create_table()

    asyncio.run(main()) 