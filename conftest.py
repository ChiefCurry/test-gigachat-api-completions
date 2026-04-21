"""
conftest.py
Общие pytest-фикстуры для всего проекта.
"""
import os
import pytest
from dotenv import load_dotenv

# Загружаем .env до старта тестов
load_dotenv(override=False)

from utils.api_client import get_access_token  # noqa: E402


@pytest.fixture(scope="session")
def valid_token() -> str:
    """
    Получает токен доступа один раз на всю сессию тестов.
    Токен живёт 30 минут — этого достаточно для типичного прогона.
    """
    auth_key = os.getenv("GIGACHAT_AUTH_KEY", "")
    if not auth_key:
        pytest.skip(
            "Переменная GIGACHAT_AUTH_KEY не задана. "
            "Скопируйте .env.example → .env и укажите ключ авторизации."
        )
    return get_access_token()


@pytest.fixture(scope="session")
def invalid_token() -> str:
    """Заведомо невалидный токен для тестирования 401."""
    return "invalid.token.value"


@pytest.fixture(scope="session")
def empty_token() -> str:
    """Пустой токен для тестирования 401."""
    return ""
