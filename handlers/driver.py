from aiogram import types, F
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
import config
import database
from keyboards import order_keyboard, CANCEL, BACK

driver_onboarding = {}   # {uid: {"stage":..., "name":..., "car_make":..., "car_plate":..., "phone":...}}
user_profiles = database.load_users()

def register_handlers(dp):

    @dp.message(F.text == "👨‍✈️ Haydovchi bo‘lish")
    async def start_driver_flow(message: types.Message):
        uid = message.from_user.id
        driver_onboarding[uid] = {"stage": "name"}
        await message.answer("✍️ Iltimos, ism va familiyangizni yuboring:", reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text=CANCEL)]], resize_keyboard=True
        ))

    @dp.message()
    async def collect_driver_info(message: types.Message):
        uid = message.from_user.id
        if uid not in driver_onboarding:
            return

        stage = driver_onboarding[uid]["stage"]
        text = message.text.strip()

        if stage == "name":
            driver_onboarding[uid]["name"] = text
            driver_onboarding[uid]["stage"] = "car_make"
            await message.answer("🚗 Avtomobil markasini yozing (masalan: Damas / Porter / Isuzu):")
            return

        if stage == "car_make":
            driver_onboarding[uid]["car_make"] = text
            driver_onboarding[uid]["stage"] = "car_plate"
            await message.answer("🔢 Avtomobil raqamini yozing (masalan: 01A123BC):")
            return

        if stage == "car_plate":
            driver_onboarding[uid]["car_plate"] = text
            driver_onboarding[uid]["stage"] = "phone"
            await message.answer("📞 Telefon raqamingizni +998 bilan kiriting:")
            return

        if stage == "phone":
            driver_onboarding[uid]["phone"] = text if text.startswith("+") else f"+{text}"

            # Ma'lumotlarni saqlash
            profile = {
                "name": driver_onboarding[uid]["name"],
                "phone": driver_onboarding[uid]["phone"],
                "car_make": driver_onboarding[uid]["car_make"],
                "car_plate": driver_onboarding[uid]["car_plate"]
            }
            user_profiles[uid] = profile
            await database.save_users(user_profiles)

            # Guruh havolasini yaratish
            try:
                invite = await message.bot.create_chat_invite_link(
                    chat_id=config.DRIVERS_CHAT_ID,
                    name=f"driver-{uid}",
                    member_limit=1
                )
                invite_link = invite.invite_link
            except Exception as e:
                await message.answer("❌ Havola yaratishda xatolik. Admin bilan bog‘laning.")
                driver_onboarding.pop(uid, None)
                return

            ikb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="👥 Guruhga qo‘shilish", url=invite_link)]
            ])

            await message.answer(
                f"✅ Ma’lumotlaringiz qabul qilindi:\n\n"
                f"👤 {profile['name']}\n"
                f"🚗 {profile['car_make']} — {profile['car_plate']}\n"
                f"📞 {profile['phone']}\n\n"
                f"Quyidagi tugma orqali haydovchilar guruhiga qo‘shiling 👇",
                reply_markup=ikb
            )
            driver_onboarding.pop(uid, None)
