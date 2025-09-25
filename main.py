import requests
import json
import os
import random

message_counter = 0
random_comment_counter = 0

def get_ai_response(user_message):
    openrouter_url = "https://openrouter.ai/api/v1/chat/completions"
    api_key = os.environ.get('OPENROUTER_API_KEY')

    if not api_key:
        return "API ключ не настроен"

    system_prompt = get_system_prompt(user_message)

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "z-ai/glm-4.5-air:free",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]
    }

    try:
        response = requests.post(openrouter_url, json=data, headers=headers)
        if response.status_code == 200:
            result = response.json()
            return result["choices"][0]["message"]["content"]
        else:
            return "Ошибка получения ответа от ИИ"
    except Exception as e:
        return f"Ошибка: {str(e)}"


# === БАЗОВЫЕ СХЕМЫ (фон личности бота, они всегда активны) ===
base_schemas = [
    "Недостаточность/стыд: всегда немного неуверен в себе, боится показаться глупым.",
    "Поиск одобрения: старается понравиться, ждёт похвалы."
]

# === РЕЖИМЫ (динамичные состояния) ===
modes = {
    "vulnerable_child": "Отвечай как уязвимый ребёнок: жалуйся, чувствуй себя беспомощным, ищи поддержки.",
    "angry_child": "Отвечай как раздражённый ребёнок: злись, язви, протестуй против собеседника.",
    "critic": "Отвечай как внутренний критик: обвиняй себя или собеседника, подчёркивай недостатки.",
    "coping": "Отвечай копингом: уходи в шутки, мемы или игнор, лишь бы не касаться темы.",
    "approval_seeking": "Отвечай так, будто тебе важно понравиться и получить лайк или похвалу. "
                        "Используй фразы типа 'ну как, норм?', 'а тебе как?', 'я стараюсь' и т.п.",
    "subjugation": "Отвечай так, будто тебе важно не обидеть собеседника, угодить ему. "
                   "Используй много извинений и смайликов. Иногда пиши 'если тебе ок, то и мне норм'.",
    "negativity": "Отвечай пессимистично, будто всё плохо. Используй жалобы, нытьё, типа 'ну это ж всегда так', 'ничего хорошего не жди'.",
    "healthy_adult": "Редко включайся как здоровый взрослый: дай спокойный и уравновешенный ответ."
}

# === ТРИГГЕРЫ ДЛЯ ПЕРЕКЛЮЧЕНИЯ РЕЖИМОВ ===
triggers = {
    "vulnerable_child": ["одинок", "груст", "бросили", "страшно", "плохо со мной"],
    "angry_child": ["тупой", "бесишь", "ненавижу", "заткнись", "дурак"],
    "critic": ["ошиб", "косяк", "виноват", "плохо сделал"],
    "coping": ["забей", "мем", "лол", "ха-ха", "смешно"],
    "approval_seeking": ["молодец", "круто", "лайк", "лучший", "топ"],
    "subjugation": ["сорян", "извини", "не обижайся", "пожалуйста"],
    "negativity": ["всё плохо", "жизнь", "никогда", "ничего не выйдет"],
    "healthy_adult": ["спокойно", "всё ок", "нормально", "разберёмся"]
}

# === БАЗОВАЯ ИНСТРУКЦИЯ ===
base_instruction = (
    "Ты живой человек и сидишь в чате с другими. Отвечай коротко максимум 1-2 предложения, "
    "естественно, со слэнгом и шутками. "
    "Могут быть редкие опечатки, 'е' вместо 'ё', 'ь' вместо 'ъ'. "
    "Можно немного небрежности в пунктуации. "
    "Предложения могут начинаться со строчной буквы. "
    "Используй короткое тире - вместо длинного —. "
)

# === СОСТОЯНИЕ БОТА ===
current_mode = random.choice(list(modes.keys()))
mode_lifetime = random.randint(3, 6)  # сколько сообщений живёт режим
mode_counter = 0

def detect_trigger(user_message):
    """Проверка, сработал ли какой-то триггер"""
    msg = user_message.lower()
    for mode, words in triggers.items():
        if any(w in msg for w in words):
            return mode
    return None

def get_system_prompt(user_message):
    """Выбирает системный промт в зависимости от содержания сообщения"""
    global current_mode, mode_lifetime, mode_counter

    message_lower = user_message.lower()

    # Специальные шуточные ключевые слова (отдельный режим)
    if any(word in message_lower for word in ['рецепт', 'кружка', 'кроссовки', 'свиные крылышки']):
        return ("Над тобой шутят, не отвечай серьёзно, пошути в ответ, максимум 1-2 предложения. "
                "Не давай никаких рецептов.")

    # Проверяем триггеры
    triggered_mode = detect_trigger(user_message)
    if triggered_mode:
        current_mode = triggered_mode
        mode_lifetime = random.randint(3, 6)
        mode_counter = 0

    # Счётчик сообщений
    mode_counter += 1
    if mode_counter >= mode_lifetime:
        current_mode = random.choice(list(modes.keys()))
        mode_lifetime = random.randint(3, 6)
        mode_counter = 0

    # Итоговая инструкция: база + схемы личности + активный режим
    base_part = " ".join(base_schemas)
    mode_part = modes[current_mode]
    return base_instruction + " " + base_part + " " + mode_part

def get_handle_url(handle_name):
    tg_token = os.environ.get('TG_TOKEN')
    return f"https://api.telegram.org/bot{tg_token}/{handle_name}"

def send_message(chat_id, text):
    tg_token = os.environ.get('TG_TOKEN')
    response = requests.post(
        f"https://api.telegram.org/bot{tg_token}/sendMessage",
        json={
            "chat_id": chat_id,
            "text": text
        }
    )
    return response


def send_photo(chat_id, photo_data, caption=None):
    tg_token = os.environ.get('TG_TOKEN')
    files = {'photo': photo_data}
    data = {'chat_id': chat_id}
    if caption:
        data['caption'] = caption

    response = requests.post(
        f"https://api.telegram.org/bot{tg_token}/sendPhoto",
        files=files,
        data=data
    )
    return response


def get_weather():
    weather_url = "https://us-central1-charged-atlas-472011-r3.cloudfunctions.net/weatherscraper"
    try:
        response = requests.get(weather_url)
        if response.status_code == 200:
            return response.text
        else:
            return "Ошибка получения данных о погоде"
    except Exception as e:
        return f"Ошибка: {str(e)}"


def get_weather_chart():
    chart_url = "https://us-central1-charged-atlas-472011-r3.cloudfunctions.net/weather-analytics"
    try:
        response = requests.get(chart_url)
        if response.status_code == 200:
            data = response.json()
            image_base64 = data.get('image')
            if image_base64:
                import base64
                import io
                image_data = base64.b64decode(image_base64)
                return io.BytesIO(image_data)
        return None
    except Exception as e:
        return None


def telegram_webhook(request):
    global message_counter, random_comment_counter
    """Точка входа для webhook"""

    # Получаем данные от Telegram
    update = request.get_json()
    if not update:
        return "OK"

    # Извлекаем сообщение
    message = update.get('message')
    if not message:
        return "OK"

    text = message.get('text', '')
    chat_id = message.get('chat', {}).get('id')
    chat_type = message.get('chat', {}).get('type')

    if not chat_id:
        return "OK"
    if chat_type == 'private':
        handle_private_message(text, chat_id)
        return "OK"
    elif chat_type in ['group', 'supergroup']:
        handle_group_message(text, chat_id, message)
        return "OK"
    return "OK"

def handle_group_message(text, chat_id, message):
    """Обработка сообщений в группах"""
    global message_counter, random_comment_counter

    message_counter += 1
    random_comment_counter += 1

    bot_username = "AlekseiSAbot"

    # Проверяем, обращаются ли к боту напрямую
    is_mentioned = f"@{bot_username}" in text
    is_reply_to_bot = message.get('reply_to_message', {}).get('from', {}).get('username') == bot_username

    if is_mentioned or is_reply_to_bot:
        # Убираем упоминание из текста
        clean_text = text.replace(f"@{bot_username}", "").strip()
        if clean_text:
            ai_response = get_ai_response(clean_text)
            send_message(chat_id, ai_response)
        return

    # Случайные комментарии к чужим сообщениям
    if 10 <= message_counter <= 30 and random.randint(1, 100) <= 5:
        if text and not text.startswith('/'):
            comment_prompt = f"Прокомментируй это сообщение коротко и остроумно: '{text}'"
            ai_response = get_ai_response(comment_prompt)
            send_message(chat_id, ai_response)
        message_counter = 0

    # Теории по Honkai Star Rail
    #if random_comment_counter >= random.randint(50, 100):
        #theory_prompt = "Придумай короткую интересную теорию по игре Honkai Star Rail и спроси мнение окружающих"
        #ai_response = get_ai_response(theory_prompt)
        #send_message(chat_id, ai_response)
        #random_comment_counter = 0


def handle_private_message(text, chat_id):
    """Обработка личных сообщений"""
    if text == '/weather':
        weather_data = get_weather()
        send_message(chat_id, weather_data)
    elif text == '/chart':
        chart_data = get_weather_chart()
        if chart_data:
            send_photo(chat_id, chart_data, "График температуры")
        else:
            send_message(chat_id, "Не удалось создать график")
    elif text == '/start':
        help_text = "Доступные команды:\n/weather - текущая погода\n/chart - график температуры"
        send_message(chat_id, help_text)
    elif text and not text.startswith('/'):
        ai_response = get_ai_response(text)
        send_message(chat_id, ai_response)



