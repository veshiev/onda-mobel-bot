import logging
from datetime import datetime
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from database.engine import AsyncSessionLocal
from database.models import Category, Furniture, FurniturePhotos

logger = logging.getLogger(__name__)


class CrudCategory:
    """CRUD-операции для категорий мебели."""

    async def create_category(
        self,
        name: str,
        category_type: str,
        description: str | None = None,
    ) -> Optional[Category]:
        async with AsyncSessionLocal() as session:
            try:
                existing = await session.scalar(
                    select(Category).where(func.lower(Category.name) == name.lower())
                )
                if existing:
                    return None

                category = Category(
                    name=name.strip(),
                    category_type=category_type,
                    description=description,
                    is_active=True,
                    created_at=datetime.now(),
                )
                session.add(category)
                await session.commit()
                await session.refresh(category)
                return category
            except (IntegrityError, SQLAlchemyError):
                await session.rollback()
                logger.exception("Не удалось создать категорию %r", name)
                return None

    async def get_categories(self, active_only: bool = True) -> list[Category]:
        async with AsyncSessionLocal() as session:
            stmt = select(Category).order_by(Category.name)
            if active_only:
                stmt = stmt.where(Category.is_active.is_(True))
            return list((await session.scalars(stmt)).all())

    async def get_category(self, category_id: str) -> Optional[Category]:
        async with AsyncSessionLocal() as session:
            stmt = select(Category).where(Category.id == category_id)
            return await session.scalar(stmt)


class CrudFurniture:
    """Создание мебели и сохранение Telegram file_id фотографий.

    В FurniturePhotos.file_path сохраняется именно Telegram file_id.
    Файлы не скачиваются и на сервер не записываются.
    """

    async def create_furniture(
        self,
        description: str,
        category: str,
        country: str,
        subtype: str | None = None,
    ) -> Optional[Furniture]:
        async with AsyncSessionLocal() as session:
            try:
                category_obj = await session.scalar(
                    select(Category).where(
                        func.lower(Category.name) == category.strip().lower(),
                        Category.is_active.is_(True),
                    )
                )
                if category_obj is None:
                    logger.error("Активная категория %r не найдена", category)
                    return None

                furniture = Furniture(
                    description=description,
                    category_id=category_obj.id,
                    category_name=category_obj.name,
                    country_origin=country,
                    subtype=subtype,
                    created_at=datetime.now(),
                    is_active=True,
                )
                session.add(furniture)
                # flush гарантирует получение primary key до commit.
                await session.flush()
                await session.commit()
                await session.refresh(furniture)
                return furniture
            except (IntegrityError, SQLAlchemyError):
                await session.rollback()
                logger.exception("Не удалось создать мебель в категории %r", category)
                return None

    async def add_photos_to_furniture(
        self,
        furniture_id,
        photos: list[str],
    ) -> bool:
        if not photos or len(photos) > 10:
            logger.warning(
                "Для мебели %s передано недопустимое количество фотографий: %s",
                furniture_id,
                len(photos),
            )
            return False

        async with AsyncSessionLocal() as session:
            try:
                furniture = await session.get(Furniture, furniture_id)
                if furniture is None:
                    logger.error("Мебель с id=%s не найдена", furniture_id)
                    return False

                # На уровне приложения ограничиваем галерею десятью фото.
                existing_count = await session.scalar(
                    select(func.count(FurniturePhotos.id)).where(
                        FurniturePhotos.furniture_id == furniture_id
                    )
                )
                remaining = max(0, 10 - int(existing_count or 0))
                if remaining == 0:
                    logger.warning("У мебели %s уже сохранено 10 фотографий", furniture_id)
                    return False

                for photo_id in photos[:remaining]:
                    session.add(
                        FurniturePhotos(
                            furniture_id=furniture_id,
                            file_path=photo_id,  # Telegram file_id, не локальный путь
                            created_at=datetime.now(),
                        )
                    )

                await session.commit()
                return True
            except (IntegrityError, SQLAlchemyError):
                await session.rollback()
                logger.exception("Не удалось добавить фотографии для мебели %s", furniture_id)
                return False
