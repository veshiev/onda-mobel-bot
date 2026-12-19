from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from database.engine import AsyncSessionLocal
from database.models import User, Category, Furniture, FurniturePhotos, CooperationRequest

async def upsert_user(tg_user, admin_ids: tuple[int, ...] = ()) -> User:
    async with AsyncSessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == tg_user.id))
        if user is None:
            user = User(telegram_id=tg_user.id)
            session.add(user)
        user.username = tg_user.username
        user.firstname = tg_user.first_name
        user.lastname = tg_user.last_name
        user.is_admin = tg_user.id in admin_ids
        await session.commit()
        await session.refresh(user)
        return user

async def get_user(telegram_id: int):
    async with AsyncSessionLocal() as session:
        return await session.scalar(select(User).where(User.telegram_id == telegram_id))

async def is_admin(telegram_id: int) -> bool:
    user = await get_user(telegram_id)
    return bool(user and user.is_admin)

async def create_category(name: str, category_type: str, description: str | None = None):
    async with AsyncSessionLocal() as session:
        exists = await session.scalar(select(Category).where(func.lower(Category.name) == name.lower()))
        if exists:
            return None
        obj = Category(name=name, category_type=category_type, description=description)
        session.add(obj)
        await session.commit()
        await session.refresh(obj)
        return obj

async def list_categories(active_only: bool = True):
    async with AsyncSessionLocal() as session:
        stmt = select(Category).order_by(Category.created_at.desc())
        if active_only:
            stmt = stmt.where(Category.is_active.is_(True))
        return list((await session.scalars(stmt)).all())

async def get_category(category_id: str):
    async with AsyncSessionLocal() as session:
        return await session.scalar(select(Category).where(Category.id == category_id, Category.is_active.is_(True)))

async def create_furniture(category: Category, description: str, country: str, subtype: str | None, photos: list[str]):
    async with AsyncSessionLocal() as session:
        category_db = await session.get(Category, category.id)
        if not category_db or not category_db.is_active:
            return None
        item = Furniture(description=description, category_id=category_db.id,
                         category_name=category_db.name, country_origin=country, subtype=subtype)
        session.add(item)
        for file_id in photos[:10]:
            item.photos.append(FurniturePhotos(file_path=file_id))
        await session.commit()
        return item

async def count_furniture(category_id: str, country: str | None = None, subtype: str | None = None) -> int:
    async with AsyncSessionLocal() as session:
        stmt = select(func.count(Furniture.id)).where(
            Furniture.category_id == category_id, Furniture.is_active.is_(True))
        if country:
            stmt = stmt.where(Furniture.country_origin == country)
        if subtype:
            stmt = stmt.where(Furniture.subtype == subtype)
        return int(await session.scalar(stmt) or 0)

async def get_furniture_page(category_id: str, country: str | None = None,
                             subtype: str | None = None, offset: int = 0, limit: int = 5):
    async with AsyncSessionLocal() as session:
        stmt = select(Furniture).options(selectinload(Furniture.photos)).where(
            Furniture.category_id == category_id, Furniture.is_active.is_(True))
        if country:
            stmt = stmt.where(Furniture.country_origin == country)
        if subtype:
            stmt = stmt.where(Furniture.subtype == subtype)
        stmt = stmt.order_by(Furniture.created_at.desc()).offset(offset).limit(limit)
        return list((await session.scalars(stmt)).all())

async def get_furniture(item_id: str):
    async with AsyncSessionLocal() as session:
        return await session.scalar(
            select(Furniture).options(selectinload(Furniture.photos), selectinload(Furniture.category))
            .where(Furniture.id == item_id, Furniture.is_active.is_(True)))

async def list_all_furniture():
    async with AsyncSessionLocal() as session:
        return list((await session.scalars(
            select(Furniture).where(Furniture.is_active.is_(True)).order_by(Furniture.created_at.desc())
        )).all())

async def delete_furniture(item_id: str) -> bool:
    async with AsyncSessionLocal() as session:
        item = await session.get(Furniture, item_id)
        if not item:
            return False
        await session.delete(item)
        await session.commit()
        return True

async def create_cooperation_request(telegram_id: int, username: str | None, message: str):
    async with AsyncSessionLocal() as session:
        obj = CooperationRequest(telegram_id=telegram_id, username=username, message=message)
        session.add(obj)
        await session.commit()
        await session.refresh(obj)
        return obj

async def list_cooperation_requests():
    async with AsyncSessionLocal() as session:
        return list((await session.scalars(
            select(CooperationRequest).order_by(CooperationRequest.created_at.desc()).limit(50)
        )).all())

async def set_request_status(request_id: str, status: str):
    async with AsyncSessionLocal() as session:
        obj = await session.get(CooperationRequest, request_id)
        if not obj:
            return False
        obj.status = status
        await session.commit()
        return True
