from datetime import datetime
from uuid import uuid4
from sqlalchemy import String, Integer, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.engine import Base

def new_id() -> str:
    return str(uuid4())

class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    telegram_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False, index=True)
    username: Mapped[str | None] = mapped_column(String, nullable=True)
    firstname: Mapped[str | None] = mapped_column(String, nullable=True)
    lastname: Mapped[str | None] = mapped_column(String, nullable=True)
    registration_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

class Category(Base):
    __tablename__ = "categories"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category_type: Mapped[str] = mapped_column(String(40), nullable=False, default="other")
    type_key: Mapped[str | None] = mapped_column(String(40), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    furniture: Mapped[list["Furniture"]] = relationship(
        back_populates="category", cascade="all, delete-orphan"
    )

class Furniture(Base):
    __tablename__ = "furniture"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category_id: Mapped[str] = mapped_column(ForeignKey("categories.id", ondelete="CASCADE"), nullable=False)
    category_name: Mapped[str] = mapped_column(String(120), nullable=False)
    country_origin: Mapped[str] = mapped_column(String(30), nullable=False, default="Россия")
    subtype: Mapped[str | None] = mapped_column(String(30), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    category: Mapped["Category"] = relationship(back_populates="furniture")
    photos: Mapped[list["FurniturePhotos"]] = relationship(
        back_populates="furniture", cascade="all, delete-orphan",
        passive_deletes=True, order_by="FurniturePhotos.created_at"
    )

class FurniturePhotos(Base):
    __tablename__ = "furniture_photos"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    furniture_id: Mapped[str] = mapped_column(ForeignKey("furniture.id", ondelete="CASCADE"), nullable=False)
    file_path: Mapped[str] = mapped_column(String(512), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    furniture: Mapped["Furniture"] = relationship(back_populates="photos")

class CooperationRequest(Base):
    __tablename__ = "cooperation_requests"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    telegram_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    username: Mapped[str | None] = mapped_column(String, nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="new", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
