from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from config import SUPPORT

_back = InlineKeyboardButton(text="◀️ Назад", callback_data="back:main")


def kb(*rows, back=True):
    buttons = list(rows)
    if back:
        buttons.append([_back])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


main_kb = kb(
    [InlineKeyboardButton(text="💣 Снос", callback_data="snos"),
     InlineKeyboardButton(text="🎯 Таргет", callback_data="target")],
    [InlineKeyboardButton(text="💎 Подписка", callback_data="sub_menu")],
    [InlineKeyboardButton(text="👤 Профиль", callback_data="profile"),
     InlineKeyboardButton(text="💬 Поддержка", url=SUPPORT)],
    back=False
)

main_admin_kb = kb(
    [InlineKeyboardButton(text="💣 Снос", callback_data="snos"),
     InlineKeyboardButton(text="🎯 Таргет", callback_data="target")],
    [InlineKeyboardButton(text="💎 Подписка", callback_data="sub_menu")],
    [InlineKeyboardButton(text="👤 Профиль", callback_data="profile"),
     InlineKeyboardButton(text="💬 Поддержка", url=SUPPORT)],
    [InlineKeyboardButton(text="⚙️ Админ", callback_data="admin")],
    back=False
)

snos_kb = kb(
    [InlineKeyboardButton(text="🚀 Начать", callback_data="snos_go")],
)

target_kb = kb(
    [InlineKeyboardButton(text="🚀 Запустить", callback_data="target_go")],
)

sub_kb = kb(
    [InlineKeyboardButton(text="7 дней — 3$", callback_data="buy:7:3"),
     InlineKeyboardButton(text="30 дней — 6$", callback_data="buy:30:6")],
    [InlineKeyboardButton(text="365 дней — 9$", callback_data="buy:365:9"),
     InlineKeyboardButton(text="Навсегда — 15$", callback_data="buy:10000:15")],
    [InlineKeyboardButton(text="💳 Оплата по карте", url=SUPPORT)],
)

admin_kb = kb(
    [InlineKeyboardButton(text="✅ Выдать подписку", callback_data="admin_give"),
     InlineKeyboardButton(text="❌ Забрать подписку", callback_data="admin_remove")],
)

back_kb = kb()
