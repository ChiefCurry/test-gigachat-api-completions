"""
utils/api_client.py
Вспомогательный HTTP-клиент для работы с GigaChat API.
"""
import json
import os
import uuid
import requests

try:
    import allure as _allure
    _ALLURE = True
except ImportError:
    _ALLURE = False


GIGACHAT_BASE_URL = os.getenv("GIGACHAT_BASE_URL", "https://gigachat.devices.sberbank.ru/api/v1")
GIGACHAT_AUTH_URL = os.getenv("GIGACHAT_AUTH_URL", "https://ngw.devices.sberbank.ru:9443/api/v2/oauth")
GIGACHAT_AUTH_KEY = os.getenv("GIGACHAT_AUTH_KEY", "")
GIGACHAT_SCOPE = os.getenv("GIGACHAT_SCOPE", "GIGACHAT_API_PERS")

# GigaChat использует сертификат НУЦ Минцифры России.
# Для упрощения тестов SSL-верификация отключена.
# В продакшен-окружении подключите официальный сертификат НУЦ Минцифры.
VERIFY_SSL = False


def get_access_token() -> str:
    """
    Получает токен доступа OAuth 2.0 по ключу авторизации.
    Токен действует 30 минут.
    """
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
        "RqUID": str(uuid.uuid4()),
        "Authorization": f"Basic {GIGACHAT_AUTH_KEY}",
    }
    data = {"scope": GIGACHAT_SCOPE}

    response = requests.post(
        GIGACHAT_AUTH_URL,
        headers=headers,
        data=data,
        verify=VERIFY_SSL,
    )
    response.raise_for_status()
    return response.json()["access_token"]


def chat_completions(
    payload: dict,
    token: str | None = None,
    stream: bool = False,
) -> requests.Response:
    """
    Отправляет POST /chat/completions.

    :param payload: тело запроса (dict)
    :param token: токен доступа (если None — используется валидный токен)
    :param stream: если True, возвращает потоковый ответ
    :return: объект Response
    """
    if token is None:
        token = get_access_token()

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": f"Bearer {token}",
    }

    if _ALLURE:
        _allure.attach(
            json.dumps(payload, ensure_ascii=False, indent=2),
            name="Request body",
            attachment_type=_allure.attachment_type.JSON,
        )

    response = requests.post(
        f"{GIGACHAT_BASE_URL}/chat/completions",
        headers=headers,
        json=payload,
        stream=stream,
        verify=VERIFY_SSL,
    )

    if _ALLURE and not stream:
        try:
            body = json.dumps(response.json(), ensure_ascii=False, indent=2)
            attachment_type = _allure.attachment_type.JSON
        except Exception:
            body = response.text
            attachment_type = _allure.attachment_type.TEXT
        _allure.attach(
            body,
            name=f"Response {response.status_code}",
            attachment_type=attachment_type,
        )

    return response
