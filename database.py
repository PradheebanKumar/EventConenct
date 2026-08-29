from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import os
import ssl

load_dotenv()

MONGODB_URL = os.getenv("MONGODB_URL")

# Fix SSL handshake issues on Windows with Python 3.13
ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

client = AsyncIOMotorClient(
    MONGODB_URL,
    tls=True,
    tlsAllowInvalidCertificates=True
)

db = client.eventconnect

users_col = db.users
events_col = db.events
notifications_col = db.notifications
agent_sessions_col = db.agent_sessions
