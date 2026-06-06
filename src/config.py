import os
import json

BASE_DIR = os.path.join(os.path.expanduser("~"), ".insight")
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
SESSIONS_DIR = os.path.join(DATA_DIR, "sessions")
CACHE_DIR = os.path.join(DATA_DIR, "cache")
LOGS_DIR = os.path.join(BASE_DIR, "logs")

SESSION_FILE = os.path.join(SESSIONS_DIR, "session.json")
CACHE_DB_FILE = os.path.join(CACHE_DIR, "insight_cache.db")
LAST_USERNAME_FILE = os.path.join(CACHE_DIR, ".last_username")
CONFIG_JSON_FILE = os.path.join(DATA_DIR, "config.json")

# Ensure data directories exist
for d in [DATA_DIR, OUTPUT_DIR, SESSIONS_DIR, CACHE_DIR, LOGS_DIR]:
    os.makedirs(d, exist_ok=True)

DEFAULT_CONFIG = {
    "instagram_username": "your_username",
    "instagram_password": "your_password",
    "gemini_api_keys": [],
    "gemini_model": "gemini-3.5-flash",
    "default_language": "English",
    "cache_ttl_seconds": 3600,
    "max_batch_profiles": 20
}

def load_config():
    if not os.path.exists(CONFIG_JSON_FILE):
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG
    try:
        with open(CONFIG_JSON_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return {**DEFAULT_CONFIG, **data}
    except Exception:
        return DEFAULT_CONFIG

def save_config(config_data):
    with open(CONFIG_JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(config_data, f, indent=4)

_active_config = load_config()

INSTAGRAM_USERNAME = _active_config.get("instagram_username")
INSTAGRAM_PASSWORD = _active_config.get("instagram_password")
GEMINI_API_KEYS = _active_config.get("gemini_api_keys")
GEMINI_MODEL = _active_config.get("gemini_model")
DEFAULT_LANGUAGE = _active_config.get("default_language")
CACHE_TTL_SECONDS = _active_config.get("cache_ttl_seconds")
MAX_BATCH_PROFILES = _active_config.get("max_batch_profiles")

def update_config_key(key, value):
    config = load_config()
    config[key] = value
    save_config(config)
    
    # Update current module reference so it takes effect instantly in memory
    globals()[key.upper()] = value
