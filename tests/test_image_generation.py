"""
tests/test_image_generation.py
Тесты генерации изображений через POST /chat/completions.

GigaChat возвращает ссылку на изображение в поле content в формате
<img src="{file_id}"/>. Само изображение загружается через
GET /files/{file_id}/content.
"""
import allure
import re
import pytest
import requests
from utils.api_client import chat_completions, GIGACHAT_BASE_URL, VERIFY_SSL
import fixtures.payloads as payloads


# ───────────────────────────────────────────────
# Вспомогательные утилиты
# ───────────────────────────────────────────────

IMG_TAG_PATTERN = re.compile(r'<img\s+src=["\']([^"\']+)["\']')


def extract_image_id(content: str) -> str | None:
    """Извлекает file_id из тега <img src="..."/> в тексте ответа."""
    match = IMG_TAG_PATTERN.search(content)
    return match.group(1) if match else None


def build_image_payload(prompt: str) -> dict:
    """Строит payload для генерации изображения по произвольному промпту."""
    return {
        "model": payloads.MODEL,
        "messages": [{"role": "user", "content": prompt}],
    }


def get_file(token: str, file_id: str) -> requests.Response:
    """GET /files/{file_id}/content — скачивает сгенерированное изображение."""
    return requests.get(
        f"{GIGACHAT_BASE_URL}/files/{file_id}/content",
        headers={"Authorization": f"Bearer {token}"},
        verify=VERIFY_SSL,
    )


# ───────────────────────────────────────────────
# Базовые позитивные тесты
# ───────────────────────────────────────────────

@allure.feature("Генерация изображений")
@allure.story("Базовые проверки")
@allure.severity(allure.severity_level.CRITICAL)
class TestImageGenerationBasic:
    """Базовые позитивные тесты генерации изображений."""

    @pytest.mark.smoke
    @pytest.mark.image
    def test_image_generation_returns_200(self, valid_token):
        """Запрос на генерацию изображения возвращает HTTP 200."""
        response = chat_completions(payloads.IMAGE_GENERATION_REQUEST, token=valid_token)
        assert response.status_code == 200, (
            f"Ожидался статус 200, получен {response.status_code}. "
            f"Тело: {response.text}"
        )

    @pytest.mark.smoke
    @pytest.mark.image
    def test_image_response_contains_img_tag(self, valid_token):
        """Ответ содержит тег <img src='...'> с file_id изображения."""
        response = chat_completions(payloads.IMAGE_GENERATION_REQUEST, token=valid_token)
        content = response.json()["choices"][0]["message"]["content"]
        assert IMG_TAG_PATTERN.search(content), (
            f"В ответе не найден тег <img src='...'>, content: {content!r}"
        )

    @pytest.mark.image
    def test_image_id_is_non_empty_string(self, valid_token):
        """file_id изображения — непустая строка."""
        response = chat_completions(payloads.IMAGE_GENERATION_REQUEST, token=valid_token)
        content = response.json()["choices"][0]["message"]["content"]
        file_id = extract_image_id(content)
        assert file_id and len(file_id) > 0, (
            f"file_id пустой или не найден. content: {content!r}"
        )

    @pytest.mark.image
    def test_image_finish_reason_is_stop(self, valid_token):
        """finish_reason при успешной генерации изображения — 'stop'."""
        response = chat_completions(payloads.IMAGE_GENERATION_REQUEST, token=valid_token)
        finish_reason = response.json()["choices"][0]["finish_reason"]
        assert finish_reason == "stop", (
            f"Ожидался finish_reason='stop', получено '{finish_reason}'"
        )

    @pytest.mark.image
    def test_image_response_role_is_assistant(self, valid_token):
        """Роль сообщения в ответе при генерации изображения — 'assistant'."""
        response = chat_completions(payloads.IMAGE_GENERATION_REQUEST, token=valid_token)
        role = response.json()["choices"][0]["message"]["role"]
        assert role == "assistant", f"Ожидалась роль 'assistant', получено '{role}'"

    @pytest.mark.image
    def test_detailed_prompt_returns_image(self, valid_token):
        """Детальный промпт с описанием объекта возвращает изображение."""
        response = chat_completions(payloads.IMAGE_DETAILED_PROMPT_REQUEST, token=valid_token)
        assert response.status_code == 200
        content = response.json()["choices"][0]["message"]["content"]
        assert IMG_TAG_PATTERN.search(content), (
            f"Детальный промпт не вернул изображение. content: {content!r}"
        )


# ───────────────────────────────────────────────
# Загрузка сгенерированного файла
# ───────────────────────────────────────────────

@allure.feature("Генерация изображений")
@allure.story("Загрузка файла")
@allure.severity(allure.severity_level.NORMAL)
class TestImageFileDownload:
    """Тесты загрузки изображения через /files/{file_id}/content."""

    @pytest.fixture(scope="class")
    def image_file_id(self, valid_token):
        """Получает file_id из ответа на запрос генерации — переиспользуется классом."""
        response = chat_completions(payloads.IMAGE_GENERATION_REQUEST, token=valid_token)
        assert response.status_code == 200, "Предусловие: генерация изображения должна вернуть 200"
        content = response.json()["choices"][0]["message"]["content"]
        file_id = extract_image_id(content)
        assert file_id, f"Предусловие: file_id не найден в content: {content!r}"
        return file_id

    @pytest.mark.image
    def test_file_endpoint_returns_200(self, valid_token, image_file_id):
        """GET /files/{file_id}/content возвращает HTTP 200."""
        response = get_file(valid_token, image_file_id)
        assert response.status_code == 200, (
            f"Ожидался статус 200 для file_id={image_file_id!r}, "
            f"получен {response.status_code}"
        )

    @pytest.mark.image
    def test_downloaded_file_content_type_is_image(self, valid_token, image_file_id):
        """Content-Type загруженного файла соответствует типу image/*."""
        response = get_file(valid_token, image_file_id)
        content_type = response.headers.get("Content-Type", "")
        assert content_type.startswith("image/"), (
            f"Ожидался Content-Type: image/*, получено: {content_type!r}"
        )

    @pytest.mark.image
    def test_downloaded_file_body_is_not_empty(self, valid_token, image_file_id):
        """Загруженный файл содержит непустые бинарные данные."""
        response = get_file(valid_token, image_file_id)
        assert len(response.content) > 0, (
            "Тело ответа при загрузке изображения пустое"
        )

    @pytest.mark.image
    @pytest.mark.negative
    def test_nonexistent_file_id_returns_4xx(self, valid_token):
        """GET /files/{file_id}/content с несуществующим file_id возвращает 404 или 400."""
        response = get_file(valid_token, "nonexistent-file-id-00000000")
        assert response.status_code in (400, 404), (
            f"Ожидался статус 400 или 404, получен {response.status_code}"
        )

    @pytest.mark.image
    @pytest.mark.negative
    def test_file_endpoint_without_token_returns_401(self, image_file_id):
        """GET /files/{file_id}/content без Authorization возвращает 401."""
        response = requests.get(
            f"{GIGACHAT_BASE_URL}/files/{image_file_id}/content",
            verify=VERIFY_SSL,
        )
        assert response.status_code == 401, (
            f"Ожидался статус 401, получен {response.status_code}"
        )


# ───────────────────────────────────────────────
# Параметризованные промпты
# ───────────────────────────────────────────────

@allure.feature("Генерация изображений")
@allure.story("Варианты промптов")
@allure.severity(allure.severity_level.MINOR)
class TestImageGenerationPromptVariants:
    """Тесты генерации изображений с различными типами промптов."""

    @pytest.mark.image
    @pytest.mark.parametrize("prompt", [
        "Нарисуй закат",
        "Нарисуй детальный пейзаж: горное озеро в туманное утро, отражение елей в воде",
        "Нарисуй абстрактную геометрическую фигуру в стиле кубизма",
    ])
    def test_various_prompts_generate_image(self, valid_token, prompt):
        """Различные промпты возвращают изображение."""
        response = chat_completions(build_image_payload(prompt), token=valid_token)
        assert response.status_code == 200, (
            f"Промпт {prompt!r}: ожидался 200, получен {response.status_code}"
        )
        content = response.json()["choices"][0]["message"]["content"]
        assert IMG_TAG_PATTERN.search(content), (
            f"Промпт {prompt!r} не вернул изображение. content: {content!r}"
        )


# ───────────────────────────────────────────────
# Валидация схемы ответа
# ───────────────────────────────────────────────

@allure.feature("Генерация изображений")
@allure.story("Схема ответа")
@allure.severity(allure.severity_level.NORMAL)
class TestImageGenerationSchema:
    """Валидация структуры и типов полей ответа при генерации изображений."""

    @pytest.fixture(scope="class")
    def image_response_body(self, valid_token):
        """Один запрос на весь класс — переиспользуем ответ во всех тестах схемы."""
        response = chat_completions(payloads.IMAGE_GENERATION_REQUEST, token=valid_token)
        assert response.status_code == 200
        return response.json()

    @pytest.mark.image
    @pytest.mark.schema
    @pytest.mark.parametrize("field", ["choices", "created", "model", "object", "usage"])
    def test_required_top_level_field_present(self, image_response_body, field):
        """Ответ содержит обязательное поле верхнего уровня."""
        assert field in image_response_body, (
            f"Отсутствует обязательное поле '{field}' в ответе"
        )

    @pytest.mark.image
    @pytest.mark.schema
    def test_object_field_equals_chat_completion(self, image_response_body):
        """Поле 'object' равно 'chat.completion'."""
        assert image_response_body["object"] == "chat.completion", (
            f"Ожидалось 'chat.completion', получено '{image_response_body['object']}'"
        )

    @pytest.mark.image
    @pytest.mark.schema
    def test_choices_array_not_empty(self, image_response_body):
        """Массив choices содержит хотя бы один элемент."""
        assert len(image_response_body["choices"]) > 0, "Массив choices пуст"

    @pytest.mark.image
    @pytest.mark.schema
    def test_message_content_is_non_empty_string(self, image_response_body):
        """message.content — непустая строка, содержащая тег изображения."""
        content = image_response_body["choices"][0]["message"]["content"]
        assert isinstance(content, str) and len(content) > 0, (
            f"message.content должен быть непустой строкой, получено: {content!r}"
        )
        assert IMG_TAG_PATTERN.search(content), (
            f"message.content не содержит тег изображения: {content!r}"
        )

    @pytest.mark.image
    @pytest.mark.schema
    def test_created_is_positive_integer(self, image_response_body):
        """Поле 'created' — положительное целое (Unix timestamp)."""
        created = image_response_body.get("created")
        assert isinstance(created, int) and created > 0, (
            f"'created' должен быть положительным int, получено: {created!r}"
        )

    @pytest.mark.image
    @pytest.mark.schema
    def test_usage_fields_are_non_negative(self, image_response_body):
        """Поля usage содержат неотрицательные целые значения."""
        usage = image_response_body["usage"]
        for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
            assert isinstance(usage[key], int) and usage[key] >= 0, (
                f"usage.{key} должен быть >= 0, получено: {usage[key]!r}"
            )