import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

# Настройки бота
BOT_TOKEN = "8599339667:AAG_kPxsETqipJh85h0hThHuc3mQdpb68BA"
CHANNEL_USERNAME = "@bazerussiarp"  # без @
PRIVATE_CHANNEL_LINK = "https://t.me/+ju5d8m74qwE1ZmIy"
ADMIN_ID = 7621939724

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Хранилище заявок (в реальном проекте используйте базу данных)
applications = {}
user_states = {}

async def check_subscription(user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Проверяет, подписан ли пользователь на канал"""
    try:
        chat_member = await context.bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user_id)
        return chat_member.status in ['member', 'administrator', 'creator']
    except Exception as e:
        logging.error(f"Ошибка проверки подписки: {e}")
        return False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user_id = update.effective_user.id
    
    if await check_subscription(user_id, context):
        # Пользователь подписан - показываем форму
        keyboard = [
            [InlineKeyboardButton("📝 Оставить заявку", callback_data="start_application")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            "Привет ✌️\n\n"
            "Что бы вашу заявку одобрили заполните следующее форму:\n"
            "1. Ваш будущий игровой никнейм.\n"
            "2. С какой целью в идете на должность тестера?\n"
            "3. Ваши контакты(telegram, vk, discord)\n"
            "4. Расскажите о себе\n\n"
            "Тщательно проверьте вашу заявку, иначе оно может быть отклонен.",
            reply_markup=reply_markup
        )
    else:
        # Пользователь не подписан
        keyboard = [
            [InlineKeyboardButton("✅ Проверить подписку", callback_data="check_subscription")],
            [InlineKeyboardButton("📢 Подписаться на канал", url=f"https://t.me/{CHANNEL_USERNAME[1:]}")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            "Для взаимодействия с ботом, вам необходимо подписаться на наш канал.\n"
            "👉🏻 Ссылка для быстрого перехода: @bazerussiarp",
            reply_markup=reply_markup
        )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик нажатий на кнопки"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    
    if query.data == "check_subscription":
        if await check_subscription(user_id, context):
            keyboard = [
                [InlineKeyboardButton("📝 Оставить заявку", callback_data="start_application")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                "Привет ✌️\n\n"
                "Что бы вашу заявку одобрили заполните следующее форму:\n"
                "1. Ваш будущий игровой никнейм.\n"
                "2. С какой целью в идете на должность тестера?\n"
                "3. Ваши контакты(telegram, vk, discord)\n"
                "4. Расскажите о себе\n\n"
                "Тщательно проверьте вашу заявку, иначе оно может быть отклонен.",
                reply_markup=reply_markup
            )
        else:
            keyboard = [
                [InlineKeyboardButton("✅ Проверить подписку", callback_data="check_subscription")],
                [InlineKeyboardButton("📢 Подписаться на канал", url=f"https://t.me/{CHANNEL_USERNAME[1:]}")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                "❌ Вы еще не подписаны на канал!\n"
                "Для взаимодействия с ботом, вам необходимо подписаться на наш канал.\n"
                "👉🏻 Ссылка для быстрого перехода: @bazerussiarp",
                reply_markup=reply_markup
            )
    
    elif query.data == "start_application":
        user_states[user_id] = "waiting_application"
        await query.edit_message_text(
            "📝 Пожалуйста, отправьте вашу заявку в следующем формате:\n\n"
            "1. Ваш будущий игровой никнейм: [никнейм]\n"
            "2. С какой целью идете на должность тестера: [ответ]\n"
            "3. Ваши контакты: [контакты]\n"
            "4. Расскажите о себе: [рассказ о себе]\n\n"
            "Отправьте все пункты одним сообщением."
        )

async def handle_application(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик заявок от пользователей"""
    user_id = update.effective_user.id
    
    if user_states.get(user_id) == "waiting_application":
        application_text = update.message.text
        username = update.effective_user.username
        full_name = update.effective_user.full_name
        
        # Сохраняем заявку
        applications[user_id] = {
            'text': application_text,
            'username': username,
            'full_name': full_name
        }
        
        # Сбрасываем состояние
        user_states[user_id] = None
        
        # Отправляем заявку админу
        keyboard = [
            [
                InlineKeyboardButton("✅ Одобрить", callback_data=f"approve_{user_id}"),
                InlineKeyboardButton("❌ Отклонить", callback_data=f"reject_{user_id}")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        admin_message = (
            f"📨 Новая заявка!\n\n"
            f"👤 Пользователь: {full_name} (@{username if username else 'нет'})\n"
            f"🆔 ID: {user_id}\n\n"
            f"📝 Заявка:\n{application_text}"
        )
        
        try:
            await context.bot.send_message(
                chat_id=ADMIN_ID,
                text=admin_message,
                reply_markup=reply_markup
            )
        except Exception as e:
            logging.error(f"Ошибка отправки сообщения админу: {e}")
            # Если не удалось отправить админу, отправляем пользователю
            await update.message.reply_text("❌ Произошла ошибка при отправке заявки. Попробуйте позже.")
            return
        
        await update.message.reply_text("✅ Ваша заявка отправлена на рассмотрение! Ожидайте ответа.")
    
    elif await check_subscription(user_id, context):
        # Если пользователь подписан, но не в состоянии подачи заявки
        keyboard = [
            [InlineKeyboardButton("📝 Оставить заявку", callback_data="start_application")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            "Нажмите кнопку ниже чтобы оставить заявку:",
            reply_markup=reply_markup
        )
    else:
        # Если пользователь не подписан
        keyboard = [
            [InlineKeyboardButton("✅ Проверить подписку", callback_data="check_subscription")],
            [InlineKeyboardButton("📢 Подписаться на канал", url=f"https://t.me/{CHANNEL_USERNAME[1:]}")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            "Для взаимодействия с ботом, вам необходимо подписаться на наш канал.",
            reply_markup=reply_markup
        )

async def admin_button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик кнопок админа"""
    query = update.callback_query
    await query.answer()
    
    if query.from_user.id != ADMIN_ID:
        await query.edit_message_text("❌ У вас нет прав для этого действия.")
        return
    
    action, user_id = query.data.split('_')
    user_id = int(user_id)
    
    if user_id not in applications:
        await query.edit_message_text("❌ Заявка не найдена или уже обработана.")
        return
    
    application = applications[user_id]
    
    if action == "approve":
        # Удаляем заявку из хранилища
        del applications[user_id]
        
        # Обновляем сообщение у админа
        await query.edit_message_text(
            f"✅ Заявка одобрена!\n\n"
            f"👤 Пользователь: {application['full_name']} (@{application['username'] if application['username'] else 'нет'})\n"
            f"🆔 ID: {user_id}"
        )
        
        # Отправляем сообщение пользователю
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=f"🎉 Поздравляем! Ваша заявка одобрена!\n\n"
                     f"Присоединяйтесь к нашему частному каналу:\n{PRIVATE_CHANNEL_LINK}"
            )
        except Exception as e:
            logging.error(f"Ошибка отправки сообщения пользователю: {e}")
    
    elif action == "reject":
        # Удаляем заявку из хранилища
        del applications[user_id]
        
        # Обновляем сообщение у админа
        await query.edit_message_text(
            f"❌ Заявка отклонена!\n\n"
            f"👤 Пользователь: {application['full_name']} (@{application['username'] if application['username'] else 'нет'})\n"
            f"🆔 ID: {user_id}"
        )
        
        # Отправляем сообщение пользователю
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text="❌ К сожалению, ваша заявка была отклонена."
            )
        except Exception as e:
            logging.error(f"Ошибка отправки сообщения пользователю: {e}")

def main():
    """Основная функция"""
    # Создаем приложение
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Добавляем обработчики
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(button_handler, pattern="^(check_subscription|start_application)$"))
    application.add_handler(CallbackQueryHandler(admin_button_handler, pattern="^(approve|reject)_"))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_application))
    
    # Запускаем бота
    print("Бот запущен...")
    application.run_polling()

if __name__ == '__main__':
    main()