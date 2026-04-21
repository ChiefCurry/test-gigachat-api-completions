"""
tests/test_negative.py
Негативные тесты для POST /chat/completions.
Проверяют корректную обработку ошибочных запросов (4xx).
"""
import allure
import pytest
from utils.api_client import chat_completions, GIGACHAT_BASE_URL
import fixtures.payloads as payloads
import requests


@allure.feature("Обработка ошибок")
@allure.story("Авторизация")
@allure.severity(allure.severity_level.CRITICAL)
class TestAuthErrors:
    """Ошибки авторизации — HTTP 401."""

    @pytest.mark.negative
    def test_request_without_token_returns_401(self):
        """Запрос без заголовка Authorization возвращает 401."""
        response = requests.post(
            f"{GIGACHAT_BASE_URL}/chat/completions",
            json=payloads.MINIMAL_REQUEST,
            verify=False,
        )
        assert response.status_code == 401, (
            f"Ожидался статус 401, получен {response.status_code}"
        )

    @pytest.mark.negative
    def test_request_with_invalid_token_returns_401(self, invalid_token):
        """Запрос с невалидным токеном возвращает 401."""
        response = chat_completions(payloads.MINIMAL_REQUEST, token=invalid_token)
        assert response.status_code == 401, (
            f"Ожидался статус 401, получен {response.status_code}"
        )

    @pytest.mark.negative
    def test_request_with_empty_token_returns_401(self, empty_token):
        """Запрос с пустым токеном возвращает 401."""
        response = chat_completions(payloads.MINIMAL_REQUEST, token=empty_token)
        assert response.status_code == 401, (
            f"Ожидался статус 401, получен {response.status_code}"
        )


@allure.feature("Обработка ошибок")
@allure.story("Формат запроса")
@allure.severity(allure.severity_level.NORMAL)
class TestBadRequestErrors:
    """Некорректный формат запроса — HTTP 400."""

    @pytest.mark.negative
    def test_empty_body_returns_400(self, valid_token):
        """Пустое тело запроса возвращает 400."""
        response = chat_completions(payloads.EMPTY_BODY, token=valid_token)
        assert response.status_code == 400, (
            f"Ожидался статус 400, получен {response.status_code}"
        )

    @pytest.mark.negative
    def test_missing_model_field_returns_400(self, valid_token):
        """Отсутствие поля model возвращает 400."""
        response = chat_completions(payloads.MISSING_MODEL, token=valid_token)
        assert response.status_code == 400, (
            f"Ожидался статус 400, получен {response.status_code}"
        )

    @pytest.mark.negative
    def test_missing_messages_field_returns_400(self, valid_token):
        """Отсутствие поля messages возвращает 400."""
        response = chat_completions(payloads.MISSING_MESSAGES, token=valid_token)
        assert response.status_code == 400, (
            f"Ожидался статус 400, получен {response.status_code}"
        )


@allure.feature("Обработка ошибок")
@allure.story("Несуществующий ресурс")
@allure.severity(allure.severity_level.NORMAL)
class TestNotFoundErrors:
    """Несуществующий ресурс — HTTP 404."""

    @pytest.mark.negative
    def test_invalid_model_id_returns_404(self, valid_token):
        """Несуществующий идентификатор модели возвращает 404."""
        response = chat_completions(payloads.INVALID_MODEL_ID, token=valid_token)
        assert response.status_code == 404, (
            f"Ожидался статус 404, получен {response.status_code}. "
            f"Тело ответа: {response.text}"
        )


@allure.feature("Обработка ошибок")
@allure.story("Валидация параметров")
@allure.severity(allure.severity_level.NORMAL)
class TestValidationErrors:
    """Ошибки валидации параметров — HTTP 422."""

    @pytest.mark.negative
    def test_empty_messages_array_returns_422(self, valid_token):
        """Пустой массив messages возвращает 422."""
        response = chat_completions(payloads.EMPTY_MESSAGES_ARRAY, token=valid_token)
        assert response.status_code == 422, (
            f"Ожидался статус 422, получен {response.status_code}"
        )

    @pytest.mark.negative
    def test_temperature_too_high_returns_422(self, valid_token):
        """Значение temperature > 2 возвращает 422."""
        response = chat_completions(payloads.TEMPERATURE_TOO_HIGH, token=valid_token)
        assert response.status_code == 422, (
            f"Ожидался статус 422, получен {response.status_code}"
        )

    @pytest.mark.negative
    def test_temperature_negative_returns_422(self, valid_token):
        """Отрицательное значение temperature возвращает 422."""
        response = chat_completions(payloads.TEMPERATURE_NEGATIVE, token=valid_token)
        assert response.status_code == 422, (
            f"Ожидался статус 422, получен {response.status_code}"
        )

    @pytest.mark.negative
    def test_max_tokens_negative_returns_422(self, valid_token):
        """Отрицательный max_tokens возвращает 422."""
        response = chat_completions(payloads.MAX_TOKENS_NEGATIVE, token=valid_token)
        assert response.status_code == 422, (
            f"Ожидался статус 422, получен {response.status_code}"
        )

    @pytest.mark.negative
    def test_invalid_role_returns_422(self, valid_token):
        """Недопустимое значение role возвращает 422."""
        response = chat_completions(payloads.INVALID_ROLE, token=valid_token)
        assert response.status_code == 422, (
            f"Ожидался статус 422, получен {response.status_code}"
        )

    @pytest.mark.negative
    def test_null_content_returns_422(self, valid_token):
        """Значение content=null возвращает 422."""
        response = chat_completions(payloads.NULL_CONTENT, token=valid_token)
        assert response.status_code == 422, (
            f"Ожидался статус 422, получен {response.status_code}"
        )


@allure.feature("Обработка ошибок")
@allure.story("Структура ответа при ошибке")
@allure.severity(allure.severity_level.MINOR)
class TestErrorResponseBody:
    """Структура тела ответа при ошибках."""

    @pytest.mark.negative
    def test_401_response_is_json(self, invalid_token):
        """Ответ 401 является валидным JSON."""
        response = chat_completions(payloads.MINIMAL_REQUEST, token=invalid_token)
        assert response.status_code == 401
        try:
            response.json()
        except Exception:
            pytest.fail("Тело ответа 401 не является валидным JSON")

    @pytest.mark.negative
    def test_422_response_contains_error_info(self, valid_token):
        """Тело ответа 422 содержит информацию об ошибке."""
        response = chat_completions(payloads.TEMPERATURE_TOO_HIGH, token=valid_token)
        assert response.status_code == 422
        body = response.json()
        # Ответ должен содержать хотя бы одно из стандартных полей ошибки
        has_error_field = any(
            key in body for key in ("detail", "message", "error", "errors")
        )
        assert has_error_field, (
            f"Тело ответа 422 не содержит поля с описанием ошибки: {body}"
        )
