import os, json, asyncio
from typing import Any

DATA_DIR = "data"
USERS_JSON = os.path.join(DATA_DIR, "users.json")
STORE_LOCK = asyncio.Lock()

def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)

def _load_json(path: str, default: Any):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

async def _save_json(path: str, data: Any):
    _ensure_data_dir()
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)

def load_users() -> dict:
    raw = _load_json(USERS_JSON, {})
    fixed = {}
    for k, v in raw.items():
        try:
            fixed[int(k)] = v
        except:
            fixed[k] = v
    return fixed

async def save_users(users: dict):
    async with STORE_LOCK:
        await _save_json(USERS_JSON, {str(k): v for k, v in users.items()})

