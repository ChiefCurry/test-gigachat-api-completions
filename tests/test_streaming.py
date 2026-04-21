"""
tests/test_streaming.py
Тесты потоковой генерации (stream=True) для POST /chat/completions.
Проверяют формат SSE (Server-Sent Events) и корректное завершение потока.
"""
import allure
import json
import pytest
from utils.api_client import chat_completions
import fixtures.payloads as payloads


def build_stream_payload(base: dict) -> dict:
    """Добавляет stream=True к базовому payload."""
    return {**base, "stream": True}


def collect_sse_chunks(response) -> list[dict]:
    """
    Читает SSE-поток и возвращает список распарсенных data-чанков.
    Финальный чанк [DONE] пропускается.
    """
    chunks = []
    for raw_line in response.iter_lines():
        if isinstance(raw_line, bytes):
            raw_line = raw_line.decode("utf-8")
        if not raw_line:
            continue
        if raw_line.startswith("data:"):
            data = raw_line[len("data:"):].strip()
            if data == "[DONE]":
                chunks.append({"__done__": True})
                break
            try:
                chunks.append(json.loads(data))
            except json.JSONDecodeError:
                chunks.append({"__raw__": data})
    return chunks


@allure.feature("Потоковая генерация")
@allure.story("Базовые проверки")
@allure.severity(allure.severity_level.CRITICAL)
class TestStreamingBasic:
    """Базовые проверки потоковой генерации."""

    @pytest.mark.streaming
    def test_streaming_returns_200(self, valid_token):
        """Запрос с stream=True возвращает HTTP 200."""
        payload = build_stream_payload(payloads.MINIMAL_REQUEST)
        response = chat_completions(payload, token=valid_token, stream=True)
        assert response.status_code == 200, (
            f"Ожидался статус 200, получен {response.status_code}"
        )

    @pytest.mark.streaming
    def test_streaming_content_type_is_event_stream(self, valid_token):
        """Content-Type при потоковой генерации — text/event-stream."""
        payload = build_stream_payload(payloads.MINIMAL_REQUEST)
        response = chat_completions(payload, token=valid_token, stream=True)
        content_type = response.headers.get("Content-Type", "")
        assert "text/event-stream" in content_type, (
            f"Ожидался Content-Type: text/event-stream, получено: {content_type}"
        )

    @pytest.mark.streaming
    def test_streaming_returns_chunks(self, valid_token):
        """Поток содержит хотя бы один чанк с данными."""
        payload = build_stream_payload(payloads.MINIMAL_REQUEST)
        response = chat_completions(payload, token=valid_token, stream=True)
        chunks = collect_sse_chunks(response)
        data_chunks = [c for c in chunks if "__done__" not in c and "__raw__" not in c]
        assert len(data_chunks) > 0, "Поток не содержит ни одного чанка с данными"

    @pytest.mark.streaming
    def test_streaming_ends_with_done(self, valid_token):
        """Поток завершается чанком [DONE]."""
        payload = build_stream_payload(payloads.MINIMAL_REQUEST)
        response = chat_completions(payload, token=valid_token, stream=True)
        chunks = collect_sse_chunks(response)
        assert any("__done__" in c for c in chunks), (
            "Поток не завершился чанком [DONE]"
        )


@allure.feature("Потоковая генерация")
@allure.story("Структура чанков")
@allure.severity(allure.severity_level.NORMAL)
class TestStreamingChunkStructure:
    """Проверка структуры отдельных SSE-чанков."""

    @pytest.fixture(scope="class")
    def stream_chunks(self, valid_token):
        """Получает и кэширует все чанки потока для тестов класса."""
        payload = build_stream_payload(payloads.MINIMAL_REQUEST)
        response = chat_completions(payload, token=valid_token, stream=True)
        return collect_sse_chunks(response)

    @pytest.mark.streaming
    def test_chunks_have_object_field(self, stream_chunks):
        """Каждый чанк (кроме [DONE]) содержит поле 'object'."""
        data_chunks = [c for c in stream_chunks if "__done__" not in c]
        for chunk in data_chunks:
            assert "object" in chunk, f"Чанк не содержит поля 'object': {chunk}"

    @pytest.mark.streaming
    def test_chunks_object_value(self, stream_chunks):
        """Поле 'object' в чанке равно 'chat.completion.chunk'."""
        data_chunks = [c for c in stream_chunks if "__done__" not in c]
        for chunk in data_chunks:
            assert chunk.get("object") == "chat.completion.chunk", (
                f"Ожидалось 'chat.completion.chunk', получено '{chunk.get('object')}'"
            )

    @pytest.mark.streaming
    def test_chunks_have_choices(self, stream_chunks):
        """Каждый чанк содержит массив 'choices'."""
        data_chunks = [c for c in stream_chunks if "__done__" not in c]
        for chunk in data_chunks:
            assert "choices" in chunk, f"Чанк не содержит поля 'choices': {chunk}"

    @pytest.mark.streaming
    def test_chunks_delta_content_is_string_or_empty(self, stream_chunks):
        """Поле delta.content в чанках — строка или пустое."""
        data_chunks = [c for c in stream_chunks if "__done__" not in c]
        for chunk in data_chunks:
            for choice in chunk.get("choices", []):
                delta = choice.get("delta", {})
                content = delta.get("content")
                if content is not None:
                    assert isinstance(content, str), (
                        f"delta.content должен быть строкой, получено: {type(content)}"
                    )

    @pytest.mark.streaming
    def test_assembled_content_is_non_empty(self, stream_chunks):
        """Полный текст, собранный из чанков, непустой."""
        full_text = ""
        for chunk in stream_chunks:
            if "__done__" in chunk:
                break
            for choice in chunk.get("choices", []):
                content = choice.get("delta", {}).get("content", "")
                if content:
                    full_text += content
        assert len(full_text) > 0, (
            "Собранный из чанков текст пуст — модель ничего не сгенерировала"
        )
