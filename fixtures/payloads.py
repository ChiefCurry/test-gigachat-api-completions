"""
fixtures/payloads.py
Тестовые данные (payloads) для запросов к POST /chat/completions.
"""
import os

MODEL = os.getenv("GIGACHAT_MODEL", "GigaChat")

# ───────────────────────────────────────────────
# Позитивные payload-ы
# ───────────────────────────────────────────────

MINIMAL_REQUEST = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Привет! Как дела?"}
    ],
}

DIALOG_REQUEST = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Как тебя зовут?"},
        {"role": "assistant", "content": "Меня зовут GigaChat."},
        {"role": "user", "content": "А кто тебя создал?"},
    ],
}

WITH_SYSTEM_ROLE = {
    "model": MODEL,
    "messages": [
        {"role": "system", "content": "Ты — полезный помощник, отвечай кратко."},
        {"role": "user", "content": "Что такое Python?"},
    ],
}

WITH_TEMPERATURE = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Придумай одно слово."}
    ],
    "temperature": 0.5,
}

WITH_MAX_TOKENS = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Расскажи историю."}
    ],
    "max_tokens": 50,
}

WITH_TOP_P = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Назови столицу России."}
    ],
    "top_p": 0.9,
}

WITH_REPETITION_PENALTY = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Перечисли три фрукта."}
    ],
    "repetition_penalty": 1.2,
}

WITH_ALL_OPTIONAL_PARAMS = {
    "model": MODEL,
    "messages": [
        {"role": "system", "content": "Отвечай на русском языке."},
        {"role": "user", "content": "Что такое нейронная сеть?"},
    ],
    "temperature": 0.7,
    "top_p": 0.95,
    "max_tokens": 100,
    "repetition_penalty": 1.0,
    "n": 1,
}

# ───────────────────────────────────────────────
# Негативные payload-ы
# ───────────────────────────────────────────────

EMPTY_BODY = {}

MISSING_MODEL = {
    "messages": [
        {"role": "user", "content": "Привет!"}
    ],
}

MISSING_MESSAGES = {
    "model": MODEL,
}

EMPTY_MESSAGES_ARRAY = {
    "model": MODEL,
    "messages": [],
}

INVALID_MODEL_ID = {
    "model": "NonExistentModel-XYZ-999",
    "messages": [
        {"role": "user", "content": "Привет!"}
    ],
}

TEMPERATURE_TOO_HIGH = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Привет!"}
    ],
    "temperature": 5.0,  # допустимо 0..2
}

TEMPERATURE_NEGATIVE = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Привет!"}
    ],
    "temperature": -1.0,
}

MAX_TOKENS_NEGATIVE = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Привет!"}
    ],
    "max_tokens": -100,
}

INVALID_ROLE = {
    "model": MODEL,
    "messages": [
        {"role": "alien", "content": "Привет!"}
    ],
}

NULL_CONTENT = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": None}
    ],
}

# ───────────────────────────────────────────────
# Payload-ы для генерации изображений
# ───────────────────────────────────────────────

IMAGE_GENERATION_REQUEST = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Нарисуй красивый закат над морем"}
    ],
}

IMAGE_DETAILED_PROMPT_REQUEST = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Нарисуй портрет рыжего кота с зелёными глазами на белом фоне"}
    ],
}


# ───────────────────────────────────────────────
# Payload-ы для function calling
# ───────────────────────────────────────────────

GET_WEATHER_FUNCTION = {
    "name": "get_weather",
    "description": "Получить текущую погоду в указанном городе",
    "parameters": {
        "type": "object",
        "properties": {
            "city": {
                "type": "string",
                "description": "Название города",
            }
        },
        "required": ["city"],
    },
}

GET_CURRENT_TIME_FUNCTION = {
    "name": "get_current_time",
    "description": "Получить текущее время в указанном часовом поясе",
    "parameters": {
        "type": "object",
        "properties": {
            "timezone": {
                "type": "string",
                "description": "Часовой пояс в формате IANA, например Europe/Moscow",
            }
        },
        "required": ["timezone"],
    },
}

FUNCTION_CALL_REQUEST = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Какая сейчас погода в Москве?"}
    ],
    "functions": [GET_WEATHER_FUNCTION],
    "function_call": "auto",
}

FUNCTION_CALL_NONE_REQUEST = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Какая сейчас погода в Москве?"}
    ],
    "functions": [GET_WEATHER_FUNCTION],
    "function_call": "none",
}

FUNCTION_CALL_EXPLICIT_REQUEST = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Узнай погоду в Лондоне"}
    ],
    "functions": [GET_WEATHER_FUNCTION],
    "function_call": {"name": "get_weather"},
}

MULTI_FUNCTION_WEATHER_REQUEST = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Какая погода в Санкт-Петербурге?"}
    ],
    "functions": [GET_WEATHER_FUNCTION, GET_CURRENT_TIME_FUNCTION],
    "function_call": "auto",
}

MULTI_FUNCTION_TIME_REQUEST = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Который сейчас час в Москве?"}
    ],
    "functions": [GET_WEATHER_FUNCTION, GET_CURRENT_TIME_FUNCTION],
    "function_call": "auto",
}

EMPTY_FUNCTIONS_REQUEST = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Привет!"}
    ],
    "functions": [],
}

FUNCTION_WITHOUT_NAME = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Привет!"}
    ],
    "functions": [
        {
            "description": "Функция без обязательного поля name",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        }
    ],
}

FUNCTION_WITHOUT_PARAMS = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Выполни функцию say_hello"}
    ],
    "functions": [
        {
            "name": "say_hello",
            "description": "Функция приветствия без параметров",
        }
    ],
    "function_call": "auto",
}
