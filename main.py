import mysql.connector
from telebot import TeleBot, types
import os
import requests

# Подключение к MySQL
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="shop"
)
cursor = db.cursor()

# Токен вашего Телеграм-бота
TOKEN = '8126088273:AAF5eYjpVzVDBQi__B39j2ScND2kdbcINgo'
bot = TeleBot(TOKEN)

#################
# Функция для проверки роли и регистрации пользователя
#################
def check_role_and_register(user_id):
    """Проверяет роль пользователя и регистрирует, если необходимо."""
    cursor.execute("SELECT * FROM users WHERE TG_id=%s", (user_id,))
    result = cursor.fetchall()
    
    if len(result) > 0:
        # Пользователь существует, возвращаем его роль
        return result[0][5]
    else:
        # Регистрация нового пользователя начинается тут
        msg = bot.send_message(user_id, "📝 Привет. Мы не нашли тебя в нашей базе. Давай знакомиться. Мы находимся по адресу Московское шоссе, дом 77. К нам можно прийти в любое время с 10 утра до 20 часов вечера и подобрать инструмент на любой вкус. Теперь давай познакомимся с тобой. Для начала введите вашу фамилию:")
        bot.register_next_step_handler(msg, register_new_user, user_id=user_id)
        return None

def register_new_user(message, user_id):
    surname = message.text.strip()
    msg = bot.send_message(user_id, "📌 Введите ваше имя:")
    bot.register_next_step_handler(msg, lambda m: continue_registration(m, surname))

def continue_registration(message, surname):
    first_name = message.text.strip()
    msg = bot.send_message(message.chat.id, "📞 Введите ваш номер телефона:")
    bot.register_next_step_handler(msg, lambda m: complete_registration(m, surname, first_name))

def complete_registration(message, surname, first_name):
    phone = message.text.strip()
    tg_id = str(message.chat.id)
    
    insert_query = """
    INSERT INTO users (Surname, Name, Phone, TG_id, Role) VALUES (%s, %s, %s, %s, 'buyer');
    """
    values = (surname, first_name, phone, tg_id)
    cursor.execute(insert_query, values)
    db.commit()
    
    bot.send_message(tg_id, "🎉 Регистрация успешно завершена! Теперь вы можете пользоваться функциями бота.")

    start_menu(message)

#################
# Общий обработчик команды /start
#################
@bot.message_handler(commands=['start'])
def start(message):
    role = check_role_and_register(message.chat.id)
    if role is None:
        return  # Регистрация началась, ждем завершения
    bot.reply_to(message, "😊 Привет! Я бот для управления музыкальными инструментами.")

    start_menu(message)

#################
# Обработчик запуска основного меню (/start_menu)
#################
@bot.message_handler(commands=['start_menu'])
def start_menu(message):
    role = check_role_and_register(message.chat.id)
    if role is None:
        return  # Регистрация началась, ждем завершения
    
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    
    if role == 'buyer':
        btn_catalog = types.KeyboardButton('📚 Просмотреть каталог')
        btn_make_order = types.KeyboardButton('🛒 Сделать заказ')
        btn_contact_shop = types.KeyboardButton('📬 Связаться с магазином')
        markup.add(btn_catalog, btn_make_order, btn_contact_shop)
    elif role == 'admin':
        btn_view_orders = types.KeyboardButton('📋 Просмотреть заказы')
        btn_add_instrument = types.KeyboardButton('✨ Добавить инструмент')
        btn_remove_instrument = types.KeyboardButton('❌ Удалить инструмент')
        btn_catalog = types.KeyboardButton('📚 Просмотреть каталог')
        btn_send_message = types.KeyboardButton('📱Отправить сообщение покупателю')
        markup.add(btn_view_orders, btn_add_instrument, btn_remove_instrument, btn_catalog, btn_send_message)
    
    bot.send_message(message.chat.id, "🎯 Добро пожаловать в главное меню:", reply_markup=markup)

#################
# Обработчик добавления инструмента
#################
@bot.message_handler(func=lambda m: m.text == '✨ Добавить инструмент')
def add_instrument(message):
    role = check_role_and_register(message.chat.id)
    if role is None or role != 'admin':
        bot.send_message(message.chat.id, "Только администратор 👮‍♂️ может добавлять инструменты.")
        return
    
    msg = bot.send_message(message.chat.id, "🔍 Введите название инструмента:")
    bot.register_next_step_handler(msg, process_instrument_name)

def process_instrument_name(message):
    instrument_name = message.text.strip()
    msg = bot.send_message(message.chat.id, "⚙️ Введите тип инструмента:")
    bot.register_next_step_handler(msg, process_instrument_type, instrument_name=instrument_name)

def process_instrument_type(message, instrument_name):
    instrument_type = message.text.strip()
    msg = bot.send_message(message.chat.id, "🖼 Прикрепите фотографию инструмента:")
    bot.register_next_step_handler(msg, process_instrument_image, instrument_name=instrument_name, instrument_type=instrument_type)

def process_instrument_image(message, instrument_name, instrument_type):
    # Ожидаем от пользователя ссылку на изображение
    link = message.text.strip()  # Берем текст сообщения как ссылку
    
    # Переходим к следующему этапу — вводу описания инструмента
    msg = bot.send_message(message.chat.id, "📝 Введите описание инструмента:")
    bot.register_next_step_handler(msg, process_instrument_description, instrument_name=instrument_name, instrument_type=instrument_type, image_link=link)

def process_instrument_description(message, instrument_name, instrument_type, image_link):
    description = message.text.strip()
    
    # Добавляем инструмент в базу данных с ссылкой на изображение
    insert_query = """
    INSERT INTO instruments (Name, Type, Image, Description) VALUES (%s, %s, %s, %s);
    """
    values = (instrument_name, instrument_type, image_link, description)
    cursor.execute(insert_query, values)
    db.commit()
    
    bot.send_message(message.chat.id, f"✅ Товар '{instrument_name}' успешно добавлен.")

#################
# Обработчик удаления инструмента
#################
@bot.message_handler(func=lambda m: m.text == '❌ Удалить инструмент')
def delete_instrument(message):
    role = check_role_and_register(message.chat.id)
    if role is None or role != 'admin':
        bot.send_message(message.chat.id, "Только администратор 👮‍♂️ может удалять инструменты.")
        return
    
    cursor.execute("SELECT id_instrument, Name, Type FROM instruments")
    results = cursor.fetchall()
    
    if not results:
        bot.send_message(message.chat.id, "Нет инструментов для удаления.")
        return
    
    markup = types.InlineKeyboardMarkup(row_width=1)
    for row in results:
        button = types.InlineKeyboardButton(text=f'{row[1]}, Тип: {row[2]}', callback_data=f'instrument_del_{row[0]}')
        markup.add(button)
    
    bot.send_message(message.chat.id, "Выберите инструмент для удаления:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('instrument_del_'))  # новый обработчик для выбора инструмента
def confirm_delete(call):
    instrument_id = int(call.data.split('_')[2])  # получаем правильный ID инструмента
    
    cursor.execute(f"SELECT Name, Type, Description FROM instruments WHERE id_instrument={instrument_id}")
    result = cursor.fetchone()
    
    if not result:
        bot.answer_callback_query(call.id, text="Такой инструмент больше не доступен.", show_alert=True)
        return
    
    name, type_, desc = result
    
    markup_confirm = types.InlineKeyboardMarkup(row_width=2)
    del_button = types.InlineKeyboardButton(text='Удалить ❗', callback_data=f'final_del_{instrument_id}')  # новая кнопка подтверждения
    cancel_button = types.InlineKeyboardButton(text='Отмена ✖️', callback_data='cancel')
    markup_confirm.add(del_button, cancel_button)
    
    card_text = f"""
Название: {name}
Тип: {type_}
Описание: {desc}
    """
    
    bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text=card_text, reply_markup=markup_confirm)

@bot.callback_query_handler(func=lambda call: call.data.startswith('final_del_'))  # финальный обработчик удаления
def final_delete(call):
    instrument_id = int(call.data.split('_')[2])
    
    cursor.execute(f'DELETE FROM instruments WHERE id_instrument={instrument_id}')
    db.commit()
    
    bot.answer_callback_query(call.id, text="Инструмент удалён.", show_alert=True)
    start_menu(call.message)

@bot.callback_query_handler(func=lambda call: call.data == 'cancel')
def cancel_deletion(call):
    bot.answer_callback_query(call.id, text="Удаление отменено.", show_alert=True)
    start_menu(call.message)
#################
# Просмотр заказов
#################
@bot.message_handler(func=lambda m: m.text == '📋 Просмотреть заказы')
def view_orders(message):
    role = check_role_and_register(message.chat.id)
    if role is None or role != 'admin':
        bot.send_message(message.chat.id, "Только администратор 👮‍♂️ может просматривать заказы.")
        return
    
    cursor.execute("""
    SELECT orders.id_order, users.Surname, users.Name, instruments.Name AS Instrument_Name, orders.Date
    FROM orders
    JOIN users ON orders.id_user = users.id_user
    JOIN instruments ON orders.id_instrument = instruments.id_instrument
    """)
    results = cursor.fetchall()
    
    if not results:
        bot.send_message(message.chat.id, "Нет заказов для просмотра.")
        return
    
    markup = types.InlineKeyboardMarkup(row_width=1)
    for order in results:
        button = types.InlineKeyboardButton(text=f'Заказ №{order[0]}, Клиент: {order[1]} {order[2]}, Инструмент: {order[3]}, Дата: {order[4]}', callback_data=f'view_order_{order[0]}')
        markup.add(button)
    
    bot.send_message(message.chat.id, "Выберите заказ для просмотра:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('view_order_'))
def view_specific_order(call):
    order_id = int(call.data.split('_')[2])
    
    cursor.execute("""
    SELECT orders.id_order, users.Surname, users.Name, instruments.Name AS Instrument_Name, orders.Date
    FROM orders
    JOIN users ON orders.id_user = users.id_user
    JOIN instruments ON orders.id_instrument = instruments.id_instrument
    WHERE orders.id_order=%s""", (order_id,))
    result = cursor.fetchone()
    
    if not result:
        bot.answer_callback_query(call.id, text="Такой заказ больше не доступен.", show_alert=True)
        return
    
    card_text = f"""
Заказ №{result[0]}
Клиент: {result[1]} {result[2]}
Инструмент: {result[3]}
Дата заказа: {result[4]}
    """
    
    bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text=card_text)
    start_menu(call.message)

#################
# Просмотр каталога инструментов
#################
@bot.message_handler(func=lambda m: m.text == '📚 Просмотреть каталог')
def view_catalog(message):
    role = check_role_and_register(message.chat.id)
    if role is None:
        return  # Регистрация началась, ждем завершения
    
    cursor.execute("SELECT id_instrument, Name, Type FROM instruments")
    results = cursor.fetchall()
    
    if not results:
        bot.send_message(message.chat.id, "Каталог пуст.")
        return
    
    markup = types.InlineKeyboardMarkup(row_width=1)
    for row in results:
        button = types.InlineKeyboardButton(text=f'{row[1]}, Тип: {row[2]}', callback_data=f'show_instrument_{row[0]}')
        markup.add(button)
    
    back_button = types.InlineKeyboardButton(text='Назад в меню ↩️', callback_data='back_to_start')
    markup.add(back_button)
    
    bot.send_message(message.chat.id, "Выберите инструмент из каталога:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('show_instrument_'))
def show_instrument(call):
    instrument_id = int(call.data.split('_')[2])
    
    cursor.execute(f"SELECT Name, Type, Image, Description FROM instruments WHERE id_instrument={instrument_id}")
    result = cursor.fetchone()
    
    if not result:
        bot.answer_callback_query(call.id, text="Такой инструмент больше не доступен.", show_alert=True)
        return
    
    name, type_, image_link, description = result
    
    # Создаем описание товара с указанием ссылки на изображение
    caption = f"""
Название: {name}
Тип: {type_}
Ссылка на изображение: {image_link}
Описание: {description}
    """
    
    # Отправляем текстовое сообщение с описанием инструмента
    bot.send_message(call.message.chat.id, caption)
    
    # Возвращаемся обратно в меню
    markup = types.InlineKeyboardMarkup(row_width=1)
    back_button = types.InlineKeyboardButton(text='Вернуться в меню ↩️', callback_data='back_to_start')
    markup.add(back_button)
    bot.send_message(call.message.chat.id, "Что-то ещё?", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == 'back_to_start')
def back_to_start(call):
    start_menu(call.message)

#################
# Оформление заказа
#################
@bot.message_handler(func=lambda m: m.text == '🛒 Сделать заказ')
def place_order(message):
    role = check_role_and_register(message.chat.id)
    if role is None:
        return  # Регистрация началась, ждем завершения
    
    cursor.execute("SELECT id_instrument, Name, Type FROM instruments")
    results = cursor.fetchall()
    
    if not results:
        bot.send_message(message.chat.id, "Каталог пуст.")
        return
    
    markup = types.InlineKeyboardMarkup(row_width=1)
    for row in results:
        button = types.InlineKeyboardButton(text=f'{row[1]}, Тип: {row[2]}', callback_data=f'choose_instrument_{row[0]}')
        markup.add(button)
    
    bot.send_message(message.chat.id, "Выберите инструмент для заказа:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('choose_instrument_'))
def choose_instrument(call):
    instrument_id = int(call.data.split('_')[2])
    
    cursor.execute(f"SELECT Name, Type, Image, Description FROM instruments WHERE id_instrument={instrument_id}")
    result = cursor.fetchone()
    
    if not result:
        bot.answer_callback_query(call.id, text="Такой инструмент больше не доступен.", show_alert=True)
        return
    
    name, type_, image_link, description = result
    
    # Формируем описание товара вместе с ссылкой на картинку
    caption = f"""
Название: {name}
Тип: {type_}
Ссылка на изображение: {image_link}
Описание: {description}
    """
    
    # Отображаем пользователю информацию о товаре без попыток конвертации изображения
    bot.send_message(call.message.chat.id, caption)
    
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    yes_button = types.InlineKeyboardButton(text='Оформить ✅', callback_data=f'place_order_{instrument_id}')
    no_button = types.InlineKeyboardButton(text='Другой инструмент 🔄', callback_data='other_instrument')
    keyboard.add(yes_button, no_button)
    
    bot.send_message(call.message.chat.id, "Хотите оформить заказ на этот инструмент?", reply_markup=keyboard)

@bot.callback_query_handler(func=lambda call: call.data.startswith('place_order_'))
def finalize_order(call):
    instrument_id = int(call.data.split('_')[2])
    
    cursor.execute(f"SELECT id_user FROM users WHERE TG_id='{call.message.chat.id}'")
    user_result = cursor.fetchone()
    user_id = user_result[0] if user_result else None
    
    insert_query = """
    INSERT INTO orders (id_user, id_instrument, Date) VALUES (%s, %s, CURDATE());
    """
    values = (user_id, instrument_id)
    cursor.execute(insert_query, values)
    db.commit()
    
    cursor.execute("SELECT TG_id FROM users WHERE Role='admin'")
    admin_tg_ids = cursor.fetchall()
    
    for admin_tg_id in admin_tg_ids:
        bot.send_message(admin_tg_id[0], f"Новый заказ от пользователя {user_id}.")
    
    bot.answer_callback_query(call.id, text="Ваш заказ успешно оформлен! 😃", show_alert=True)
    start_menu(call.message)

@bot.callback_query_handler(func=lambda call: call.data == 'other_instrument')
def other_instrument(call):
    place_order(call.message)

#################
# Чат с магазином (Buyer → Admin)
#################
@bot.message_handler(func=lambda m: m.text == '📬 Связаться с магазином')
def contact_shop(message):
    role = check_role_and_register(message.chat.id)
    if role is None or role != 'buyer':
        bot.send_message(message.chat.id, "Эта команда доступна только покупателям.")
        return
    
    msg = bot.send_message(message.chat.id, "Напишите ваше сообщение магазину:")
    bot.register_next_step_handler(msg, send_message_to_admins)

def send_message_to_admins(message):
    cursor.execute("SELECT TG_id FROM users WHERE Role='admin'")
    admin_tg_ids = cursor.fetchall()
    
    for admin_tg_id in admin_tg_ids:
        bot.send_message(admin_tg_id[0], f"Пользователь {message.from_user.first_name} {message.from_user.last_name} прислал новое сообщение: {message.text}")
    
    bot.send_message(message.chat.id, "Сообщение отправлено администрации магазина!")

#################
# Чат с покупателями (Admin → Buyers)
#################
#################
# Выбор покупателя для отправки сообщения
#################
@bot.message_handler(func=lambda m: m.text == '📱Отправить сообщение покупателю')
def select_buyer(message):
    role = check_role_and_register(message.chat.id)
    if role is None or role != 'admin':
        bot.send_message(message.chat.id, "Эта команда доступна только администраторам.")
        return
    
    cursor.execute("SELECT id_user, Surname, Name FROM users WHERE Role='buyer'")
    buyers = cursor.fetchall()
    
    if not buyers:
        bot.send_message(message.chat.id, "Нет зарегистрированных покупателей.")
        return
    
    markup = types.InlineKeyboardMarkup(row_width=1)
    for buyer in buyers:
        button = types.InlineKeyboardButton(text=f"{buyer[1]} {buyer[2]}", callback_data=f'select_buyer_{buyer[0]}')
        markup.add(button)
    
    bot.send_message(message.chat.id, "Выберите покупателя для отправки сообщения:", reply_markup=markup)

#################
# Подготовка отправки сообщения покупателю
#################
@bot.callback_query_handler(func=lambda call: call.data.startswith('select_buyer_'))
def prepare_send_message(call):
    buyer_id = int(call.data.split('_')[2])
    
    cursor.execute("SELECT Surname, Name, TG_id FROM users WHERE id_user=%s", (buyer_id,))
    result = cursor.fetchone()
    surname, name, buyer_tg_id = result
    
    full_name = f"{surname} {name}"
    
    msg = bot.send_message(call.message.chat.id, f"Введите сообщение для покупателя ({full_name}):")
    bot.register_next_step_handler(msg, send_message_to_buyer, buyer_tg_id=buyer_tg_id, full_name=full_name)

#################
# Окончательная отправка сообщения покупателю
#################
def send_message_to_buyer(message, buyer_tg_id, full_name):
    confirmation_markup = types.InlineKeyboardMarkup(row_width=2)
    confirm_button = types.InlineKeyboardButton(text='Подтвердить ✅', callback_data=f'confirm_send_{buyer_tg_id}_{message.text}')
    cancel_button = types.InlineKeyboardButton(text='Отменить ✖️', callback_data='cancel_send')
    confirmation_markup.add(confirm_button, cancel_button)
    
    bot.send_message(message.chat.id, f"Вы уверены, что хотите отправить следующее сообщение покупателю?\n\n{buyer_tg_id}: {full_name}\nСообщение: {message.text}", reply_markup=confirmation_markup)

#################
# Подтверждение отправки сообщения покупателю
#################
@bot.callback_query_handler(func=lambda call: call.data.startswith('confirm_send_'))
def confirmed_send(call):
    data_parts = call.data.split('_')
    buyer_tg_id = data_parts[2]
    message_text = '_'.join(data_parts[3:])
    
    bot.send_message(buyer_tg_id, f"Вам пришло новое сообщение от администрации: {message_text}")
    bot.answer_callback_query(call.id, text="Сообщение успешно отправлено покупателю.", show_alert=True)
    start_menu(call.message)

#################
# Отмена отправки сообщения
#################
@bot.callback_query_handler(func=lambda call: call.data == 'cancel_send')
def canceled_send(call):
    bot.answer_callback_query(call.id, text="Отправка сообщения отменена.", show_alert=True)
    start_menu(call.message)

#################
# Запуск бота
#################
if __name__ == "__main__":
    print("🚀 Бот запущен")
    bot.polling(none_stop=True)