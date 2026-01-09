import os
from dotenv import load_dotenv

# Load variables from .env file if present
load_dotenv()


class Config:
    """Base configuration"""

    # --- MongoDB ---
    MONGODB_URI = os.getenv("MONGODB_URI")
    DATABASE_NAME = os.getenv("DATABASE_NAME", "athlete_monitoring")

    # --- Flask core ---
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    FLASK_ENV = os.getenv("FLASK_ENV", "development")

    # --- AI thresholds for athlete monitoring ---
    # Heart rate thresholds (bpm)
    HEARTRATE_HIGH = int(os.getenv("HEARTRATE_THRESHOLD_HIGH", 180))
    HEARTRATE_MODERATE = int(os.getenv("HEARTRATE_THRESHOLD_MODERATE", 160))
    HEARTRATE_LOW = int(os.getenv("HEARTRATE_THRESHOLD_LOW", 50))

    # Fatigue thresholds (1–10 scale)
    FATIGUE_HIGH = float(os.getenv("FATIGUE_THRESHOLD_HIGH", 8.5))
    FATIGUE_MODERATE = float(os.getenv("FATIGUE_THRESHOLD_MODERATE", 6.5))
    FATIGUE_LOW = float(os.getenv("FATIGUE_THRESHOLD_LOW", 3.0))

    # Training session load (e.g., minutes or RPE*duration)
    SESSION_LOAD_HIGH = int(os.getenv("SESSION_LOAD_HIGH", 120))
    SESSION_LOAD_MODERATE = int(os.getenv("SESSION_LOAD_MODERATE", 60))

    # Attendance / participation threshold (percent)
    ATTENDANCE_THRESHOLD = int(os.getenv("ATTENDANCE_THRESHOLD", 75))


class DevelopmentConfig(Config):
    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False


class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False


config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}
