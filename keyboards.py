from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from cities import CITIES


def main_menu(is_admin=False):
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row(KeyboardButton("🍓 Каталог клубники"), KeyboardButton("🛒 Корзина"))
    if is_admin:
        kb.row(KeyboardButton("⚙️ Админ-панель"))
    return kb


def product_kb(pid, orderable):
    kb = InlineKeyboardMarkup()
    if orderable:
        kb.add(InlineKeyboardButton("➕ В корзину", callback_data=f"add:{pid}"))
    return kb


def cart_kb(cart=None):
    kb = InlineKeyboardMarkup()
    
    if cart:
        for pid, qty in cart.items():
            kb.row(
                InlineKeyboardButton("➖", callback_data=f"minus:{pid}"),
                InlineKeyboardButton(f"{qty} шт.", callback_data="ignore"),
                InlineKeyboardButton("➕", callback_data=f"plus:{pid}")
            )
            
    kb.add(InlineKeyboardButton("✅ Оформить заказ", callback_data="checkout"))
    kb.add(InlineKeyboardButton("🗑 Очистить", callback_data="clear_cart"))
    return kb


def regions_kb():
    kb = InlineKeyboardMarkup()
    for region in CITIES:
        kb.add(InlineKeyboardButton(region, callback_data=f"region:{region}"))
    return kb


def cities_kb(region):
    kb = InlineKeyboardMarkup()
    row = []
    for i, city in enumerate(CITIES[region]):
        row.append(InlineKeyboardButton(city, callback_data=f"city:{city}"))
        if len(row) == 2:
            kb.row(*row)
            row = []
    if row:
        kb.row(*row)
    kb.add(InlineKeyboardButton("⬅️ Назад", callback_data="back_regions"))
    return kb


def admin_menu():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("➕ Добавить сорт", callback_data="admin_add"))
    kb.add(InlineKeyboardButton("📋 Список сортов", callback_data="admin_list"))
    kb.add(InlineKeyboardButton("🗑 Удалить сорт", callback_data="admin_del"))
    return kb


def admin_order_kb(order_id):
    kb = InlineKeyboardMarkup()
    kb.row(
        InlineKeyboardButton("✅ Подтвердить", callback_data=f"order_ok:{order_id}"),
        InlineKeyboardButton("❌ Отклонить", callback_data=f"order_no:{order_id}"),
    )
    return kb
