from src.database.db import get_database
from pymongo.database import Database


def get_db() -> Database:
    return get_database()
