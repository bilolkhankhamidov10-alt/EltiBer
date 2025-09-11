from aiogram import types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from keyboards import order_keyboard, vehicle_keyboard, pickup_keyboard, when_keyboard, HOZIR, BOSHQA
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
        drafts[uid] = {"stage": "vehicle"}
        await message.answer("🚚 Qanday mashina kerak?", reply_markup=vehicle_keyboard())

    # Buyurtma oqimi (bosqichma-bosqich)
    @dp.message()
    async def collect_order(message: types.Message):
        uid = message.from_user.id
        if uid not in drafts: return
        d = drafts[uid]
        txt = (message.text or "").strip()

        if d["stage"] == "vehicle":
            d["vehicle"] = txt
            d["stage"] = "from"
            await message.answer("📍 Yuk qayerdan olinadi?", reply_markup=pickup_keyboard())
            return

        if d["stage"] == "from":
            d["from"] = txt
            d["stage"] = "to"
            await message.answer("📦 Yuk qayerga yetkaziladi?")
            return

        if d["stage"] == "to":
            d["to"] = txt
            d["stage"] = "when"
            await message.answer("🕒 Qaysi vaqtda kerak?", reply_markup=when_keyboard())
            return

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

    # ✅ Mijoz buyurtmani tasdiqlash tugmasi
    @dp.callback_query(F.data.startswith("confirm_"))
    async def confirm_cb(callback: types.CallbackQuery):
        cust_id = int(callback.data.split("_")[1])
        if callback.from_user.id != cust_id:
            return await callback.answer("Ruxsat yo‘q.", show_alert=True)

        order = drafts.pop(cust_id, None)
        if not order:
            return await callback.answer("Buyurtma topilmadi.", show_alert=True)

        # Guruhga yuborish
        text = (
            f"📦 Yangi buyurtma!\n"
            f"🚚 Mashina: {order['vehicle']}\n"
            f"➡️ {order['from']} → {order['to']}\n"
            f"🕒 Vaqt: {order['when']}\n\n"
            f"👤 Mijoz buyurtmani tasdiqladi ✅"
        )
        ikb_group = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❗️ Qabul qilish", callback_data=f"accept_{cust_id}")]
        ])
        msg = await callback.bot.send_message(config.DRIVERS_CHAT_ID, text, reply_markup=ikb_group)
        orders[cust_id] = {**order, "status": "open", "msg_id": msg.message_id, "driver_id": None}

        await callback.message.answer("✅ Buyurtmangiz haydovchilarga yuborildi.", reply_markup=order_keyboard())
        await callback.answer("Tasdiqlandi.")

    # ❌ Mijoz buyurtmani bekor qilishi
    @dp.callback_query(F.data.startswith("cancelcust_"))
    async def cancel_cust_cb(callback: types.CallbackQuery):
        cust_id = int(callback.data.split("_")[1])
        if callback.from_user.id != cust_id:
            return await callback.answer("Faqat o‘zingiz bekor qila olasiz.", show_alert=True)

        orders.pop(cust_id, None)
        drafts.pop(cust_id, None)
        await callback.message.answer("❌ Buyurtmangiz bekor qilindi.", reply_markup=order_keyboard())
        await callback.answer("Bekor qilindi.")

    # ❗️ Haydovchi buyurtmani qabul qilishi
    @dp.callback_query(F.data.startswith("accept_"))
    async def accept_cb(callback: types.CallbackQuery):
        cust_id = int(callback.data.split("_")[1])
        order = orders.get(cust_id)
        if not order or order["status"] != "open":
            return await callback.answer("Buyurtma yopilgan.", show_alert=True)

        order["status"] = "accepted"
        order["driver_id"] = callback.from_user.id

        # Haydovchiga
        txt_drv = (
            f"✅ Buyurtma sizga biriktirildi\n"
            f"➡️ {order['from']} → {order['to']}\n"
            f"🕒 {order['when']}"
        )
        ikb_drv = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"canceldrv_{cust_id}")]
        ])
        await callback.bot.send_message(callback.from_user.id, txt_drv, reply_markup=ikb_drv)

        # Mijozga
        await callback.bot.send_message(cust_id, "🚖 Buyurtmangiz haydovchi tomonidan qabul qilindi.")

        # Guruhni yangilash
        try:
            await callback.bot.edit_message_text(
                chat_id=config.DRIVERS_CHAT_ID,
                message_id=order["msg_id"],
                text=f"{txt_drv}\n\n✅ Haydovchi qabul qildi"
            )
        except:
            pass
        await callback.answer("Qabul qilindi.")

    # ❌ Haydovchi bekor qilishi
    @dp.callback_query(F.data.startswith("canceldrv_"))
    async def cancel_drv_cb(callback: types.CallbackQuery):
        cust_id = int(callback.data.split("_")[1])
        order = orders.get(cust_id)
        if not order or order["driver_id"] != callback.from_user.id:
            return await callback.answer("Faqat siz bekor qila olasiz.", show_alert=True)

        order["status"] = "open"
        order["driver_id"] = None

        # Mijozga xabar
        await callback.bot.send_message(cust_id, "❌ Haydovchi buyurtmani bekor qildi.")

        # Guruhni qayta ochish
        ikb_group = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❗️ Qabul qilish", callback_data=f"accept_{cust_id}")]
        ])
        await callback.bot.edit_message_text(
            chat_id=config.DRIVERS_CHAT_ID,
            message_id=order["msg_id"],
            text=f"📦 Buyurtma yana ochiq!\n➡️ {order['from']} → {order['to']}\n🕒 {order['when']}",
            reply_markup=ikb_group
        )
        await callback.answer("Bekor qilindi.")

# --- Yordamchi ---
async def confirm_order(message: types.Message, d: dict):
    uid = message.from_user.id
    text = (
        f"📝 Buyurtma tafsilotlari:\n"
        f"🚚 Mashina: {d['vehicle']}\n"
        f"➡️ {d['from']} → {d['to']}\n"
        f"🕒 Vaqt: {d['when']}\n\n"
        "Agar hammasi to‘g‘ri bo‘lsa, pastdagi tugmani bosing 👇"
    )
    ikb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Mijoz buyurtmani tasdiqlash", callback_data=f"confirm_{uid}")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"cancelcust_{uid}")]
    ])
    await message.answer(text, reply_markup=ikb)
    d["stage"] = "confirm"
