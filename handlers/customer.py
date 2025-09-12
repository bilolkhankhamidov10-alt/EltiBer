from aiogram import types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from keyboards import (
    order_keyboard, vehicle_keyboard, pickup_keyboard, when_keyboard,
    scope_keyboard, region_keyboard,
    HOZIR, BOSHQA, LOCAL_SCOPE, INTERCITY_SCOPE, REGIONS, BACK
)
from datetime import datetime
import config

# Xotira
drafts = {}   # {customer_id: {...}}
orders = {}   # {customer_id: {...}}

def register_handlers(dp):

    # 🚖 Buyurtma boshlash
    @dp.message(F.text == "🚖 Buyurtma berish")
    async def new_order(message: types.Message):
        uid = message.from_user.id
        drafts[uid] = {"stage": "scope"}
        await message.answer("🗺 Buyurtma turini tanlang:", reply_markup=scope_keyboard())

    # 📥 Buyurtma oqimi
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

        # 2️⃣ Viloyat (intercity)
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
                d["stage"] = "when"
                await message.answer("🕒 Qaysi vaqtda kerak?", reply_markup=when_keyboard())
            return

        # 4️⃣ From (local)
        if d["stage"] == "from":
            d["from"] = txt
            d["stage"] = "to"
            await message.answer("📦 Yuk qayerga yetkaziladi?")
            return

        # 5️⃣ To (local)
        if d["stage"] == "to":
            d["to"] = txt
            d["stage"] = "when"
            await message.answer("🕒 Qaysi vaqtda kerak?", reply_markup=when_keyboard())
            return

        # 6️⃣ Vaqt
        if d["stage"] == "when":
            if txt == HOZIR:
                d["when"] = datetime.now(config.TZ).strftime("%H:%M")
            elif txt == BOSHQA:
                await message.answer("⏰ Vaqtni `HH:MM` formatda yozing:")
                return
            else:
                try:
                    datetime.strptime(txt, "%H:%M")
                    d["when"] = txt
                except:
                    await message.answer("❗️ Format noto‘g‘ri. Masalan: 19:30")
                    return
            await confirm_order(message, d)

    # --- Yordamchi funksiya ---
    async def confirm_order(message: types.Message, d: dict):
        uid = message.from_user.id
        if d.get("scope") == "intercity":
            route_type = f"Qo‘qon → {d['to']}"
        else:
            route_type = f"{d['from']} → {d['to']}"

        text = (
            f"📝 Buyurtma tafsilotlari:\n"
            f"🚚 Mashina: {d['vehicle']}\n"
            f"🧭 Yo‘nalish: {route_type}\n"
            f"🕒 Vaqt: {d['when']}\n\n"
            "Agar hammasi to‘g‘ri bo‘lsa, quyidagi tugmadan tasdiqlang 👇"
        )

        ikb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Buyurtmani tasdiqlash", callback_data=f"confirm_{uid}")],
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"cancelcust_{uid}")]
        ])

        await message.answer(text, reply_markup=ikb)
        d["stage"] = "confirm"

    # ✅ Mijoz tasdiqlashi
    @dp.callback_query(F.data.startswith("confirm_"))
    async def confirm_cb(callback: types.CallbackQuery):
        cust_id = int(callback.data.split("_")[1])
        if callback.from_user.id != cust_id:
            return await callback.answer("Bu sizning buyurtmangiz emas.", show_alert=True)

        order = drafts.pop(cust_id, None)
        if not order:
            return await callback.answer("Buyurtma topilmadi.", show_alert=True)

        if order.get("scope") == "intercity":
            route_type = f"Qo‘qon → {order['to']}"
        else:
            route_type = f"{order['from']} → {order['to']}"

        text = (
            f"📦 Yangi buyurtma!\n"
            f"🚚 Mashina: {order['vehicle']}\n"
            f"🧭 Yo‘nalish: {route_type}\n"
            f"🕒 Vaqt: {order['when']}\n\n"
            "👤 Mijoz buyurtmani tasdiqladi ✅"
        )

        ikb_group = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❗️ Qabul qilish", callback_data=f"accept_{cust_id}")]
        ])

        msg = await callback.bot.send_message(config.DRIVERS_CHAT_ID, text, reply_markup=ikb_group)
        orders[cust_id] = {**order, "status": "open", "msg_id": msg.message_id, "driver_id": None}

        await callback.message.answer("✅ Buyurtmangiz haydovchilarga yuborildi.", reply_markup=order_keyboard())
        await callback.answer("Tasdiqlandi ✅")

    # ❌ Mijoz bekor qilishi
    @dp.callback_query(F.data.startswith("cancelcust_"))
    async def cancel_cust_cb(callback: types.CallbackQuery):
        cust_id = int(callback.data.split("_")[1])
        if callback.from_user.id != cust_id:
            return await callback.answer("Faqat o‘zingiz bekor qila olasiz.", show_alert=True)
        orders.pop(cust_id, None)
        drafts.pop(cust_id, None)
        await callback.message.answer("❌ Buyurtmangiz bekor qilindi.", reply_markup=order_keyboard())
        await callback.answer("Bekor qilindi.")

    # ❗️ Haydovchi qabul qilishi
    @dp.callback_query(F.data.startswith("accept_"))
    async def accept_cb(callback: types.CallbackQuery):
        cust_id = int(callback.data.split("_")[1])
        order = orders.get(cust_id)
        if not order or order["status"] != "open":
            return await callback.answer("Buyurtma yopilgan.", show_alert=True)

        order["status"] = "accepted"
        order["driver_id"] = callback.from_user.id

        txt_drv = (
            f"✅ Buyurtma sizga biriktirildi\n"
            f"➡️ {order['from']} → {order['to']}\n"
            f"🕒 {order['when']}"
        )
        ikb_drv = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Yakunlash", callback_data=f"complete_{cust_id}")],
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"canceldrv_{cust_id}")]
        ])
        await callback.bot.send_message(callback.from_user.id, txt_drv, reply_markup=ikb_drv)
        await callback.bot.send_message(cust_id, "🚖 Buyurtmangiz haydovchi tomonidan qabul qilindi.")

        try:
            await callback.bot.edit_message_text(
                chat_id=config.DRIVERS_CHAT_ID,
                message_id=order["msg_id"],
                text=f"{txt_drv}\n\n✅ Haydovchi qabul qildi"
            )
        except:
            pass
        await callback.answer("Qabul qilindi.")

    # ✅ Haydovchi yakunlashi
    @dp.callback_query(F.data.startswith("complete_"))
    async def complete_cb(callback: types.CallbackQuery):
        cust_id = int(callback.data.split("_")[1])
        order = orders.get(cust_id)
        if not order or order["driver_id"] != callback.from_user.id:
            return await callback.answer("Faqat siz yakunlashingiz mumkin.", show_alert=True)

        order["status"] = "completed"
        ikb_rate = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"⭐️ {i}", callback_data=f"rate_{cust_id}_{i}") for i in range(1, 6)]
        ])
        await callback.bot.send_message(cust_id, "✅ Buyurtmangiz yakunlandi.\nIltimos, baholang:", reply_markup=ikb_rate)

        try:
            await callback.bot.edit_message_text(
                chat_id=config.DRIVERS_CHAT_ID,
                message_id=order["msg_id"],
                text=f"📦 Buyurtma yakunlandi!\n➡️ {order['from']} → {order['to']}\n🕒 {order['when']}\n👨‍✈️ Haydovchi: {callback.from_user.full_name}"
            )
        except:
            pass
        await callback.answer("Yakunlandi ✅")

    # ⭐️ Mijoz baholashi
    @dp.callback_query(F.data.startswith("rate_"))
    async def rate_cb(callback: types.CallbackQuery):
        _, cust_id, rating = callback.data.split("_")
        cust_id, rating = int(cust_id), int(rating)
        order = orders.get(cust_id)
        if not order or callback.from_user.id != cust_id:
            return await callback.answer("Faqat mijoz baho bera oladi.", show_alert=True)

        order["rating"] = rating
        await callback.message.edit_text(f"⭐️ Siz {rating} ball berdingiz. Rahmat!")

        txt = (
            f"📊 <b>Yangi baho!</b>\n"
            f"👤 Mijoz: <code>{cust_id}</code>\n"
            f"👨‍✈️ Haydovchi: <code>{order.get('driver_id')}</code>\n"
            f"➡️ {order['from']} → {order['to']}\n"
            f"🕒 {order['when']}\n"
            f"⭐️ Baho: <b>{rating}</b> / 5"
        )
        try:
            await callback.bot.send_message(config.RATINGS_CHAT_ID, txt, parse_mode="HTML")
        except Exception as e:
            print(f"❌ Baholar guruhiga yuborilmadi: {e}")

        await callback.answer("Baholadingiz ✅")

    # ◀️ Ortga tugmasi
    @dp.message(F.text == BACK)
    async def back_btn(message: types.Message):
        uid = message.from_user.id
        if uid not in drafts:
            return await message.answer("🏠 Asosiy menyu", reply_markup=order_keyboard())

        d = drafts[uid]
        stage = d["stage"]

        if stage == "vehicle":
            d["stage"] = "scope"
            await message.answer("🗺 Buyurtma turini tanlang:", reply_markup=scope_keyboard())
        elif stage == "from":
            d["stage"] = "vehicle"
            await message.answer("🚚 Qanday mashina kerak?", reply_markup=vehicle_keyboard())
        elif stage == "to":
            d["stage"] = "from"
            await message.answer("📍 Yuk qayerdan olinadi?", reply_markup=pickup_keyboard())
        elif stage == "when":
            if d.get("scope") == "local":
                d["stage"] = "to"
                await message.answer("📦 Yuk qayerga yetkaziladi?")
            else:
                d["stage"] = "vehicle"
                await message.answer("🚚 Qanday mashina kerak?", reply_markup=vehicle_keyboard())
        elif stage == "region":
            d["stage"] = "scope"
            await message.answer("🗺 Buyurtma turini tanlang:", reply_markup=scope_keyboard())
        else:
            drafts.pop(uid, None)
            await message.answer("🏠 Asosiy menyu", reply_markup=order_keyboard())
