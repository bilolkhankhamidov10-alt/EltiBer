# handlers/customer.py
from aiogram import types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardRemove
from keyboards import (
    order_keyboard, vehicle_keyboard, pickup_keyboard, when_keyboard,
    scope_keyboard, region_keyboard,
    HOZIR, BOSHQA, LOCAL_SCOPE, INTERCITY_SCOPE, REGIONS
)
from datetime import datetime
import config

# Xotira (oddiy RAM; kerak bo‘lsa DB ga almashtiring)
drafts = {}   # {customer_id: {...}}
orders = {}   # {customer_id: {...}}

def register_handlers(dp):

    # 🚖 Buyurtma boshlash
    @dp.message(F.text == "🚖 Buyurtma berish")
    async def new_order(message: types.Message):
        uid = message.from_user.id
        drafts[uid] = {"stage": "scope"}   # 1-bosqich: yo‘nalish turi
        await message.answer("🗺 Buyurtma turini tanlang:", reply_markup=scope_keyboard())

    # 📥 Buyurtma oqimi (bosqichma-bosqich)
    @dp.message()
    async def collect_order(message: types.Message):
        uid = message.from_user.id
        if uid not in drafts:
            return
        d = drafts[uid]
        txt = (message.text or "").strip()

        # 1️⃣ Yo‘nalish turi
        if d["stage"] == "scope":
            if txt == LOCAL_SCOPE:
                d["scope"] = "local"
                d["stage"] = "vehicle"
                await message.answer("🚚 Qanday mashina kerak?", reply_markup=vehicle_keyboard())
                return
            elif txt == INTERCITY_SCOPE:
                d["scope"] = "intercity"
                d["stage"] = "region"
                await message.answer("🌍 Qaysi viloyatga yuboriladi?", reply_markup=region_keyboard())
                return
            else:
                await message.answer("❗️ Tugmalardan tanlang", reply_markup=scope_keyboard())
                return

        # 2️⃣ Viloyat (faqat intercity uchun)
        if d["stage"] == "region":
            if txt not in REGIONS:
                await message.answer("❗️ Ro‘yxatdan viloyat tanlang", reply_markup=region_keyboard())
                return
            d["to"] = txt
            d["from"] = "Qo‘qon"
            d["stage"] = "vehicle"
            await message.answer("🚚 Qanday mashina kerak?", reply_markup=vehicle_keyboard())
            return

        # 3️⃣ Mashina
        if d["stage"] == "vehicle":
            d["vehicle"] = txt
            if d.get("scope") == "local":
                d["stage"] = "from"
                await message.answer("📍 Yuk qayerdan olinadi?", reply_markup=pickup_keyboard())
            else:
                # Intercity: from = Qo‘qon (oldin qo‘ydik)
                d["stage"] = "when"
                await message.answer("🕒 Qaysi vaqtda kerak?", reply_markup=when_keyboard())
            return

        # 4️⃣ Qayerdan (faqat local)
        if d["stage"] == "from":
            d["from"] = txt
            d["stage"] = "to"
            await message.answer("📦 Yuk qayerga yetkaziladi?")
            return

        # 5️⃣ Qayerga (faqat local)
        if d["stage"] == "to":
            d["to"] = txt
            d["stage"] = "when"
            await message.answer("🕒 Qaysi vaqtda kerak?", reply_markup=when_keyboard())
            return

        # 6️⃣ Vaqt (Hozir / HH:MM)
        if d["stage"] == "when":
            if txt == HOZIR:
                d["when"] = datetime.now(config.TZ).strftime("%H:%M")
            elif txt == BOSHQA:
                await message.answer("⏰ Vaqtni `HH:MM` formatda yozing (masalan: 19:30):")
                return
            else:
                try:
                    datetime.strptime(txt, "%H:%M")
                    d["when"] = txt
                except Exception:
                    await message.answer("❗️ Format noto‘g‘ri. Masalan: 19:30")
                    return

            # ✅ Vaqt tanlangach — previewni chiqaramiz (reply keyboardni yopamiz)
            await message.answer(" ", reply_markup=ReplyKeyboardRemove())
            await send_order_preview(message, d)
            return

        # Noma'lum bosqich
        await message.answer("❗️ Iltimos, buyurtma oqimini tugmalardan foydalanib davom ettiring.")

    # ✅ Mijoz buyurtmani tasdiqlaydi
    @dp.callback_query(F.data.startswith("confirm_"))
    async def confirm_cb(callback: types.CallbackQuery):
        try:
            cust_id = int(callback.data.split("_")[1])
        except Exception:
            return await callback.answer("Xato ID.", show_alert=True)

        if callback.from_user.id != cust_id:
            return await callback.answer("Ruxsat yo‘q.", show_alert=True)

        order = drafts.pop(cust_id, None)
        if not order:
            return await callback.answer("Buyurtma topilmadi.", show_alert=True)

        # Guruhga yuboriladigan matn
        if order.get("scope") == "intercity":
            route_type = f"Qo‘qon → {order['to']}"
        else:
            route_type = f"{order['from']} → {order['to']}"

        text = (
            f"📦 Yangi buyurtma!\n"
            f"🚚 Mashina: {order['vehicle']}\n"
            f"🧭 Yo‘nalish: {route_type}\n"
            f"🕒 Vaqt: {order['when']}\n\n"
            f"👤 Mijoz buyurtmani tasdiqladi ✅"
        )
        ikb_group = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❗️ Qabul qilish", callback_data=f"accept_{cust_id}")]
        ])
        msg = await callback.bot.send_message(config.DRIVERS_CHAT_ID, text, reply_markup=ikb_group)

        # Holatni saqlash
        orders[cust_id] = {
            **order,
            "status": "open",
            "msg_id": msg.message_id,
            "driver_id": None
        }

        await callback.message.answer("✅ Buyurtmangiz haydovchilarga yuborildi.", reply_markup=order_keyboard())
        await callback.answer("Tasdiqlandi.")

    # ❌ Mijoz buyurtmani bekor qiladi (previewdan)
    @dp.callback_query(F.data.startswith("cancelcust_"))
    async def cancel_cust_cb(callback: types.CallbackQuery):
        try:
            cust_id = int(callback.data.split("_")[1])
        except Exception:
            return await callback.answer("Xato ID.", show_alert=True)

        if callback.from_user.id != cust_id:
            return await callback.answer("Faqat o‘zingiz bekor qila olasiz.", show_alert=True)

        orders.pop(cust_id, None)
        drafts.pop(cust_id, None)
        await callback.message.answer("❌ Buyurtmangiz bekor qilindi.", reply_markup=order_keyboard())
        await callback.answer("Bekor qilindi.")

    # ❗️ Haydovchi buyurtmani qabul qiladi
    @dp.callback_query(F.data.startswith("accept_"))
    async def accept_cb(callback: types.CallbackQuery):
        try:
            cust_id = int(callback.data.split("_")[1])
        except Exception:
            return await callback.answer("Xato ID.", show_alert=True)

        order = orders.get(cust_id)
        if not order or order["status"] != "open":
            return await callback.answer("Buyurtma yopilgan yoki mavjud emas.", show_alert=True)

        order["status"] = "accepted"
        order["driver_id"] = callback.from_user.id

        # Haydovchiga yuboriladigan matn
        txt_drv = (
            f"✅ Buyurtma sizga biriktirildi\n"
            f"➡️ {order['from']} → {order['to']}\n"
            f"🕒 {order['when']}"
        )
        ikb_drv = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"canceldrv_{cust_id}")]
        ])
        # Haydovchi DM’iga
        try:
            await callback.bot.send_message(callback.from_user.id, txt_drv, reply_markup=ikb_drv)
        except Exception:
            pass

        # Mijozga xabar
        try:
            await callback.bot.send_message(cust_id, "🚖 Buyurtmangiz haydovchi tomonidan qabul qilindi.")
        except Exception:
            pass

        # Guruh xabarini yangilash
        try:
            await callback.bot.edit_message_text(
                chat_id=config.DRIVERS_CHAT_ID,
                message_id=order["msg_id"],
                text=f"{txt_drv}\n\n✅ Haydovchi qabul qildi"
            )
        except Exception:
            pass

        await callback.answer("Qabul qilindi.")

    # ❌ Haydovchi bekor qiladi (buyurtmani bo‘shatish)
    @dp.callback_query(F.data.startswith("canceldrv_"))
    async def cancel_drv_cb(callback: types.CallbackQuery):
        try:
            cust_id = int(callback.data.split("_")[1])
        except Exception:
            return await callback.answer("Xato ID.", show_alert=True)

        order = orders.get(cust_id)
        if not order or order.get("driver_id") != callback.from_user.id:
            return await callback.answer("Faqat siz bekor qila olasiz.", show_alert=True)

        # Buyurtmani yana ochamiz
        order["status"] = "open"
        order["driver_id"] = None

        # Mijozga xabar
        try:
            await callback.bot.send_message(cust_id, "❌ Haydovchi buyurtmani bekor qildi.")
        except Exception:
            pass

        # Guruhda qayta ochib berish
        ikb_group = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❗️ Qabul qilish", callback_data=f"accept_{cust_id}")]
        ])
        try:
            await callback.bot.edit_message_text(
                chat_id=config.DRIVERS_CHAT_ID,
                message_id=order["msg_id"],
                text=f"📦 Buyurtma yana ochiq!\n➡️ {order['from']} → {order['to']}\n🕒 {order['when']}",
                reply_markup=ikb_group
            )
        except Exception:
            pass

        await callback.answer("Bekor qilindi.")

# --- Yordamchi: mijozga preview (tasdiqlash oynasi) ko‘rsatish
async def send_order_preview(message: types.Message, d: dict):
    uid = message.from_user.id

    # Yo‘nalish matni
    if d.get("scope") == "intercity":
        route_type = f"Qo‘qon → {d['to']}"
    else:
        route_type = f"{d['from']} → {d['to']}"

    text = (
        f"📝 Buyurtma tafsilotlari:\n"
        f"🚚 Mashina: {d['vehicle']}\n"
        f"🧭 Yo‘nalish: {route_type}\n"
        f"🕒 Vaqt: {d['when']}\n\n"
        "Hammasi to‘g‘rimi? Tasdiqlash uchun tugmani bosing 👇"
    )

    # 🔘 Tasdiqlash / Bekor qilish tugmalari
    ikb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Mijoz buyurtmani tasdiqlash", callback_data=f"confirm_{uid}")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"cancelcust_{uid}")]
    ])

    await message.answer(text, reply_markup=ikb)
    d["stage"] = "confirm"
