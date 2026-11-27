import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")

    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = os.getenv("DB_PORT", "3306")
    DB_NAME = os.getenv("DB_NAME", "project_azmi")
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")

    SQLALCHEMY_DATABASE_URI = "mysql+pymysql://{}:{}@{}:{}/{}".format(
        quote_plus(DB_USER),
        quote_plus(DB_PASSWORD),
        DB_HOST,
        DB_PORT,
        DB_NAME,
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    MODEL_PATH = BASE_DIR / os.getenv("MODEL_PATH", "models/phishing_cnn.keras")
    TOKENIZER_PATH = BASE_DIR / os.getenv("TOKENIZER_PATH", "models/tokenizer.pkl")
    MODEL_CONFIG_PATH = BASE_DIR / os.getenv(
        "MODEL_CONFIG_PATH",
        "models/model_config.json",
    )

    MAX_SUBJECT_LENGTH = 255
    MAX_BODY_LENGTH = 20000
