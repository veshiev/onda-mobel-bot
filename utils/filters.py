from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery
from database.requests import is_admin

class AdminFilter(BaseFilter):
    async def __call__(self, event: CallbackQuery) -> bool:
        return await is_admin(event.from_user.id)
