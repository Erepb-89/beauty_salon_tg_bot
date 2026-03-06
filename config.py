import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN: str = os.environ["BOT_TOKEN"]
MASTER_CHAT_ID: int = int(os.environ["MASTER_CHAT_ID"])
DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///salon.db")
CHANNEL_INVITE_LINK: str = os.getenv("CHANNEL_INVITE_LINK", "")
SALON_NAME: str = os.getenv("SALON_NAME", "Blagé Salon")
SALON_ADDRESS: str = os.getenv(
    "SALON_ADDRESS",
    "г. Елабуга, ул. Интернациональная, 11А, 2 этаж, помещение 21",
)
