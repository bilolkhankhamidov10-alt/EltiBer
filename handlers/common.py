from datetime import datetime, time as dtime, timedelta
from typing import Dict, Any, List
from config import TZ, SUBSCRIPTION_PRICE

# === In-memory states ===
user_profiles: Dict[int, dict] = {}
drafts: Dict[int, dict] = {}
driver_onboarding: Dict[int, dict] = {}
orders: Dict[int, dict] = {}
pending_invites: Dict[int, dict] = {}
subscriptions: Dict[int, dict] = {}
trial_members: Dict[int, dict] = {}

# === Helpers ===
def is_hhmm(s: str) -> bool:
    try:
        datetime.strptime(s, "%H:%M")
        return True
    except Exception:
        return False

def normalize_hhmm(s: str) -> str:
    try:
        t = datetime.strptime(s, "%H:%M").time()
        return t.strftime("%H:%M")
    except Exception:
        return s

def phone_display(p: str) -> str:
    if not p:
        return "—"
    p = str(p)
    return p if p.startswith("+") else f"+{p}"

def _route_label(order: dict) -> str:
    if order.get("scope") == "intercity":
        dest = order.get("region", "—")
        if dest in ("Toshkent viloyati", "Toshkent shahri"):
            dest = "Toshkent"
        return f"Qo'qon - {dest}"
    return "Qo'qon ichida"

def group_post_text(customer_id: int, order: dict, status_note: str | None = None) -> str:
    customer_name = user_profiles.get(customer_id, {}).get("name", "Mijoz")
    route_type = _route_label(order)
    base = (
        f"📦 Yangi buyurtma!\n"
        f"👤 Mijoz: {customer_name}\n"
        f"🚚 Mashina: {order['vehicle']}\n"
        f"🧭 Yo'nalish turi: {route_type}\n"
        f"➡️ Yo‘nalish:\n"
        f"   • Qayerdan: {order['from']}\n"
        f"   • Qayerga: {order['to']}\n"
        f"🕒 Vaqt: {order['when']}\n"
        f"ℹ️ Telefon raqami guruhda ko‘rsatilmaydi."
    )
    if status_note:
        base += f"\n{status_note}"
    return base

def order_summary_text(uid: int, d: dict) -> str:
    route_type = _route_label(d)
    return (
        "📝 Buyurtmangizni tekshirib oling:\n"
        f"🚚 Mashina: {d['vehicle']}\n"
        f"🧭 Yo'nalish turi: {route_type}\n"
        f"➡️ Yo‘nalish:\n"
        f"   • Qayerdan: {d['from']}\n"
        f"   • Qayerga: {d['to']}\n"
        f"🕒 Vaqt: {d['when']}\n\n"
        "Agar hammasi to‘g‘ri bo‘lsa, quyidagi tugmani bosing."
    )

def _event_dt_today_or_now(hhmm: str, now: datetime | None = None) -> datetime:
    now = now or datetime.now(TZ)
    try:
        h, m = map(int, hhmm.split(":"))
        target = datetime.combine(now.date(), dtime(hour=h, minute=m, tzinfo=TZ))
    except Exception:
        return now
    return target if target > now else now

async def _sleep_and_notify(delay_sec: float, bot, chat_id: int, text: str):
    import asyncio
    try:
        if delay_sec > 0:
            await asyncio.sleep(delay_sec)
        await bot.send_message(chat_id, text, disable_web_page_preview=True)
    except asyncio.CancelledError:
        return
    except Exception:
        pass

def cancel_driver_reminders(customer_id: int):
    order = orders.get(customer_id)
    if not order:
        return
    tasks = order.get("reminder_tasks") or []
    for t in tasks:
        try:
            t.cancel()
        except Exception:
            pass
    order["reminder_tasks"] = []

def schedule_driver_reminders(customer_id: int, bot):
    import asyncio
    order = orders.get(customer_id)
    if not order or order.get("status") != "accepted":
        return
    driver_id = order.get("driver_id")
    if not driver_id:
        return

    cancel_driver_reminders(customer_id)
    now = datetime.now(TZ)
    event_dt = _event_dt_today_or_now(order["when"], now=now)
    seconds_to_event = (event_dt - now).total_seconds()
    milestones = [
        (3600, "⏳ 1 soat qoldi"),
        (1800, "⏳ 30 daqiqa qoldi"),
        (900,  "⏳ 15 daqiqa qoldi"),
        (0,    "⏰ Vaqti bo‘ldi")
    ]
    base = f"{order['when']} vaqti uchun buyurtma.\nYo‘nalish: {order['from']} → {order['to']}\nMuvofiqlashtirishni unutmang."
    order["reminder_tasks"] = []
    for offset, label in milestones:
        delay = seconds_to_event - offset
        if delay < 0:
            continue
        text = f"{label} — {base}"
        task = asyncio.create_task(_sleep_and_notify(delay, bot, driver_id, text))
        order["reminder_tasks"].append(task)

def price_str() -> str:
    return f"{SUBSCRIPTION_PRICE:,}".replace(",", " ")
