# Onda Mobel - Bot

Асинхронный Telegram-бот каталога мебели на Python 3.11+, Aiogram 3, SQLAlchemy 2 и SQLite.

## Запуск (Windows / PyCharm)

1. Установите Python 3.11 или новее.
2. Откройте папку проекта в PyCharm.
3. Создайте виртуальное окружение и установите зависимости:

   ```powershell
   py -3.11 -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

4. Скопируйте `.env.example` в `.env` и заполните `BOT_TOKEN`, `ADMIN_IDS`, `MANAGER_CONTACT`, `COMPANY_CONTACT`.
   Токен получите у BotFather. `ADMIN_IDS` — числовые Telegram ID администраторов через запятую.
5. Запустите:

   ```powershell
   python main.py
   ```

База `database/database.db` и таблицы будут созданы автоматически при первом запуске.

## Alembic

Автоматическое создание таблиц включено для первого запуска. Для управления схемой через миграции:

```powershell
alembic upgrade head
```

Новые миграции:

```powershell
alembic revision --autogenerate -m "описание изменений"
alembic upgrade head
```

## Важные примечания

- Telegram `file_id` сохраняется в SQLite и используется для повторной отправки фото.
- Администратор определяется по `ADMIN_IDS`; при `/start` или `/admin_panel` запись пользователя обновляется и получает флаг `is_admin`.
- Внутренняя история навигации хранится в памяти процесса и сбрасывается при перезапуске.
- В текущем варианте список удаления ограничен первыми 50 товарами; для большого каталога можно добавить отдельную пагинацию админского списка.
- Ветки категорий определяются полем `category_type`: `kitchen`, `bedroom`, `soft`, `tables`, `storage`, `mattresses`, `beds`, `wardrobes`, `other`.
