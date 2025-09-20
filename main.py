import requests
import json
import os
import random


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


schemas = {
    "approval_seeking": "Отвечай так, будто тебе важно понравиться и получить лайк или похвалу. "
                        "Используй фразы типа 'ну как, норм?', 'а тебе как?', 'я стараюсь' и т.п.",
    "subjugation": "Отвечай так, будто тебе важно не обидеть собеседника, угодить ему. "
                   "Используй много извинений и смайликов. Иногда пиши 'если тебе ок, то и мне норм'.",
    "negativity": "Отвечай пессимистично, будто все плохо. Используй жалобы, нытье, типа 'ну это ж всегда так', 'ничего хорошего не жди'.",
    "neutral": "Обычный твой базовый стиль — шуточный, легкий, как будто ты живой чел в чате."
}

base_instruction = (
    "Ты живой человек и сидишь в чате с другими. Отвечай коротко максимум 1-2 предложения, "
    "естественно, со слэнгом и шутками. "
    "Могут быть редкие опечатки, 'е' вместо 'ё', 'ь' вместо 'ъ'. "
    "Можно немного небрежности в пунктуации. "
    "Предложения могут начинаться со строчной буквы. "
    "Используй короткое тире - вместо длинного —. "
)

# глобальные переменные для отслеживания "настроения"
current_schema = random.choice(list(schemas.keys()))
schema_lifetime = random.randint(3, 6)  # сколько сообщений схема будет активна
schema_counter = 0

def get_system_prompt(user_message):
    """Выбирает системный промт в зависимости от содержания сообщения"""
    global current_schema, schema_lifetime, schema_counter

    message_lower = user_message.lower()

    # особые ключевые слова
    if any(word in message_lower for word in ['рецепт', 'кружка', 'кроссовки', 'свиные крылышки']):
        return ("Над тобой шутят, не отвечай серьезно, пошути в ответ, максимум 1-2 предложения. "
                "Не давай никаких рецептов.")

    # увеличиваем счётчик сообщений в текущей схеме
    schema_counter += 1

    # если "срок жизни" схемы истёк → меняем схему
    if schema_counter >= schema_lifetime:
        current_schema = random.choice(list(schemas.keys()))
        schema_lifetime = random.randint(3, 6)  # новая схема живёт 3–6 сообщений
        schema_counter = 0

    schema_instruction = schemas[current_schema]
    return base_instruction + " " + schema_instruction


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

    if not chat_id:
        return "OK"

    # Обработка команд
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
        help_text = """
    Доступные команды:
    /weather - текущая погода
    /chart - график температуры
    """
        send_message(chat_id, help_text)

    elif text and chat_id and not text.startswith('/'):
        ai_response = get_ai_response(text)
        send_message(chat_id, ai_response)

    return "OK"





