"""
tests/test_schema.py
Тесты валидации схемы ответа POST /chat/completions.
Проверяют типы, наличие обязательных полей и допустимые значения.
"""
import allure
import pytest
from jsonschema import validate, ValidationError
from utils.api_client import chat_completions
import fixtures.payloads as payloads


# ───────────────────────────────────────────────────────────────
# JSON-схема успешного ответа (на основе OpenAPI-спецификации)
# ───────────────────────────────────────────────────────────────
CHAT_COMPLETION_SCHEMA = {
    "type": "object",
    "required": ["choices", "created", "model", "object", "usage"],
    "properties": {
        "id": {"type": "string"},
        "object": {
            "type": "string",
            "enum": ["chat.completion"],
        },
        "created": {"type": "integer"},
        "model": {"type": "string"},
        "choices": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["index", "message", "finish_reason"],
                "properties": {
                    "index": {"type": "integer"},
                    "message": {
                        "type": "object",
                        "required": ["role", "content"],
                        "properties": {
                            "role": {
                                "type": "string",
                                "enum": ["assistant", "user", "system"],
                            },
                            "content": {"type": "string"},
                        },
                    },
                    "finish_reason": {
                        "type": ["string", "null"],
                        "enum": ["stop", "length", "function_call", None],
                    },
                },
            },
        },
        "usage": {
            "type": "object",
            "required": ["prompt_tokens", "completion_tokens", "total_tokens"],
            "properties": {
                "prompt_tokens": {"type": "integer", "minimum": 0},
                "completion_tokens": {"type": "integer", "minimum": 0},
                "total_tokens": {"type": "integer", "minimum": 0},
            },
        },
    },
}


@pytest.fixture(scope="module")
def response_body(valid_token):
    """Делает один запрос на весь модуль, переиспользуя ответ в тестах схемы."""
    response = chat_completions(payloads.MINIMAL_REQUEST, token=valid_token)
    assert response.status_code == 200
    return response.json()


@allure.feature("Схема ответа")
@allure.story("Структура ответа")
@allure.severity(allure.severity_level.CRITICAL)
class TestResponseSchema:
    """Валидация структуры и типов полей ответа."""

    @pytest.mark.schema
    def test_full_schema_is_valid(self, response_body):
        """Полный ответ соответствует JSON-схеме."""
        try:
            validate(instance=response_body, schema=CHAT_COMPLETION_SCHEMA)
        except ValidationError as e:
            pytest.fail(f"Ответ не прошёл валидацию схемы: {e.message}")

    @pytest.mark.schema
    def test_object_field_value(self, response_body):
        """Поле 'object' равно 'chat.completion'."""
        assert response_body.get("object") == "chat.completion", (
            f"Ожидалось 'chat.completion', получено '{response_body.get('object')}'"
        )

    @pytest.mark.schema
    def test_created_is_positive_integer(self, response_body):
        """Поле 'created' — положительное целое число (Unix timestamp)."""
        created = response_body.get("created")
        assert isinstance(created, int) and created > 0, (
            f"'created' должен быть положительным int, получено: {created}"
        )

    @pytest.mark.schema
    def test_model_is_string(self, response_body):
        """Поле 'model' — непустая строка."""
        model = response_body.get("model")
        assert isinstance(model, str) and len(model) > 0, (
            f"'model' должен быть непустой строкой, получено: {model}"
        )

    @pytest.mark.schema
    def test_choices_is_list(self, response_body):
        """Поле 'choices' — список."""
        assert isinstance(response_body.get("choices"), list)

    @pytest.mark.schema
    def test_choices_index_is_integer(self, response_body):
        """Поле 'index' в каждом элементе choices — целое число."""
        for choice in response_body["choices"]:
            assert isinstance(choice.get("index"), int), (
                f"'index' в choices должен быть int: {choice}"
            )

    @pytest.mark.schema
    def test_message_role_is_assistant(self, response_body):
        """Роль сообщения в ответе — 'assistant'."""
        role = response_body["choices"][0]["message"]["role"]
        assert role == "assistant", f"Ожидалась роль 'assistant', получено '{role}'"

    @pytest.mark.schema
    def test_message_content_is_string(self, response_body):
        """Поле content в message — строка."""
        content = response_body["choices"][0]["message"]["content"]
        assert isinstance(content, str), (
            f"'content' должен быть строкой, получено: {type(content)}"
        )

    @pytest.mark.schema
    def test_usage_prompt_tokens_positive(self, response_body):
        """prompt_tokens > 0."""
        assert response_body["usage"]["prompt_tokens"] > 0

    @pytest.mark.schema
    def test_usage_completion_tokens_positive(self, response_body):
        """completion_tokens > 0."""
        assert response_body["usage"]["completion_tokens"] > 0

    @pytest.mark.schema
    def test_usage_total_consistency(self, response_body):
        """total_tokens == prompt_tokens + completion_tokens."""
        usage = response_body["usage"]
        expected = usage["prompt_tokens"] + usage["completion_tokens"]
        assert usage["total_tokens"] == expected, (
            f"total_tokens ({usage['total_tokens']}) != "
            f"prompt_tokens + completion_tokens ({expected})"
        )

    @pytest.mark.schema
    def test_finish_reason_valid_value(self, response_body):
        """finish_reason содержит допустимое значение."""
        finish_reason = response_body["choices"][0].get("finish_reason")
        valid_values = {"stop", "length", "function_call", None}
        assert finish_reason in valid_values, (
            f"Недопустимое значение finish_reason: '{finish_reason}'"
        )


@allure.feature("Схема ответа")
@allure.story("Заголовки ответа")
@allure.severity(allure.severity_level.NORMAL)
class TestContentType:
    """Проверки заголовков ответа."""

    @pytest.mark.schema
    def test_content_type_is_json(self, valid_token):
        """Content-Type ответа содержит application/json."""
        response = chat_completions(payloads.MINIMAL_REQUEST, token=valid_token)
        assert "application/json" in response.headers.get("Content-Type", ""), (
            f"Ожидался Content-Type: application/json, "
            f"получено: {response.headers.get('Content-Type')}"
        )
