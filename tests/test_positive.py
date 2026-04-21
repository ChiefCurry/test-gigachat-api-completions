"""
tests/test_positive.py
Позитивные тесты для POST /chat/completions.
Проверяют успешное выполнение запросов с различными комбинациями параметров.
"""
import allure
import pytest
from utils.api_client import chat_completions
import fixtures.payloads as payloads


@allure.feature("Генерация текста")
@allure.story("Минимальный запрос")
@allure.severity(allure.severity_level.CRITICAL)
class TestMinimalRequest:
    """Минимально необходимые параметры: model + messages."""

    @pytest.mark.smoke
    @pytest.mark.positive
    def test_status_code_200(self, valid_token):
        """Минимальный запрос возвращает HTTP 200."""
        response = chat_completions(payloads.MINIMAL_REQUEST, token=valid_token)
        assert response.status_code == 200, (
            f"Ожидался статус 200, получен {response.status_code}. "
            f"Тело ответа: {response.text}"
        )

    @pytest.mark.smoke
    @pytest.mark.positive
    def test_response_has_choices(self, valid_token):
        """В ответе присутствует непустой массив choices."""
        response = chat_completions(payloads.MINIMAL_REQUEST, token=valid_token)
        body = response.json()
        assert "choices" in body, "Поле 'choices' отсутствует в ответе"
        assert len(body["choices"]) > 0, "Массив 'choices' пуст"

    @pytest.mark.smoke
    @pytest.mark.positive
    def test_response_has_message_content(self, valid_token):
        """Первый элемент choices содержит непустое сообщение."""
        response = chat_completions(payloads.MINIMAL_REQUEST, token=valid_token)
        body = response.json()
        content = body["choices"][0]["message"]["content"]
        assert isinstance(content, str) and len(content) > 0, (
            "Поле content в choices[0].message пустое или не является строкой"
        )

    @pytest.mark.positive
    def test_response_has_usage(self, valid_token):
        """В ответе присутствует объект usage с токенами."""
        response = chat_completions(payloads.MINIMAL_REQUEST, token=valid_token)
        body = response.json()
        assert "usage" in body, "Поле 'usage' отсутствует в ответе"
        usage = body["usage"]
        assert usage.get("prompt_tokens", 0) > 0, "prompt_tokens должен быть > 0"
        assert usage.get("completion_tokens", 0) > 0, "completion_tokens должен быть > 0"
        assert usage.get("total_tokens", 0) > 0, "total_tokens должен быть > 0"

    @pytest.mark.positive
    def test_total_tokens_equals_sum(self, valid_token):
        """total_tokens == prompt_tokens + completion_tokens."""
        response = chat_completions(payloads.MINIMAL_REQUEST, token=valid_token)
        usage = response.json()["usage"]
        assert usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"], (
            "total_tokens не совпадает с суммой prompt_tokens и completion_tokens"
        )

    @pytest.mark.positive
    def test_response_model_field(self, valid_token):
        """Поле model в ответе совпадает с запрошенной моделью."""
        response = chat_completions(payloads.MINIMAL_REQUEST, token=valid_token)
        body = response.json()
        assert "model" in body, "Поле 'model' отсутствует в ответе"
        # Модель в ответе может содержать суффикс версии, поэтому проверяем prefix
        assert body["model"].startswith(payloads.MODEL), (
            f"Модель в ответе '{body['model']}' не начинается с '{payloads.MODEL}'"
        )


@allure.feature("Генерация текста")
@allure.story("Диалог")
@allure.severity(allure.severity_level.NORMAL)
class TestDialogRequest:
    """Мультитёрновый диалог с историей сообщений."""

    @pytest.mark.positive
    def test_dialog_returns_200(self, valid_token):
        """Диалог из нескольких сообщений успешно обрабатывается."""
        response = chat_completions(payloads.DIALOG_REQUEST, token=valid_token)
        assert response.status_code == 200

    @pytest.mark.positive
    def test_dialog_assistant_role_in_response(self, valid_token):
        """Роль сообщения в ответе — 'assistant'."""
        response = chat_completions(payloads.DIALOG_REQUEST, token=valid_token)
        role = response.json()["choices"][0]["message"]["role"]
        assert role == "assistant", f"Ожидалась роль 'assistant', получено '{role}'"


@allure.feature("Генерация текста")
@allure.story("Системный промпт")
@allure.severity(allure.severity_level.NORMAL)
class TestSystemRole:
    """Запрос с системным промптом."""

    @pytest.mark.positive
    def test_system_role_accepted(self, valid_token):
        """Запрос с role=system успешно принимается."""
        response = chat_completions(payloads.WITH_SYSTEM_ROLE, token=valid_token)
        assert response.status_code == 200


@allure.feature("Генерация текста")
@allure.story("Опциональные параметры")
@allure.severity(allure.severity_level.NORMAL)
class TestOptionalParameters:
    """Тесты опциональных параметров запроса."""

    @pytest.mark.positive
    def test_temperature_parameter(self, valid_token):
        """Параметр temperature принимается и запрос успешен."""
        response = chat_completions(payloads.WITH_TEMPERATURE, token=valid_token)
        assert response.status_code == 200

    @pytest.mark.positive
    def test_max_tokens_limits_response(self, valid_token):
        """Параметр max_tokens ограничивает длину ответа."""
        response = chat_completions(payloads.WITH_MAX_TOKENS, token=valid_token)
        assert response.status_code == 200
        body = response.json()
        completion_tokens = body["usage"]["completion_tokens"]
        assert completion_tokens <= payloads.WITH_MAX_TOKENS["max_tokens"], (
            f"completion_tokens ({completion_tokens}) превышает max_tokens "
            f"({payloads.WITH_MAX_TOKENS['max_tokens']})"
        )

    @pytest.mark.positive
    def test_top_p_parameter(self, valid_token):
        """Параметр top_p принимается и запрос успешен."""
        response = chat_completions(payloads.WITH_TOP_P, token=valid_token)
        assert response.status_code == 200

    @pytest.mark.positive
    def test_repetition_penalty_parameter(self, valid_token):
        """Параметр repetition_penalty принимается и запрос успешен."""
        response = chat_completions(payloads.WITH_REPETITION_PENALTY, token=valid_token)
        assert response.status_code == 200

    @pytest.mark.positive
    def test_all_optional_params_together(self, valid_token):
        """Комбинация всех опциональных параметров обрабатывается успешно."""
        response = chat_completions(payloads.WITH_ALL_OPTIONAL_PARAMS, token=valid_token)
        assert response.status_code == 200

    @pytest.mark.positive
    def test_finish_reason_is_present(self, valid_token):
        """Поле finish_reason присутствует в choices[0]."""
        response = chat_completions(payloads.MINIMAL_REQUEST, token=valid_token)
        choice = response.json()["choices"][0]
        assert "finish_reason" in choice, "Поле 'finish_reason' отсутствует в choices[0]"
        assert choice["finish_reason"] in ("stop", "length", "function_call", None), (
            f"Неожиданное значение finish_reason: {choice['finish_reason']}"
        )
