from aiogram import Router, F, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from datetime import datetime, timedelta
from config import (
    DRIVER_BTN, ESLATMA_IMAGE_PATH, ADMIN_IDS, FREE_TRIAL_ENABLED, FREE_TRIAL_DAYS,
    DRIVERS_CHAT_ID, TZ, CONTACT_TG
)
from keyboards import keyboard_with_back_cancel, share_phone_keyboard, contact_keyboard, when_keyboard
from common import driver_onboarding, user_profiles, phone_display, pending_invites, trial_members, subscriptions, orders, schedule_driver_reminders, cancel_driver_reminders, group_post_text
from database import save_users_to_disk
from config import RATINGS_CHAT_ID, DRIVERS_CHAT_ID, CANCEL, BACK
from config import SUBSCRIPTION_PRICE, CARD_NUMBER, CARD_HOLDER
from aiogram.types import FSInputFile

# CopyTextButton fallback
try:
    from aiogram.types import CopyTextButton
    SUPPORTS_COPY_TEXT = True
except Exception:
    SUPPORTS_COPY_TEXT = False

router = Router(name="driver_onboarding")

@router.message(F.text == DRIVER_BTN)
async def haydovchi_bolish(message: types.Message):
    uid = message.from_user.id
    driver_onboarding.pop(uid, None)
    # eslatma rasmi:
    try:
        await message.answer_photo(
            photo=FSInputFile(ESLATMA_IMAGE_PATH),
            caption="🔔 <b>ESLATMA</b>",
            parse_mode="HTML"
        )
    except Exception:
        pass

    req_text = (
        "👨‍✈️ <b>Haydovchi uchun minimal talablar</b>\n"
        "1) Faol <b>oylik obuna</b> bo‘lishi shart.\n"
        "2) Soz avtomobil (Labo/Damas/Porter/…) va amal qiluvchi guvohnoma.\n"
        "3) Telegram/telefon doimo onlayn; xushmuomala va vaqtga rioya.\n\n"
        "📦 <b>Ish tartibi</b>\n"
        "1) Buyurtma guruhdan “Qabul qilish” orqali olinadi; <b>narx/vaqt/manzil</b> — haydovchi ↔ mijoz o‘rtasida <b>bevosita</b> kelishiladi.\n"
        "2) <b>EltiBer ma’muriyati</b> narx, to‘lov va yetkazish jarayoniga <b>aralashmaydi</b> va <b>javobgar emas</b>.\n"
        "3) Borolmasangiz — darhol mijozga xabar bering va bekor qiling.\n\n"
    )
    ikb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Shartlarga roziman", callback_data="driver_agree")]
    ])
    await message.answer(req_text, parse_mode="HTML", reply_markup=ikb)

@router.callback_query(F.data == "driver_agree")
async def driver_agree_cb(callback: types.CallbackQuery):
    uid = callback.from_user.id
    driver_onboarding[uid] = {"stage": "name", "name": None, "car_make": None, "car_plate": None, "phone": None}
    await callback.message.answer("✍️ Iltimos, <b>Ism Familiya</b>ingizni yuboring:", parse_mode="HTML", reply_markup=keyboard_with_back_cancel([], show_back=True))
    await callback.answer()

@router.message(F.text)
async def onboarding_text(message: types.Message):
    uid = message.from_user.id
    if uid not in driver_onboarding:
        return
    st = driver_onboarding[uid].get("stage")
    txt = (message.text or "").strip()

    if st == "name":
        driver_onboarding[uid]["name"] = txt
        driver_onboarding[uid]["stage"] = "car_make"
        await message.answer("🚗 Avtomobil <b>markasi</b>ni yozing (masalan: Damas / Porter / Isuzu):", parse_mode="HTML", reply_markup=keyboard_with_back_cancel([], show_back=True))
        return

    if st == "car_make":
        driver_onboarding[uid]["car_make"] = txt
        driver_onboarding[uid]["stage"] = "car_plate"
        await message.answer("🔢 Avtomobil <b>davlat raqami</b>ni yozing (masalan: 01A123BC):", parse_mode="HTML", reply_markup=keyboard_with_back_cancel([], show_back=True))
        return

    if st == "car_plate":
        driver_onboarding[uid]["car_plate"] = txt
        driver_onboarding[uid]["stage"] = "phone"
        prof_phone = user_profiles.get(uid, {}).get("phone")
        hint = f"\n\nBizdagi saqlangan raqam: <b>{phone_display(prof_phone)}</b>" if prof_phone else ""
        await message.answer(
            "📞 Kontakt raqamingizni yuboring.\nRaqamni yozishingiz yoki pastdagi tugma orqali ulashishingiz mumkin." + hint,
            parse_mode="HTML",
            reply_markup=share_phone_keyboard()
        )
        return

    if st == "phone":
        phone = txt
        driver_onboarding[uid]["phone"] = phone if phone.startswith("+") else f"+{phone}"
        await after_phone_collected(uid, message)
        return

@router.message(F.text == BACK)
async def back_flow(message: types.Message):
    uid = message.from_user.id
    if uid not in driver_onboarding:
        return
    st = driver_onboarding[uid].get("stage")
    if st == "name":
        driver_onboarding.pop(uid, None)
        from keyboards import order_keyboard
        await message.answer("Asosiy menyu", reply_markup=order_keyboard()); return
    if st == "car_make":
        driver_onboarding[uid]["stage"] = "name"
        await message.answer("✍️ Iltimos, <b>Ism Familiya</b>ingizni yuboring:", parse_mode="HTML", reply_markup=keyboard_with_back_cancel([], show_back=True)); return
    if st == "car_plate":
        driver_onboarding[uid]["stage"] = "car_make"
        await message.answer("🚗 Avtomobil <b>markasi</b>ni yozing:", parse_mode="HTML", reply_markup=keyboard_with_back_cancel([], show_back=True)); return
    if st == "phone":
        driver_onboarding[uid]["stage"] = "car_plate"
        await message.answer("🔢 Avtomobil <b>davlat raqami</b>ni yozing:", parse_mode="HTML", reply_markup=keyboard_with_back_cancel([], show_back=True)); return

# === Trial flow ===
async def _send_trial_invite(bot, uid: int):
    from config import FREE_TRIAL_DAYS
    try:
        expires_at = datetime.now(TZ) + timedelta(days=FREE_TRIAL_DAYS)
        invite = await bot.create_chat_invite_link(
            chat_id=DRIVERS_CHAT_ID,
            name=f"trial-{uid}",
            member_limit=1,
            expire_date=int(expires_at.timestamp())
        )
        invite_link = invite.invite_link
    except Exception as e:
        for admin in ADMIN_IDS:
            try:
                await bot.send_message(admin, f"❌ Trial silka yaratilmadi (user {uid}): {e}")
            except Exception:
                pass
        try:
            await bot.send_message(uid, "❌ Kechirasiz, hozircha trial havola yaratilmayapti. Iltimos, admin bilan bog‘laning.")
        except Exception:
            pass
        return

    trial_members[uid] = {"expires_at": expires_at}
    ikb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👥 Haydovchilar guruhiga qo‘shilish (7 kun bepul)", url=invite_link)]
    ])
    try:
        dm = await bot.send_message(
            chat_id=uid,
            text=(
                f"🎁 <b>7 kunlik bepul sinov</b> faollashtirildi!\n\n"
                f"⏳ Amal qilish muddati: <b>{expires_at.strftime('%Y-%m-%d %H:%M')}</b> gacha.\n"
                "Quyidagi tugma orqali guruhga qo‘shiling. Sinov tugaganda agar obuna bo‘lmasangiz, guruhdan chiqarib qo‘yiladi."
            ),
            parse_mode="HTML",
            reply_markup=ikb,
            disable_web_page_preview=True
        )
        pending_invites[uid] = {"msg_id": dm.message_id, "link": invite_link}
    except Exception:
        pass

async def trial_watcher(bot):
    import asyncio
    from config import CARD_NUMBER, CARD_HOLDER, SUBSCRIPTION_PRICE
    while True:
        try:
            now = datetime.now(TZ)
            for uid, info in list(trial_members.items()):
                if subscriptions.get(uid, {}).get("active"):
                    trial_members.pop(uid, None)
                    continue
                exp = info.get("expires_at")
                if exp and now >= exp:
                    try:
                        await bot.ban_chat_member(DRIVERS_CHAT_ID, uid)
                        await bot.unban_chat_member(DRIVERS_CHAT_ID, uid)
                    except Exception:
                        pass

                    price_txt = f"{SUBSCRIPTION_PRICE:,}".replace(",", " ")
                    pay_text = (
                        "⛔️ <b>7 kunlik bepul sinov muddati tugadi.</b>\n\n"
                        f"💳 <b>Obuna to‘lovi:</b> <code>{price_txt} so‘m</code> (1 oy)\n"
                        f"🧾 <b>Karta:</b> <code>{CARD_NUMBER}</code>\n"
                        f"👤 Karta egasi: <b>{CARD_HOLDER}</b>\n\n"
                        "✅ To‘lovni amalga oshirgach, <b>chek rasm</b>ini yuboring.\n"
                        "Tasdiqlangach, sizga <b>Haydovchilar guruhi</b>ga qayta qo‘shilish havolasini yuboramiz."
                    )
                    if SUPPORTS_COPY_TEXT:
                        ikb = InlineKeyboardMarkup(inline_keyboard=[
                            [InlineKeyboardButton(text="📋 Karta raqamini nusxalash", copy_text=CopyTextButton(text=CARD_NUMBER))],
                            [InlineKeyboardButton(text="📤 Chekni yuborish", callback_data="send_check")]
                        ])
                    else:
                        ikb = InlineKeyboardMarkup(inline_keyboard=[
                            [InlineKeyboardButton(text="📤 Chekni yuborish", callback_data="send_check")]
                        ])
                    driver_onboarding[uid] = driver_onboarding.get(uid, {})
                    driver_onboarding[uid]["stage"] = "wait_check"
                    try:
                        await bot.send_message(uid, pay_text, parse_mode="HTML", reply_markup=ikb)
                    except Exception:
                        pass
                    trial_members.pop(uid, None)
        except Exception:
            pass
        await asyncio.sleep(3600)

async def after_phone_collected(uid: int, message: types.Message):
    data = driver_onboarding.get(uid, {})
    name = data.get("name", "—")
    car_make = data.get("car_make", "—")
    car_plate = data.get("car_plate", "—")
    phone = data.get("phone", "—")

    if uid in user_profiles:
        user_profiles[uid]["phone"] = phone if phone and phone != "—" else user_profiles[uid].get("phone")
        user_profiles[uid]["name"] = user_profiles[uid].get("name") or name
    else:
        user_profiles[uid] = {"name": name, "phone": phone}
    await save_users_to_disk(user_profiles)

    if FREE_TRIAL_ENABLED and not subscriptions.get(uid, {}).get("active"):
        try:
            await message.answer(
                "🎁 Siz uchun <b>7 kunlik bepul sinov</b> ishga tushiriladi.\n"
                "Bir zumda havolani yuboraman...",
                parse_mode="HTML"
            )
        except Exception:
            pass
        await _send_trial_invite(message.bot, uid)
        driver_onboarding.pop(uid, None)
        return

    price_txt = f"{SUBSCRIPTION_PRICE:,}".replace(",", " ")
    pay_text = (
        f"💳 <b>Obuna to‘lovi:</b> <code>{price_txt} so‘m</code> (1 oy)\n"
        f"🧾 <b>Karta:</b> <code>{CARD_NUMBER}</code>\n"
        f"👤 Karta egasi: <b>{CARD_HOLDER}</b>\n\n"
        f"✅ To‘lovni amalga oshirgach, <b>chek rasm</b>ini yuboring (screenshot ham bo‘ladi).\n"
        f"⚠️ <b>Ogohlantirish:</b> soxtalashtirilgan chek yuborgan shaxsga "
        f"<b>jinoyiy javobgarlik</b> qo‘llanilishi mumkin."
    )
    if SUPPORTS_COPY_TEXT:
        ikb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📋 Karta raqamini nusxalash", copy_text=CopyTextButton(text=CARD_NUMBER))],
            [InlineKeyboardButton(text="📤 Chekni yuborish", callback_data="send_check")]
        ])
    else:
        ikb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📤 Chekni yuborish", callback_data="send_check")]
        ])

    await message.answer(
        "Ma’lumotlaringiz qabul qilindi ✅\n\n"
        f"👤 <b>F.I.Sh:</b> {name}\n"
        f"🚗 <b>Avtomobil:</b> {car_make}\n"
        f"🔢 <b>Raqam:</b> {car_plate}\n"
        f"📞 <b>Telefon:</b> {phone_display(user_profiles.get(uid, {}).get('phone', phone))}",
        parse_mode="HTML"
    )
    await message.answer(pay_text, parse_mode="HTML", reply_markup=ikb)
    driver_onboarding[uid]["stage"] = "wait_check"

# === Accept / Complete / Cancel (driver & customer & admin) ===
@router.callback_query(F.data.startswith("accept_"))
async def accept_order(callback: types.CallbackQuery):
    from keyboards import contact_keyboard, order_keyboard
    try:
        customer_id = int(callback.data.split("_")[1])
    except Exception:
        await callback.answer("Xato ID.", show_alert=True); return

    order = orders.get(customer_id); customer = user_profiles.get(customer_id)
    if not order or not customer:
        await callback.answer("Bu buyurtma topilmadi yoki allaqachon yakunlangan.", show_alert=True); return
    if order.get("status") != "open":
        await callback.answer("Bu buyurtma allaqachon qabul qilingan yoki yakunlangan.", show_alert=True); return

    driver_id = callback.from_user.id
    driver = user_profiles.get(driver_id)
    if not driver or not driver.get("phone"):
        await callback.message.bot.send_message(driver_id, "ℹ️ Buyurtmani qabul qilishdan oldin telefon raqamingizni yuboring.", reply_markup=contact_keyboard())
        await callback.answer("Avval telefon raqamingizni yuboring.", show_alert=True); return

    order["status"] = "accepted"; order["driver_id"] = driver_id
    customer_name, customer_phone = customer.get("name", "Noma'lum"), customer.get("phone", "—")
    driver_name, driver_phone     = driver.get("name", callback.from_user.full_name), driver.get("phone", "—")

    txt_drv = (
        f"✅ Buyurtma sizga biriktirildi\n\n"
        f"👤 Mijoz: {customer_name}\n"
        f"📞 Telefon: <a href=\"tg://user?id={customer_id}\">{phone_display(customer_phone)}</a>\n"
        f"🚚 Mashina: {order['vehicle']}\n"
        f"➡️ Yo‘nalish:\n   • Qayerdan: {order['from']}\n   • Qayerga: {order['to']}\n"
        f"🕒 Vaqt: {order['when']}"
    )
    ikb_drv = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Buyurtmani yakunlash", callback_data=f"complete_{customer_id}")],
        [InlineKeyboardButton(text="❌ Buyurtmani bekor qilish", callback_data=f"canceldrv_{driver_id}")],
        [InlineKeyboardButton(text="👤 Mijoz profili", url=f"tg://user?id={customer_id}")]
    ])
    try:
        drv_msg = await callback.message.bot.send_message(driver_id, txt_drv, parse_mode="HTML", disable_web_page_preview=True, reply_markup=ikb_drv)
        order["drv_info_msg_id"] = drv_msg.message_id
    except Exception:
        await callback.answer("Haydovchiga DM yuborilmadi. Botga /start yozing.", show_alert=True); return

    try:
        await callback.message.bot.edit_message_text(chat_id=DRIVERS_CHAT_ID, message_id=order["msg_id"], text=group_post_text(customer_id, order, status_note="✅ Holat: QABUL QILINDI"))
        await callback.message.bot.edit_message_reply_markup(chat_id=DRIVERS_CHAT_ID, message_id=order["msg_id"], reply_markup=None)
    except Exception:
        pass

    txt_cust = (
        f"🚚 Buyurtmangizni haydovchi qabul qildi.\n\n"
        f"👨‍✈️ Haydovchi: {driver_name}\n"
        f"📞 Telefon: <a href=\"tg://user?id={driver_id}\">{phone_display(driver_phone)}</a>"
    )
    ikb_cust = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Buyurtmani bekor qilish", callback_data=f"cancel_{customer_id}")],
        [InlineKeyboardButton(text="👨‍✈️ Haydovchi profili", url=f"tg://user?id={driver_id}")]
    ])
    try:
        cust_msg = await callback.message.bot.send_message(customer_id, txt_cust, parse_mode="HTML", disable_web_page_preview=True, reply_markup=ikb_cust)
        order["cust_info_msg_id"] = cust_msg.message_id
    except Exception:
        pass

    schedule_driver_reminders(customer_id, callback.message.bot)
    await callback.answer("Buyurtma sizga biriktirildi!")

@router.callback_query(F.data.startswith("complete_"))
async def complete_order(callback: types.CallbackQuery):
    try:
        customer_id = int(callback.data.split("_")[1])
    except Exception:
        await callback.answer("Xato ID.", show_alert=True); return
    order = orders.get(customer_id)
    if not order:
        await callback.answer("Buyurtma topilmadi.", show_alert=True); return
    driver_id = order.get("driver_id")
    if callback.from_user.id != driver_id:
        await callback.answer("Faqat ushbu buyurtmani olgan haydovchi yakunlashi mumkin.", show_alert=True); return
    if order["status"] != "accepted":
        await callback.answer("Bu buyurtma yakunlab bo‘lmaydi (holat mos emas).", show_alert=True); return

    order["status"] = "completed"
    cancel_driver_reminders(customer_id)
    drv_msg_id = order.get("drv_info_msg_id")
    if drv_msg_id:
        try:
            await callback.message.bot.edit_message_reply_markup(chat_id=driver_id, message_id=drv_msg_id, reply_markup=None)
        except Exception:
            pass
    try:
        await callback.message.bot.edit_message_text(chat_id=DRIVERS_CHAT_ID, message_id=order["msg_id"], text=group_post_text(customer_id, order, status_note="✅ Holat: YAKUNLANDI"))
        await callback.message.bot.edit_message_reply_markup(chat_id=DRIVERS_CHAT_ID, message_id=order["msg_id"], reply_markup=None)
    except Exception:
        pass

    cust_info_id = order.get("cust_info_msg_id")
    if cust_info_id:
        try:
            await callback.message.bot.delete_message(chat_id=customer_id, message_id=cust_info_id)
        except Exception:
            pass
        order["cust_info_msg_id"] = None

    rating_kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=str(i), callback_data=f"rate_{customer_id}_{i}") for i in range(1, 6)]])
    try:
        rate_msg = await callback.message.bot.send_message(customer_id, "✅ Buyurtmangiz muvaffaqiyatli yakunlandi.\nIltimos, xizmatimizni 1–5 baholang:", reply_markup=rating_kb)
        order["cust_rating_msg_id"] = rate_msg.message_id
    except Exception:
        pass
    await callback.answer("Buyurtma yakunlandi.")

@router.callback_query(F.data.startswith("rate_"))
async def rate_order(callback: types.CallbackQuery):
    from config import RATINGS_CHAT_ID
    try:
        _, cust_id_str, score_str = callback.data.split("_"); customer_id = int(cust_id_str); score = int(score_str)
    except Exception:
        await callback.answer("Xato format.", show_alert=True); return
    order = orders.get(customer_id)
    if not order:
        await callback.answer("Buyurtma topilmadi.", show_alert=True); return
    if callback.from_user.id != customer_id:
        await callback.answer("Faqat buyurtma egasi baholay oladi.", show_alert=True); return
    if order.get("status") != "completed":
        await callback.answer("Baholash faqat yakunlangan buyurtma uchun.", show_alert=True); return

    order["rating"] = max(1, min(5, score))
    rate_msg_id = order.get("cust_rating_msg_id")
    if rate_msg_id:
        try:
            await callback.message.bot.edit_message_reply_markup(chat_id=customer_id, message_id=rate_msg_id, reply_markup=None)
        except Exception:
            pass
    try:
        await callback.message.bot.send_message(customer_id, f"😊 Rahmat! Bahoyingiz qabul qilindi: {order['rating']}/5.")
    except Exception:
        pass
    customer_name = user_profiles.get(customer_id, {}).get("name", "Mijoz")
    log_text = (f"📊 <a href=\"tg://user?id={customer_id}\">{customer_name}</a> mijoz sizning botingizni <b>{order['rating']}/5</b> ga baholadi.")
    try:
        await callback.message.bot.send_message(RATINGS_CHAT_ID, log_text, parse_mode="HTML", disable_web_page_preview=True)
    except Exception:
        pass
    await callback.answer("Rahmat!")

@router.callback_query(F.data.startswith("cancel_"))
async def cancel_order(callback: types.CallbackQuery):
    try:
        customer_id = int(callback.data.split("_")[1])
    except Exception:
        await callback.answer("Xato ID.", show_alert=True); return
    order = orders.get(customer_id)
    if not order:
        await callback.answer("Buyurtma topilmadi yoki allaqachon bekor qilingan.", show_alert=True); return
    if order.get("status") == "completed":
        await callback.answer("Bu buyurtma yakunlangan, bekor qilib bo‘lmaydi.", show_alert=True); return

    driver_id = order.get("driver_id"); caller = callback.from_user.id

    # Mijoz bekor qildi
    if caller == customer_id:
        cancel_driver_reminders(customer_id)
        try:
            await callback.message.bot.delete_message(chat_id=DRIVERS_CHAT_ID, message_id=order["msg_id"])
        except Exception:
            pass
        if driver_id:
            try:
                await callback.message.bot.send_message(driver_id, "❌ Mijoz buyurtmani bekor qildi.")
            except Exception:
                pass
        try:
            await callback.message.bot.send_message(customer_id, "❌ Buyurtmangiz bekor qilindi.")
        except Exception:
            pass
        orders.pop(customer_id, None)
        await callback.answer("Bekor qilindi (mijoz)."); return

    # Haydovchi bekor qildi
    if caller == driver_id:
        cancel_driver_reminders(customer_id)
        cust_info_id = order.get("cust_info_msg_id")
        if cust_info_id:
            try:
                await callback.message.bot.delete_message(chat_id=customer_id, message_id=cust_info_id)
            except Exception:
                pass
            order["cust_info_msg_id"] = None
        try:
            await callback.message.bot.send_message(customer_id, "❌ Buyurtmangiz haydovchi tomonidan bekor qilindi. Tez orada sizning buyurtmangizni yangi haydovchi qabul qiladi.")
        except Exception:
            pass
        reopen_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❗️ Qabul qilish", callback_data=f"accept_{customer_id}")]
        ])
        try:
            await callback.message.bot.edit_message_text(chat_id=DRIVERS_CHAT_ID, message_id=order["msg_id"], text=group_post_text(customer_id, order, status_note=None))
            await callback.message.bot.edit_message_reply_markup(chat_id=DRIVERS_CHAT_ID, message_id=order["msg_id"], reply_markup=reopen_kb)
        except Exception:
            pass
        drv_msg_id = order.get("drv_info_msg_id")
        if drv_msg_id:
            try:
                await callback.message.bot.edit_message_reply_markup(chat_id=driver_id, message_id=drv_msg_id, reply_markup=None)
            except Exception:
                pass
        order["status"] = "open"; order["driver_id"] = None
        await callback.answer("Bekor qilindi (haydovchi)."); return

    # Admin bekor qildi
    if caller in ADMIN_IDS:
        cancel_driver_reminders(customer_id)
        try:
            await bot.delete_message(chat_id=DRIVERS_CHAT_ID, message_id=order["msg_id"])
        except Exception:
            pass
        if driver_id:
            try:
                await bot.send_message(driver_id, "❌ Buyurtma admin tomonidan bekor qilindi.")
            except Exception:
                pass
        try:
            await bot.send_message(customer_id, "❌ Buyurtmangiz admin tomonidan bekor qilindi.")
        except Exception:
            pass
        orders.pop(customer_id, None)
        await callback.answer("Bekor qilindi (admin)."); return

    await callback.answer("Bu buyurtmani bekor qilishga ruxsatingiz yo‘q.", show_alert=True)


# ================== DIAGNOSTIKA (ixtiyoriy) ==================
@dp.message(Command("test_payments"))
async def test_payments_cmd(message: types.Message):
    if message.from_user.id not in ADMIN_IDS:
        return
    try:
        await bot.send_message(PAYMENTS_CHAT_ID, "✅ Test: bot cheklar guruhiga xabar yubora oladi.")
        await message.reply("✅ OK: xabar cheklar guruhiga yuborildi.")
    except Exception as e:
        await message.reply(f"❌ Muvaffaqiyatsiz: {e}")


@dp.message(Command("test_payments_photo"))
async def test_payments_photo_cmd(message: types.Message):
    if message.from_user.id not in ADMIN_IDS:
        return
    try:
        url = "https://via.placeholder.com/600x240.png?text=Payments+Photo+Test"
        await bot.send_photo(PAYMENTS_CHAT_ID, url, caption="🧪 Test photo (payments)")
        await message.reply("✅ Rasm cheklar guruhiga yuborildi.")
    except Exception as e:
        await message.reply(f"❌ Rasm yuborilmadi: {e}")


# ================== ADMIN: FOYDALANUVCHILAR SONI ==================
@dp.message(Command("users_count"))
async def users_count_cmd(message: types.Message):
    if message.from_user.id not in ADMIN_IDS:
        return
    total = len(user_profiles or {})
    with_phone = sum(1 for _, p in (user_profiles or {}).items() if p.get("phone"))
    await message.reply(
        f"👥 Jami foydalanuvchilar: <b>{total}</b>\n"
        f"📞 Telefon saqlanganlar: <b>{with_phone}</b>",
        parse_mode="HTML"
    )


# ================== ADMIN: CSV EXPORT ==================
@dp.message(Command("export_users"))
async def export_users_cmd(message: types.Message):
    if message.from_user.id not in ADMIN_IDS:
        return
    rows = []
    for uid, prof in (user_profiles or {}).items():
        rows.append([uid, prof.get("name", ""), prof.get("phone", "")])

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = os.path.join(DATA_DIR, f"users_{ts}.csv")

    os.makedirs(DATA_DIR, exist_ok=True)
    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["user_id", "name", "phone"])
        writer.writerows(rows)

    try:
        await message.answer_document(
            document=FSInputFile(out_path),
            caption=f"👥 Foydalanuvchilar ro‘yxati (CSV) — {len(rows)} ta"
        )
    except Exception as e:
        await message.reply(f"❌ CSV yuborilmadi: {e}")

