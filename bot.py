import os
import json
from dotenv import load_dotenv
import telebot
from telebot.types import Message, CallbackQuery

from database import (init_db, get_products_by_category, get_product,
                      add_product, delete_product, create_order,
                      attach_receipt, set_order_status, get_order, update_stock)
from keyboards import (main_menu, product_kb, cart_kb, regions_kb,
                       cities_kb, admin_menu, admin_order_kb)
from config import CARD_NUMBER, CARD_HOLDER, BANK_NAME, PAYMENT_NOTE

load_dotenv()
BOT_TOKEN="9156643934:AAEN63SWebYMQWR7LdERNiveQUtSWyMHGho"
ADMIN_ID=5543016514

bot = telebot.TeleBot(BOT_TOKEN)

CARTS = {}       
USER_DATA = {}   
STATE = {}       

# ============== /start ==============
@bot.message_handler(commands=["start"])
def cmd_start(message: Message):
    is_admin_user = message.from_user.id == ADMIN_ID
    bot.send_message(
        message.chat.id,
        "Добро пожаловать в питомник! 🌱\n"
        "Здесь вы можете приобрести саженцы (рассаду) клубники.\n\n"
        "⚠️ Минимальный общий заказ — 30 саженцев (любых сортов).\n\n"
        "Нажмите «🍓 Каталог клубники», чтобы посмотреть сорта.",
        reply_markup=main_menu(is_admin_user),
    )

# ============== /help ==============
@bot.message_handler(commands=["help"])
def cmd_help(message: Message):
    bot.send_message(
        message.chat.id,
        "Вот список доступных команд:\n\n"
        "/start — запустить бота заново\n"
        "/help — список команд\n\n"
        "Или просто пользуйся кнопками в меню ниже 👇",
        reply_markup=main_menu(message.from_user.id == ADMIN_ID)
    )

# ============== Каталог ==============
@bot.message_handler(func=lambda m: m.text == "🍓 Каталог клубники")
def show_products(message: Message):
    items = get_products_by_category("strawberry")
    if not items:
        bot.send_message(message.chat.id, "Каталог пока пуст.")
        return

    bot.send_message(message.chat.id, "🍓 <b>Доступные сорта клубники:</b>",
                     parse_mode="HTML")
    for p in items:
        caption = (
            f"<b>{p['name']}</b>\n"
            f"{p['description']}\n"
            f"💰 Цена: {p['price'] * 10} бун. за 10 шт. (1 шт. = {p['price']} бун.)\n"
            f"📦 В наличии: {p['stock']} шт."
        )
        kb = product_kb(p["id"], p["orderable"])
        if p["photo_file_id"]:
            bot.send_photo(message.chat.id, p["photo_file_id"], caption=caption,
                           parse_mode="HTML", reply_markup=kb)
        else:
            bot.send_message(message.chat.id, caption, parse_mode="HTML", reply_markup=kb)

# ============== Корзина ==============
@bot.callback_query_handler(func=lambda c: c.data.startswith("add:"))
def add_to_cart(call: CallbackQuery):
    pid = int(call.data.split(":")[1])
    p = get_product(pid)
    if not p or not p["orderable"]:
        bot.answer_callback_query(call.id, "Этот товар нельзя заказать", show_alert=True)
        return
    
    cart = CARTS.setdefault(call.from_user.id, {})
    
    current_qty = cart.get(pid, 0)
    if current_qty + 5 <= p["stock"]:
        cart[pid] = current_qty + 5
        bot.answer_callback_query(call.id, f"Добавлено: {p['name']} (+5 шт.)")
    else:
        bot.answer_callback_query(call.id, "Больше нет в наличии!", show_alert=True)


@bot.callback_query_handler(func=lambda c: c.data.startswith("plus:") or c.data.startswith("minus:"))
def change_qty(call: CallbackQuery):
    action, pid_str = call.data.split(":")
    pid = int(pid_str)
    p = get_product(pid)
    if not p: return

    cart = CARTS.setdefault(call.from_user.id, {})
    current_qty = cart.get(pid, 0)
    
    if action == "plus":
        if current_qty + 5 <= p["stock"]:
            cart[pid] = current_qty + 5
            bot.answer_callback_query(call.id, "+5 шт.")
        else:
            bot.answer_callback_query(call.id, "Больше нет в наличии!", show_alert=True)
            return
    elif action == "minus":
        if current_qty > 5:
            cart[pid] = current_qty - 5
            bot.answer_callback_query(call.id, "-5 шт.")
        else:
            cart.pop(pid, None)
            bot.answer_callback_query(call.id, "Товар удален из корзины")
            
    lines, total_qty, total_price = [], 0, 0
    for item_pid, qty in cart.items():
        item_p = get_product(item_pid)
        if item_p:
            s = item_p["price"] * qty
            total_price += s
            total_qty += qty
            lines.append(f"• {item_p['name']} × {qty} = {s} бун.")
            
    if not lines:
        bot.edit_message_text("Корзина пуста.", call.message.chat.id, call.message.message_id)
        return

    min_warning = "\n\n⚠️ <b>Внимание!</b> Для оформления заказа нужно минимум 30 саженцев." if total_qty < 30 else ""
    
    text = (
        f"🛒 <b>Корзина</b>\n\n" + "\n".join(lines) + 
        f"\n\nВсего саженцев: <b>{total_qty} шт.</b>" +
        f"\n<b>Итого: {total_price} бун.</b>" +
        min_warning
    )
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, 
                          parse_mode="HTML", reply_markup=cart_kb(cart))


@bot.message_handler(func=lambda m: m.text == "🛒 Корзина")
def show_cart(message: Message):
    cart = CARTS.get(message.from_user.id, {})
    if not cart:
        bot.send_message(message.chat.id, "Корзина пуста.")
        return
        
    lines, total_qty, total_price = [], 0, 0
    for pid, qty in cart.items():
        p = get_product(pid)
        if not p: continue
        s = p["price"] * qty
        total_price += s
        total_qty += qty
        lines.append(f"• {p['name']} × {qty} = {s} бун.")
        
    min_warning = "\n\n⚠️ <b>Внимание!</b> Для оформления заказа нужно минимум 30 саженцев." if total_qty < 30 else ""
    
    text = (
        f"🛒 <b>Корзина</b>\n\n" + "\n".join(lines) + 
        f"\n\nВсего саженцев: <b>{total_qty} шт.</b>" +
        f"\n<b>Итого: {total_price} бун.</b>" +
        min_warning
    )
    bot.send_message(message.chat.id, text, parse_mode="HTML", reply_markup=cart_kb(cart))


@bot.callback_query_handler(func=lambda c: c.data == "clear_cart")
def clear_cart(call: CallbackQuery):
    CARTS.pop(call.from_user.id, None)
    bot.edit_message_text("Корзина очищена.", call.message.chat.id, call.message.message_id)

# ============== Оформление заказа ==============
@bot.callback_query_handler(func=lambda c: c.data == "checkout")
def checkout(call: CallbackQuery):
    cart = CARTS.get(call.from_user.id, {})
    if not cart:
        bot.answer_callback_query(call.id, "Корзина пуста", show_alert=True)
        return
        
    total_qty = sum(cart.values())
    if total_qty < 30:
        bot.answer_callback_query(call.id, f"❌ Минимальный общий заказ — 30 саженцев. У вас {total_qty} шт.", show_alert=True)
        return
            
    STATE[call.from_user.id] = "phone"
    USER_DATA[call.from_user.id] = {}
    bot.send_message(call.message.chat.id, "📞 Укажите номер телефона для связи:")


@bot.message_handler(func=lambda m: STATE.get(m.from_user.id) == "phone")
def get_phone(message: Message):
    USER_DATA[message.from_user.id]["phone"] = message.text
    STATE[message.from_user.id] = "comment"
    bot.send_message(message.chat.id, "✍️ Добавьте комментарий к заказу (или «-»):")


@bot.message_handler(func=lambda m: STATE.get(m.from_user.id) == "comment")
def get_comment(message: Message):
    USER_DATA[message.from_user.id]["comment"] = message.text
    STATE[message.from_user.id] = "region"
    bot.send_message(message.chat.id, "📍 Выберите область доставки:", reply_markup=regions_kb())


@bot.callback_query_handler(func=lambda c: c.data.startswith("region:"))
def choose_region(call: CallbackQuery):
    region = call.data.split(":")[1]
    USER_DATA[call.from_user.id]["region"] = region
    STATE[call.from_user.id] = "city"
    bot.edit_message_text(
        f"🏙 Выберите город ({region}):",
        call.message.chat.id, call.message.message_id,
        reply_markup=cities_kb(region),
    )


@bot.callback_query_handler(func=lambda c: c.data == "back_regions")
def back_regions(call: CallbackQuery):
    STATE[call.from_user.id] = "region"
    bot.edit_message_text(
        "📍 Выберите область доставки:",
        call.message.chat.id, call.message.message_id,
        reply_markup=regions_kb(),
    )


@bot.callback_query_handler(func=lambda c: c.data.startswith("city:"))
def choose_city(call: CallbackQuery):
    city = call.data.split(":")[1]
    USER_DATA[call.from_user.id]["city"] = city
    STATE[call.from_user.id] = "address"

    # --- Особая логика для курьерских городов ---
    if city == "Щучин":
        USER_DATA[call.from_user.id]["delivery_method"] = "courier_shchuchin"
        text = (
            "🚚 Вы выбрали <b>Щучин</b>.\n"
            "Доставка осуществляется курьером в течение 3-х дней. Мы предварительно свяжемся с вами по телефону для согласования точной даты и времени.\n\n"
            "Пожалуйста, напишите ваш точный адрес:"
        )
    elif city == "Скидель":
        USER_DATA[call.from_user.id]["delivery_method"] = "courier_skidel"
        text = (
            "🚚 Вы выбрали <b>Скидель</b>.\n"
            "Доставка курьером осуществляется <b>по воскресеньям после 16:00</b>.\n\n"
            "Если вам подходит это время, напишите ваш адрес:"
        )
    elif city == "Гродно":
        USER_DATA[call.from_user.id]["delivery_method"] = "courier_grodno"
        text = (
            "🏠 Вы выбрали <b>Гродно</b>.\n"
            "Доступен самовывоз или доставка курьером <b>по воскресеньям после 16:00</b>.\n\n"
            "Напишите адрес и удобное время (или слово «самовывоз»):"
        )
    else:
        USER_DATA[call.from_user.id]["delivery_method"] = "belpost"
        text = (
            f"📮 Вы выбрали <b>{city}</b>.\n"
            "Доставка — <b>Белпочтой</b> до отделения.\n\n"
            "Укажите номер отделения или адрес (улица, дом):"
        )
        
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id,
                          parse_mode="HTML")


@bot.message_handler(func=lambda m: STATE.get(m.from_user.id) == "address")
def get_address(message: Message):
    uid = message.from_user.id
    data = USER_DATA.get(uid, {})
    data["address"] = message.text
    cart = CARTS.get(uid, {})

    items, total = [], 0
    for pid, qty in cart.items():
        p = get_product(pid)
        if not p: continue
        
        if p["stock"] < qty:
            bot.send_message(message.chat.id, f"❌ К сожалению, сорта «{p['name']}» осталось только {p['stock']} шт. Оформите заказ заново.")
            STATE.pop(uid, None)
            return
            
        items.append({"id": pid, "name": p["name"], "qty": qty, "price": p["price"]})
        total += p["price"] * qty
        update_stock(pid, qty)

    order_id = create_order(
        uid, message.from_user.username,
        data["phone"], json.dumps(items, ensure_ascii=False), total,
        data["comment"], data["city"], data["delivery_method"], data["address"]
    )
    CARTS.pop(uid, None)
    data["order_id"] = order_id
    STATE[uid] = "receipt"

    # Формирование текста для клиента
    if data["delivery_method"] == "belpost":
        delivery_text = f"📮 Белпочта → {data['city']}, {data['address']}"
    elif data["delivery_method"] == "courier_shchuchin":
        delivery_text = f"🚚 Курьер (Щучин) → {data['address']}"
    elif data["delivery_method"] == "courier_skidel":
        delivery_text = f"🚚 Курьер (Скидель, ВС после 16:00) → {data['address']}"
    elif data["delivery_method"] == "courier_grodno":
        delivery_text = f"🚚 Гродно (Курьер ВС после 16:00 / Самовывоз) → {data['address']}"
    else:
        delivery_text = f"Доставка → {data['city']}, {data['address']}"

    bot.send_message(
        message.chat.id,
        f"✅ Заказ №<b>{order_id}</b> создан.\n"
        f"Сумма к оплате: <b>{total} бун.</b>\n"
        f"{delivery_text}\n\n"
        f"💳 <b>Реквизиты для перевода:</b>\n"
        f"Карта: <code>{CARD_NUMBER}</code>\n"
        f"Получатель: {CARD_HOLDER}\n"
        f"Банк: {BANK_NAME}\n\n"
        f"📝 {PAYMENT_NOTE} — <b>№{order_id}</b>.\n\n"
        f"После оплаты пришлите <b>скриншот чека</b>:",
        parse_mode="HTML",
    )

    # Уведомление для админа
    if ADMIN_ID:
        if data["delivery_method"] == "courier_shchuchin":
            delivery_admin = f"🚚 Курьер (Щучин, в течение 3-х дней, предварительный звонок) → {data['address']}"
        else:
            delivery_admin = delivery_text

        text = (
            f"🆕 <b>Заказ №{order_id}</b>\n"
            f"От: @{message.from_user.username or uid}\n"
            f"Тел: {data['phone']}\n"
            f"📍 {data['city']}\n"
            f"<b>Доставка:</b> {delivery_admin}\n"
            f"<b>Адрес:</b> {data['address']}\n"
            + "\n".join(f"• {i['name']} × {i['qty']} = {i['price']*i['qty']} бун." for i in items)
            + f"\n<b>Итого: {total} бун.</b>\n💬 {data['comment']}"
        )
        try:
            bot.send_message(ADMIN_ID, text, parse_mode="HTML")
        except Exception:
            pass

# ============== Чек ==============
@bot.message_handler(content_types=["photo"],
                     func=lambda m: STATE.get(m.from_user.id) == "receipt")
def receive_receipt(message: Message):
    uid = message.from_user.id
    data = USER_DATA.get(uid, {})
    order_id = data.get("order_id")
    file_id = message.photo[-1].file_id
    attach_receipt(order_id, file_id)
    STATE.pop(uid, None)
    USER_DATA.pop(uid, None)

    bot.send_message(
        message.chat.id,
        f"📸 Чек получен! Заказ №{order_id} отправлен на проверку.",
    )
    if ADMIN_ID:
        order = get_order(order_id)
        bot.send_photo(
            ADMIN_ID, file_id,
            caption=(
                f"💰 <b>Чек по заказу №{order_id}</b>\n"
                f"Тел: {order['phone']}\n"
                f"Сумма: <b>{order['total']} бун.</b>"
            ),
            parse_mode="HTML",
            reply_markup=admin_order_kb(order_id),
        )


@bot.message_handler(func=lambda m: STATE.get(m.from_user.id) == "receipt")
def wrong_receipt(message: Message):
    bot.send_message(message.chat.id, "Пожалуйста, пришлите фото чека 📸")

# ============== Подтверждение оплаты ==============
@bot.callback_query_handler(func=lambda c: c.data.startswith("order_ok:"))
def order_approve(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID: return
    order_id = int(call.data.split(":")[1])
    order = get_order(order_id)
    set_order_status(order_id, "approved")
    bot.answer_callback_query(call.id, "Подтверждено")
    try:
        bot.send_message(
            order["user_id"],
            f"✅ Оплата по заказу №{order_id} подтверждена!\n"
            "Мы свяжемся с вами для уточнения доставки."
        )
    except Exception:
        pass


@bot.callback_query_handler(func=lambda c: c.data.startswith("order_no:"))
def order_reject(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID: return
    order_id = int(call.data.split(":")[1])
    order = get_order(order_id)
    set_order_status(order_id, "rejected")
    bot.answer_callback_query(call.id, "Отклонено")
    try:
        bot.send_message(
            order["user_id"],
            f"⚠️ Оплата по заказу №{order_id} не подтверждена.\n"
            "Пожалуйста, свяжитесь с нами."
        )
    except Exception:
        pass

# ============== Админ-панель ==============
@bot.message_handler(func=lambda m: m.text == "⚙️ Админ-панель")
def admin_panel(message: Message):
    if message.from_user.id != ADMIN_ID: return
    bot.send_message(message.chat.id, "Админ-панель:", reply_markup=admin_menu())


@bot.callback_query_handler(func=lambda c: c.data == "admin_add")
def admin_add(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID: return
    USER_DATA[call.from_user.id] = {"category": "strawberry"}
    STATE[call.from_user.id] = "add_name"
    bot.send_message(call.message.chat.id, "Название сорта:")


@bot.message_handler(func=lambda m: STATE.get(m.from_user.id) == "add_name")
def add_name(message: Message):
    USER_DATA[message.from_user.id]["name"] = message.text
    STATE[message.from_user.id] = "add_desc"
    bot.send_message(message.chat.id, "Описание:")


@bot.message_handler(func=lambda m: STATE.get(m.from_user.id) == "add_desc")
def add_desc(message: Message):
    USER_DATA[message.from_user.id]["description"] = message.text
    STATE[message.from_user.id] = "add_price"
    bot.send_message(message.chat.id, "Цена ЗА 1 ШТУКУ (например, 15.0):")


@bot.message_handler(func=lambda m: STATE.get(m.from_user.id) == "add_price")
def add_price(message: Message):
    try:
        price = float(message.text.replace(",", "."))
    except ValueError:
        bot.send_message(message.chat.id, "Введите число.")
        return
    USER_DATA[message.from_user.id]["price"] = price
    STATE[message.from_user.id] = "add_stock"
    bot.send_message(message.chat.id, "Количество в наличии:")


@bot.message_handler(func=lambda m: STATE.get(m.from_user.id) == "add_stock")
def add_stock(message: Message):
    try:
        stock = int(message.text)
    except ValueError:
        bot.send_message(message.chat.id, "Введите целое число.")
        return
    USER_DATA[message.from_user.id]["stock"] = stock
    STATE[message.from_user.id] = "add_photo"
    bot.send_message(message.chat.id, "Пришлите фото сорта (или «-», чтобы без фото):")


@bot.message_handler(content_types=["photo", "text"],
                     func=lambda m: STATE.get(m.from_user.id) == "add_photo")
def add_photo(message: Message):
    data = USER_DATA.get(message.from_user.id, {})
    photo_id = message.photo[-1].file_id if message.photo else None
    add_product(data["category"], data["name"], data["description"],
                data["price"], data["stock"], photo_file_id=photo_id, orderable=1)
    STATE.pop(message.from_user.id, None)
    USER_DATA.pop(message.from_user.id, None)
    bot.send_message(message.chat.id, f"✅ Сорт «{data['name']}» добавлен.")


@bot.callback_query_handler(func=lambda c: c.data == "admin_list")
def admin_list(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID: return
    items = get_products_by_category("strawberry")
    text = "📋 <b>Сорта клубники в каталоге:</b>\n"
    if not items:
        text += "Каталог пуст.\n"
    for p in items:
        text += f"  ID {p['id']}: {p['name']} — {p['price']*10} бун. за 10шт. (ост. {p['stock']})\n"
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode="HTML")


@bot.callback_query_handler(func=lambda c: c.data == "admin_del")
def admin_del_prompt(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID: return
    STATE[call.from_user.id] = "del_id"
    bot.send_message(call.message.chat.id, "Отправьте ID сорта для удаления:")


@bot.message_handler(func=lambda m: STATE.get(m.from_user.id) == "del_id")
def admin_del(message: Message):
    try:
        pid = int(message.text)
    except ValueError:
        bot.send_message(message.chat.id, "Нужен числовой ID.")
        return
    p = get_product(pid)
    if not p:
        bot.send_message(message.chat.id, "Такого ID нет.")
        return
    delete_product(pid)
    STATE.pop(message.from_user.id, None)
    bot.send_message(message.chat.id, f"🗑 Удалён сорт: {p['name']}")

# ============== Обработчик непонятных сообщений ==============
@bot.message_handler(content_types=['text'], func=lambda message: True)
def fallback_handler(message: Message):
    if STATE.get(message.from_user.id) in ["phone", "comment", "address", "add_name", "add_desc", "add_price", "add_stock", "add_photo", "del_id"]:
        return

    bot.send_message(
        message.chat.id,
        "Прости, я пока не понимаю этот запрос 😔\n"
        "Выбери пункт из меню ниже или нажми /help",
        reply_markup=main_menu(message.from_user.id == ADMIN_ID)
    )

# ============== Запуск ==============
if __name__ == "__main__":
    init_db()
    print("Бот запущен...")
    bot.infinity_polling()
