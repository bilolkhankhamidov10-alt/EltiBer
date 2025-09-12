import os
import json
import asyncio
from typing import Any, Dict
from config import DATA_DIR

STORE_LOCK = asyncio.Lock()
USERS_JSON = os.path.join(DATA_DIR, "users.json")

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
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except Exception:
        try:
            os.remove(tmp)
        except Exception:
            pass

def load_users_from_disk() -> Dict[int, dict]:
    raw = _load_json(USERS_JSON, {})
    fixed = {}
    for k, v in (raw or {}).items():
        try:
            ik = int(k)
        except Exception:
            ik = k
        fixed[ik] = v
    return fixed

async def save_users_to_disk(users: dict):
    async with STORE_LOCK:
        await _save_json(USERS_JSON, {str(k): v for k, v in (users or {}).items()})
