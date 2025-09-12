from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from config import (
    CANCEL, BACK, HOZIR, BOSHQA, LOCAL_SCOPE, INTERCITY_SCOPE, REGIONS
)
from keyboards import (
    order_keyboard, contact_keyboard, vehicle_keyboard, pickup_keyboard,
    when_keyboard, scope_keyboard, region_keyboard, keyboard_with_back_cancel
)
from common import (
    drafts, user_profiles, orders, order_summary_text, group_post_text,
    is_hhmm, normalize_hhmm
)
from config import DRIVERS_CHAT_ID, TZ

router = Router(name="customer_flow")

async def prompt_order_flow(message: types.Message):
    uid = message.from_user.id
    profile = user_profiles.get(uid)
    if not profile or not profile.get("phone"):
        await message.answer("Iltimos, telefon raqamingizni yuboring 📞", reply_markup=contact_keyboard())
        return
    drafts[uid] = {"stage": "scope", "scope": None, "region": None, "vehicle": None, "from": None, "to": None, "when": None}
    await message.answer("🗺️ Buyurtma turini tanlang:", reply_markup=scope_keyboard())

@router.message(Command("buyurtma"))
async def buyurtma_cmd(message: types.Message):
    await prompt_order_flow(message)

@router.message(F.text == "🚖 Buyurtma berish")
async def buyurtma_btn(message: types.Message):
    await prompt_order_flow(message)

@router.message(F.text == CANCEL)
async def cancel_flow(message: types.Message):
    uid = message.from_user.id
    drafts.pop(uid, None)
    await message.answer("❌ Bekor qilindi.", reply_markup=order_keyboard())

@router.message(F.location)
async def location_received(message: types.Message):
    uid = message.from_user.id
    if uid not in drafts:
        return
    d = drafts[uid]
    if d.get("stage") != "from":
        return
    lat = message.location.latitude
    lon = message.location.longitude
    d["from"] = f"https://maps.google.com/?q={lat},{lon}"
    d["stage"] = "to"
    await message.answer("✅ Lokatsiya qabul qilindi.\n\n📦 Endi yuk **qayerga** yetkaziladi? Manzilni yozing:",
                         reply_markup=keyboard_with_back_cancel([], show_back=True))

@router.message(F.text == BACK)
async def back_flow(message: types.Message):
    uid = message.from_user.id
    d = drafts.get(uid)
    if not d:
        await message.answer("Asosiy menyu", reply_markup=order_keyboard())
        return
    stage = d["stage"]
    if stage == "scope":
        drafts.pop(uid, None)
        await message.answer("Asosiy menyu", reply_markup=order_keyboard()); return
    if stage == "region":
        d["stage"] = "scope"
        await message.answer("🗺️ Buyurtma turini tanlang:", reply_markup=scope_keyboard()); return
    if stage == "confirm":
        d["stage"] = "when_select"
        await message.answer("🕒 Qaysi **vaqtga** kerak?\nTugmalardan tanlang yoki `HH:MM` yozing.", reply_markup=when_keyboard()); return
    if stage == "vehicle":
        await message.answer("🚚 Qanday yuk mashinasi kerak?\nQuyidagidan tanlang yoki o‘zingiz yozing:", reply_markup=vehicle_keyboard()); return
    if stage == "from":
        d["stage"] = "vehicle"
        await message.answer("🚚 Qanday yuk mashinasi kerak?\nQuyidagidan tanlang yoki o‘zingiz yozing:", reply_markup=vehicle_keyboard()); return
    if stage == "to":
        d["stage"] = "from"
        await message.answer("📍 Yuk **qayerdan** olinadi?\nManzilni yozing yoki “📍 Lokatsiyani yuborish”:", reply_markup=pickup_keyboard()); return
    if stage in ("when_select", "when_input"):
        d["stage"] = "to"
        await message.answer("📦 Yuk **qayerga** yetkaziladi? Manzilni yozing:", reply_markup=keyboard_with_back_cancel([], show_back=True)); return

@router.message(F.text)
async def collect_flow(message: types.Message):
    uid = message.from_user.id
    if uid not in drafts:
        return
    d = drafts[uid]; stage = d["stage"]; text = (message.text or "").strip()

    if stage == "scope":
        if text == LOCAL_SCOPE:
            d["scope"] = "local"
            d["stage"] = "vehicle"
            await message.answer("🚚 Qanday yuk mashinasi kerak?\nQuyidagidan tanlang yoki o‘zingiz yozing:", reply_markup=vehicle_keyboard()); return
        elif text == INTERCITY_SCOPE:
            d["scope"] = "intercity"
            d["stage"] = "region"
            await message.answer("🌍 Qaysi viloyatga?\nRo‘yxatdan tanlang:", reply_markup=region_keyboard()); return
        else:
            await message.answer("Iltimos, tugmalardan birini tanlang:", reply_markup=scope_keyboard()); return

    if stage == "region":
        if text in REGIONS:
            d["region"] = text
            d["stage"] = "vehicle"
            await message.answer("🚚 Qanday yuk mashinasi kerak?\nQuyidagidan tanlang yoki o‘zingiz yozing:", reply_markup=vehicle_keyboard()); return
        else:
            await message.answer("Iltimos, ro‘yxatdan viloyatni tanlang:", reply_markup=region_keyboard()); return

    if stage == "vehicle":
        d["vehicle"] = text if text else "Noma'lum"
        d["stage"] = "from"
        await message.answer("📍 Yuk **qayerdan** olinadi?\nManzilni yozing yoki “📍 Lokatsiyani yuborish”:", reply_markup=pickup_keyboard()); return

    if stage == "from":
        d["from"] = text; d["stage"] = "to"
        await message.answer("📦 Yuk **qayerga** yetkaziladi? Manzilni yozing:", reply_markup=keyboard_with_back_cancel([], show_back=True)); return

    if stage == "to":
        d["to"] = text; d["stage"] = "when_select"
        await message.answer("🕒 Qaysi **vaqtga** kerak?\nTugmalardan tanlang yoki `HH:MM` yozing.", reply_markup=when_keyboard()); return

    if stage == "when_select":
        if text == HOZIR:
            from datetime import datetime
            from config import TZ
            d["when"] = datetime.now(TZ).strftime("%H:%M")
            d["stage"] = "confirm"
            await _ask_confirm(message, d); return
        if text == BOSHQA:
            d["stage"] = "when_input"
            await message.answer("⏰ Vaqtni kiriting (`HH:MM`, masalan: `19:00`):", reply_markup=keyboard_with_back_cancel([], show_back=True)); return
        if is_hhmm(text):
            d["when"] = normalize_hhmm(text)
            d["stage"] = "confirm"
            await _ask_confirm(message, d); return
        await message.answer("❗️ Vaqt formati `HH:MM` bo‘lishi kerak. Yoki tugmalarni tanlang.", reply_markup=when_keyboard()); return

    if stage == "when_input":
        if is_hhmm(text):
            d["when"] = normalize_hhmm(text)
            d["stage"] = "confirm"
            await _ask_confirm(message, d); return
        await message.answer("❗️ Noto‘g‘ri format. `HH:MM` yozing (masalan: `19:00`).", reply_markup=keyboard_with_back_cancel([], show_back=True)); return

async def _ask_confirm(message: types.Message, d: dict):
    uid = message.from_user.id
    ikb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"confirm_{uid}")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"canceldraft_{uid}")]
    ])
    await message.answer(order_summary_text(uid, d), reply_markup=ikb)

@router.callback_query(F.data.startswith("canceldraft_"))
async def cancel_draft(callback: types.CallbackQuery):
    try:
        customer_id = int(callback.data.split("_")[1])
    except Exception:
        await callback.answer("Xato ID.", show_alert=True); return
    if callback.from_user.id != customer_id:
        await callback.answer("Faqat o‘zingizning buyurtma draftingizni bekor qila olasiz.", show_alert=True); return
    drafts.pop(customer_id, None)
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass
    await callback.message.bot.send_message(customer_id, "❌ Buyurtma bekor qilindi.")
    await callback.answer("Bekor qilindi.")

@router.callback_query(F.data.startswith("confirm_"))
async def confirm_my_order(callback: types.CallbackQuery):
    try:
        cust_id = int(callback.data.split("_")[1])
    except Exception:
        await callback.answer("Xato ID.", show_alert=True); return
    uid = callback.from_user.id
    if uid != cust_id:
        await callback.answer("Bu buyurtmani tasdiqlashga ruxsat yo‘q.", show_alert=True); return
    d = drafts.get(uid)
    if not d or d.get("stage") != "confirm":
        await callback.answer("Tasdiqlash uchun ma’lumot topilmadi.", show_alert=True); return
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass
    await finalize_and_send(callback.message, d)
    await callback.answer("Tasdiqlandi.")

async def finalize_and_send(message: types.Message, d: dict):
    from config import DRIVERS_CHAT_ID
    uid = message.from_user.id
    order_data = {
        "scope": d.get("scope"),
        "region": d.get("region"),
        "vehicle": d["vehicle"],
        "from": d["from"],
        "to": d["to"],
        "when": d["when"],
    }
    ikb_group = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❗️ Qabul qilish", callback_data=f"accept_{uid}")]
    ])
    sent = await message.bot.send_message(DRIVERS_CHAT_ID, group_post_text(uid, order_data), reply_markup=ikb_group)
    orders[uid] = {
        **order_data, "msg_id": sent.message_id, "status": "open",
        "driver_id": None, "cust_info_msg_id": None, "drv_info_msg_id": None,
        "cust_rating_msg_id": None, "rating": None, "reminder_tasks": []
    }
    ikb_cust = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Buyurtmani bekor qilish", callback_data=f"cancel_{uid}")]
    ])
    await message.answer("✅ Buyurtma haydovchilarga yuborildi.\nKerak bo‘lsa bekor qilishingiz mumkin.", reply_markup=ikb_cust)
    await message.answer("Asosiy menyu", reply_markup=order_keyboard())
    drafts.pop(uid, None)
