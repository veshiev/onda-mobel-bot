import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class ConfigBot:
    TOKEN: str = os.getenv("BOT_TOKEN", "")
    ADMIN_IDS: tuple[int, ...] = tuple(
        int(item.strip()) for item in os.getenv("ADMIN_IDS", "").split(",")
        if item.strip().isdigit()
    )
    MANAGER_CONTACT: str = os.getenv("MANAGER_CONTACT", "@onda_manager")
    COMPANY_NAME: str = os.getenv("COMPANY_NAME", "Onda Mobel")
    COMPANY_CONTACT: str = os.getenv("COMPANY_CONTACT", "Контакты уточняйте у менеджера.")
