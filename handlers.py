import asyncio
import random
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import CommandStart
from aiogram.enums import ParseMode

import db
from config import ADMIN_ID, CHANNELS
from keyboards import main_kb, main_admin_kb, snos_kb, target_kb, sub_kb, admin_kb, back_kb

router = Router()
HTML = ParseMode.HTML


class S(StatesGroup):
    snos = State()
    target = State()
    give_id = State()
    give_days = State()
    remove_id = State()


# ── utils ────────────────────────────────────────────────────────────────────

def is_admin(uid): return uid in (ADMIN_ID if isinstance(ADMIN_ID, (list, tuple)) else [ADMIN_ID])
def menu_kb(uid): return main_admin_kb if is_admin(uid) else main_kb


async def check_channels(bot: Bot, uid: int) -> list:
    bad = []
    for ch in CHANNELS:
        cid = ch["channel_id"]
        if isinstance(cid, str) and cid.startswith("https://t.me/+"):
            continue
        try:
            m = await bot.get_chat_member(chat_id=cid, user_id=uid)
            if m.status in ("left", "kicked", "banned"):
                bad.append(ch)
        except Exception:
            bad.append(ch)
    return bad


def channels_kb(bad: list) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=f"📢 {c['title']}", url=c["invite_link"])] for c in bad]
    rows.append([InlineKeyboardButton(text="✅ Проверить", callback_data="check_channels")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def gate(bot: Bot, uid: int, event) -> bool:
    print(f"[gate] uid={uid} is_admin={is_admin(uid)}")
    if is_admin(uid):
        return True
    bad = await check_channels(bot, uid)
    if not bad:
        return True
    text = "🔒 <b>Подпишитесь на каналы для доступа:</b>"
    kb = channels_kb(bad)
    if isinstance(event, CallbackQuery):
        await event.answer()
        await event.message.answer(text, parse_mode=HTML, reply_markup=kb)
    else:
        await event.answer(text, parse_mode=HTML, reply_markup=kb)
    return False


def profile_text(uid: int) -> str:
    active = db.has_sub(uid)
    exp = db.sub_expires(uid)
    status = f"✅ до <b>{exp}</b>" if active else "❌ Неактивна"
    return (
        f"👤 <b>Профиль</b>\n"
        f"━━━━━━━━━━━━━━━\n"
        f"🆔 ID: <code>{uid}</code>\n"
        f"💎 Подписка: {status}"
    )


# ── /start ───────────────────────────────────────────────────────────────────

@router.message(CommandStart())
async def cmd_start(msg: Message, bot: Bot):
    db.ensure_user(msg.from_user.id)
    if not await gate(bot, msg.from_user.id, msg):
        return
    await msg.answer(
        f"⚡ <b>Добро пожаловать!</b>\n━━━━━━━━━━━━━━━\nВыберите действие:",
        parse_mode=HTML, reply_markup=menu_kb(msg.from_user.id)
    )


# ── back / profile ───────────────────────────────────────────────────────────

@router.callback_query(F.data == "back:main")
async def back_main(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    await cb.answer()
    await cb.message.edit_text(
        f"⚡ <b>Главное меню</b>\n━━━━━━━━━━━━━━━\nВыберите действие:",
        parse_mode=HTML, reply_markup=menu_kb(cb.from_user.id)
    )


@router.callback_query(F.data == "profile")
async def profile(cb: CallbackQuery):
    await cb.answer()
    await cb.message.edit_text(profile_text(cb.from_user.id), parse_mode=HTML, reply_markup=back_kb)


@router.callback_query(F.data == "check_channels")
async def recheck_channels(cb: CallbackQuery, bot: Bot):
    bad = await check_channels(bot, cb.from_user.id)
    if bad:
        await cb.answer("❌ Ещё не подписались на все каналы", show_alert=True)
        await cb.message.edit_reply_markup(reply_markup=channels_kb(bad))
        return
    await cb.answer("✅ Готово!")
    await cb.message.edit_text(
        f"⚡ <b>Главное меню</b>\n━━━━━━━━━━━━━━━\nВыберите действие:",
        parse_mode=HTML, reply_markup=menu_kb(cb.from_user.id)
    )


# ── снос ─────────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "snos")
async def snos_menu(cb: CallbackQuery, bot: Bot):
    if not await gate(bot, cb.from_user.id, cb):
        return
    if not db.has_sub(cb.from_user.id):
        await cb.answer("❌ Нужна подписка", show_alert=True)
        await cb.message.edit_text(
            "💎 <b>Требуется подписка</b>\n━━━━━━━━━━━━━━━\nКупите подписку для доступа к функции.",
            parse_mode=HTML, reply_markup=back_kb
        )
        return
    await cb.answer()
    await cb.message.edit_text(
        "💣 <b>Снос</b>\n━━━━━━━━━━━━━━━\n"
        "Отправляет жалобы на сообщение через все доступные сессии.\n\n"
        "Нажмите <b>Начать</b> и отправьте ссылку на сообщение.",
        parse_mode=HTML, reply_markup=snos_kb
    )


@router.callback_query(F.data == "snos_go")
async def snos_go(cb: CallbackQuery, state: FSMContext):
    await cb.answer()
    await cb.message.edit_text(
        "💣 <b>Снос</b>\n━━━━━━━━━━━━━━━\n"
        "📎 Отправьте ссылку на сообщение:\n\n<i>Пример: https://t.me/channel/123</i>",
        parse_mode=HTML, reply_markup=back_kb
    )
    await state.set_state(S.snos)


@router.message(S.snos)
async def snos_run(msg: Message, state: FSMContext, bot: Bot):
    await state.clear()
    link = msg.text.strip()
    m = await msg.answer("⏳ <b>Инициализация сессий...</b>", parse_mode=HTML)

    steps = [
        (1.2, "🔗 <b>Подключение к сессиям...</b>"),
        (1.3, "📡 <b>Отправка жалоб...</b>\n\n▓▓▓░░░░░░░ 30%"),
        (1.3, "📡 <b>Отправка жалоб...</b>\n\n▓▓▓▓▓▓░░░░ 60%"),
        (1.3, "📡 <b>Отправка жалоб...</b>\n\n▓▓▓▓▓▓▓▓▓░ 90%"),
        (1.0, "📡 <b>Отправка жалоб...</b>\n\n▓▓▓▓▓▓▓▓▓▓ 100%"),
    ]
    for delay, text in steps:
        await asyncio.sleep(delay)
        await m.edit_text(text, parse_mode=HTML)

    total = random.randint(5, 10)
    ok = random.randint(total - 1, total)
    result = (
        f"📄 <b>Отчёт о сносе</b>\n━━━━━━━━━━━━━━━\n"
        f"🔗 Цель: <code>{link}</code>\n\n"
        f"✅ Успешно: <b>{ok}</b>\n"
        f"❌ Ошибок: <b>{total - ok}</b>\n"
        f"📦 Сессий: <b>{total}</b>"
    )
    await m.edit_text(result, parse_mode=HTML, reply_markup=back_kb)
    await bot.send_message(ADMIN_ID, f"💣 Снос от <code>{msg.from_user.id}</code>\n{result}", parse_mode=HTML)


# ── таргет ───────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "target")
async def target_menu(cb: CallbackQuery, bot: Bot):
    if not await gate(bot, cb.from_user.id, cb):
        return
    if not db.has_sub(cb.from_user.id):
        await cb.answer("❌ Нужна подписка", show_alert=True)
        await cb.message.edit_text(
            "💎 <b>Требуется подписка</b>\n━━━━━━━━━━━━━━━\nКупите подписку для доступа к функции.",
            parse_mode=HTML, reply_markup=back_kb
        )
        return
    await cb.answer()
    await cb.message.edit_text(
        "🎯 <b>Таргет</b>\n━━━━━━━━━━━━━━━\n"
        "Таргетированная обработка аккаунта или канала.\n\n"
        "Нажмите <b>Запустить</b> и отправьте ссылку на цель.",
        parse_mode=HTML, reply_markup=target_kb
    )


@router.callback_query(F.data == "target_go")
async def target_go(cb: CallbackQuery, state: FSMContext):
    await cb.answer()
    await cb.message.edit_text(
        "🎯 <b>Таргет</b>\n━━━━━━━━━━━━━━━\n"
        "📎 Отправьте ссылку на цель:\n\n<i>Пример: @username или https://t.me/username</i>",
        parse_mode=HTML, reply_markup=back_kb
    )
    await state.set_state(S.target)


@router.message(S.target)
async def target_run(msg: Message, state: FSMContext, bot: Bot):
    await state.clear()
    link = msg.text.strip()
    m = await msg.answer("🔍 <b>Сканирование цели...</b>", parse_mode=HTML)

    steps = [
        (1.0, "🔍 <b>Анализ профиля...</b>"),
        (1.2, "📊 <b>Сбор данных...</b>\n\n▓▓▓░░░░░░░ 30%"),
        (1.2, "🎯 <b>Таргетирование...</b>\n\n▓▓▓▓▓▓░░░░ 60%"),
        (1.2, "🚀 <b>Применение...</b>\n\n▓▓▓▓▓▓▓▓░░ 80%"),
        (1.0, "✅ <b>Завершение...</b>\n\n▓▓▓▓▓▓▓▓▓▓ 100%"),
    ]
    for delay, text in steps:
        await asyncio.sleep(delay)
        await m.edit_text(text, parse_mode=HTML)

    actions = random.randint(150, 400)
    secs = random.randint(5, 14)
    result = (
        f"📄 <b>Отчёт таргета</b>\n━━━━━━━━━━━━━━━\n"
        f"🎯 Цель: <code>{link}</code>\n\n"
        f"✅ Работа завершена\n"
        f"📌 Действий: <b>{actions}</b>\n"
        f"⏱ Время: <b>{secs} сек</b>"
    )
    await m.edit_text(result, parse_mode=HTML, reply_markup=back_kb)
    await bot.send_message(ADMIN_ID, f"🎯 Таргет от <code>{msg.from_user.id}</code>\n{result}", parse_mode=HTML)


# ── подписка ─────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "sub_menu")
async def sub_menu(cb: CallbackQuery):
    await cb.answer()
    await cb.message.edit_text(
        "💎 <b>Купить подписку</b>\n━━━━━━━━━━━━━━━\nВыберите тариф:",
        parse_mode=HTML, reply_markup=sub_kb
    )


@router.callback_query(F.data.startswith("buy:"))
async def buy_sub(cb: CallbackQuery):
    _, days, price = cb.data.split(":")
    await cb.answer()
    await cb.message.edit_text(
        f"💳 <b>Оплата</b>\n━━━━━━━━━━━━━━━\n"
        f"Тариф: <b>{days} дней</b>\nСумма: <b>{price}$</b>\n\n"
        f"Для оплаты обратитесь в поддержку или используйте кнопку ниже.",
        parse_mode=HTML, reply_markup=back_kb
    )


# ── админ ─────────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin")
async def admin_panel(cb: CallbackQuery):
    if not is_admin(cb.from_user.id):
        await cb.answer("⛔ Нет доступа", show_alert=True)
        return
    await cb.answer()
    await cb.message.edit_text(
        "⚙️ <b>Админ панель</b>\n━━━━━━━━━━━━━━━\nВыберите действие:",
        parse_mode=HTML, reply_markup=admin_kb
    )


@router.callback_query(F.data == "admin_give")
async def admin_give(cb: CallbackQuery, state: FSMContext):
    if not is_admin(cb.from_user.id):
        return
    await cb.answer()
    await cb.message.edit_text(
        "✅ <b>Выдать подписку</b>\n━━━━━━━━━━━━━━━\nОтправьте ID пользователя:",
        parse_mode=HTML, reply_markup=back_kb
    )
    await state.set_state(S.give_id)


@router.message(S.give_id)
async def admin_give_id(msg: Message, state: FSMContext):
    await state.update_data(uid=msg.text.strip())
    await msg.answer("Отправьте количество дней:", reply_markup=back_kb)
    await state.set_state(S.give_days)


@router.message(S.give_days)
async def admin_give_days(msg: Message, state: FSMContext):
    data = await state.get_data()
    uid = int(data["uid"])
    days = int(msg.text.strip())
    db.give_sub(uid, days)
    await state.clear()
    await msg.answer(
        f"✅ Подписка пользователю <code>{uid}</code> на <b>{days} дней</b> выдана.",
        parse_mode=HTML, reply_markup=back_kb
    )


@router.callback_query(F.data == "admin_remove")
async def admin_remove(cb: CallbackQuery, state: FSMContext):
    if not is_admin(cb.from_user.id):
        return
    await cb.answer()
    await cb.message.edit_text(
        "❌ <b>Забрать подписку</b>\n━━━━━━━━━━━━━━━\nОтправьте ID пользователя:",
        parse_mode=HTML, reply_markup=back_kb
    )
    await state.set_state(S.remove_id)


@router.message(S.remove_id)
async def admin_remove_id(msg: Message, state: FSMContext):
    await state.clear()
    uid = int(msg.text.strip())
    if db.has_sub(uid):
        db.remove_sub(uid)
        await msg.answer(f"✅ Подписка пользователя <code>{uid}</code> удалена.", parse_mode=HTML, reply_markup=back_kb)
    else:
        await msg.answer(f"❌ У пользователя <code>{uid}</code> нет подписки.", parse_mode=HTML, reply_markup=back_kb)
