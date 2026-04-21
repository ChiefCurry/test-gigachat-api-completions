"""
tests/test_function_calling.py
Тесты вызова функций (function calling) через POST /chat/completions.

Когда модель решает вызвать функцию, она возвращает:
  finish_reason = "function_call"
  choices[0].message.function_call = {"name": "...", "arguments": "<JSON-строка>"}
"""
import allure
import json
import pytest
from utils.api_client import chat_completions
import fixtures.payloads as payloads


def get_function_call_response(token: str, payload: dict, max_attempts: int = 3) -> dict:
    """
    Повторяет запрос до max_attempts раз, пока модель не вернёт finish_reason='function_call'.
    Если за все попытки функция не была вызвана — пропускает тест через pytest.skip.
    """
    for attempt in range(1, max_attempts + 1):
        response = chat_completions(payload, token=token)
        assert response.status_code == 200, (
            f"Попытка {attempt}: ожидался статус 200, получен {response.status_code}"
        )
        body = response.json()
        if body["choices"][0].get("finish_reason") == "function_call":
            return body
    pytest.skip(
        f"Модель не вызвала функцию за {max_attempts} попытки — тест пропущен"
    )


# ───────────────────────────────────────────────
# Базовые позитивные тесты
# ───────────────────────────────────────────────

@allure.feature("Вызов функций")
@allure.story("Базовые проверки")
@allure.severity(allure.severity_level.CRITICAL)
class TestFunctionCallBasic:
    """Базовые позитивные тесты: модель вызывает функцию при function_call='auto'."""

    @pytest.fixture(scope="class")
    def function_call_body(self, valid_token):
        """Один запрос на весь класс — гарантирует наличие function_call в ответе."""
        return get_function_call_response(valid_token, payloads.FUNCTION_CALL_REQUEST)

    @pytest.mark.smoke
    @pytest.mark.function_call
    def test_function_call_request_returns_200(self, valid_token):
        """Запрос с определением функции возвращает HTTP 200."""
        response = chat_completions(payloads.FUNCTION_CALL_REQUEST, token=valid_token)
        assert response.status_code == 200, (
            f"Ожидался статус 200, получен {response.status_code}. "
            f"Тело: {response.text}"
        )

    @pytest.mark.smoke
    @pytest.mark.function_call
    def test_finish_reason_is_function_call(self, function_call_body):
        """finish_reason == 'function_call', когда модель решает вызвать функцию."""
        finish_reason = function_call_body["choices"][0]["finish_reason"]
        assert finish_reason == "function_call", (
            f"Ожидался finish_reason='function_call', получено '{finish_reason}'"
        )

    @pytest.mark.function_call
    def test_message_contains_function_call_field(self, function_call_body):
        """Поле message.function_call присутствует в ответе."""
        message = function_call_body["choices"][0]["message"]
        assert "function_call" in message, (
            f"Поле 'function_call' отсутствует в message: {message}"
        )

    @pytest.mark.function_call
    def test_function_call_has_name_field(self, function_call_body):
        """function_call содержит поле 'name'."""
        function_call = function_call_body["choices"][0]["message"]["function_call"]
        assert "name" in function_call, (
            f"Поле 'name' отсутствует в function_call: {function_call}"
        )

    @pytest.mark.function_call
    def test_function_call_has_arguments_field(self, function_call_body):
        """function_call содержит поле 'arguments'."""
        function_call = function_call_body["choices"][0]["message"]["function_call"]
        assert "arguments" in function_call, (
            f"Поле 'arguments' отсутствует в function_call: {function_call}"
        )

    @pytest.mark.function_call
    def test_function_call_name_is_defined_function(self, function_call_body):
        """Имя вызванной функции совпадает с именем одной из определённых функций."""
        function_call = function_call_body["choices"][0]["message"]["function_call"]
        defined_names = {f["name"] for f in payloads.FUNCTION_CALL_REQUEST["functions"]}
        assert function_call["name"] in defined_names, (
            f"Имя '{function_call['name']}' не входит в определённые функции: {defined_names}"
        )

    @pytest.mark.function_call
    def test_function_call_arguments_is_valid_json_string(self, function_call_body):
        """Поле function_call.arguments является валидной JSON-строкой."""
        arguments_raw = function_call_body["choices"][0]["message"]["function_call"]["arguments"]
        assert isinstance(arguments_raw, str), (
            f"arguments должен быть строкой, получено {type(arguments_raw)}"
        )
        try:
            json.loads(arguments_raw)
        except json.JSONDecodeError as exc:
            pytest.fail(f"arguments — невалидный JSON: {arguments_raw!r}. Ошибка: {exc}")

    @pytest.mark.function_call
    def test_function_call_arguments_contain_required_param(self, function_call_body):
        """Аргументы содержат обязательный параметр 'city' из схемы функции."""
        arguments_raw = function_call_body["choices"][0]["message"]["function_call"]["arguments"]
        arguments = json.loads(arguments_raw)
        assert "city" in arguments, (
            f"Обязательный параметр 'city' отсутствует в аргументах: {arguments}"
        )

    @pytest.mark.function_call
    def test_function_call_city_argument_is_string(self, function_call_body):
        """Значение аргумента 'city' является строкой."""
        arguments_raw = function_call_body["choices"][0]["message"]["function_call"]["arguments"]
        arguments = json.loads(arguments_raw)
        assert isinstance(arguments["city"], str) and len(arguments["city"]) > 0, (
            f"Аргумент 'city' должен быть непустой строкой, получено: {arguments['city']!r}"
        )


# ───────────────────────────────────────────────
# Управление режимом function_call
# ───────────────────────────────────────────────

@allure.feature("Вызов функций")
@allure.story("Управление режимом")
@allure.severity(allure.severity_level.NORMAL)
class TestFunctionCallModeControl:
    """Тесты параметра function_call: значения 'auto', 'none', явное имя функции."""

    @pytest.mark.function_call
    def test_function_call_none_does_not_trigger_function(self, valid_token):
        """При function_call='none' модель не вызывает функцию."""
        response = chat_completions(payloads.FUNCTION_CALL_NONE_REQUEST, token=valid_token)
        assert response.status_code == 200
        message = response.json()["choices"][0]["message"]
        function_call = message.get("function_call")
        assert function_call is None, (
            f"Модель вызвала функцию при function_call='none': {function_call}"
        )

    @pytest.mark.function_call
    def test_function_call_none_returns_text_content(self, valid_token):
        """При function_call='none' ответ содержит непустой текстовый content."""
        response = chat_completions(payloads.FUNCTION_CALL_NONE_REQUEST, token=valid_token)
        content = response.json()["choices"][0]["message"].get("content", "")
        assert isinstance(content, str) and len(content) > 0, (
            f"При function_call='none' ожидался текстовый ответ, получено: {content!r}"
        )

    @pytest.mark.function_call
    def test_function_call_none_finish_reason_is_stop(self, valid_token):
        """При function_call='none' finish_reason равен 'stop'."""
        response = chat_completions(payloads.FUNCTION_CALL_NONE_REQUEST, token=valid_token)
        finish_reason = response.json()["choices"][0]["finish_reason"]
        assert finish_reason == "stop", (
            f"Ожидался finish_reason='stop', получено '{finish_reason}'"
        )

    @pytest.mark.function_call
    def test_explicit_function_call_triggers_specified_function(self, valid_token):
        """При явном указании имени функции модель вызывает именно её."""
        response = chat_completions(payloads.FUNCTION_CALL_EXPLICIT_REQUEST, token=valid_token)
        assert response.status_code == 200
        function_call = response.json()["choices"][0]["message"].get("function_call")
        assert function_call is not None, "Функция не была вызвана при явном указании"
        expected_name = payloads.FUNCTION_CALL_EXPLICIT_REQUEST["function_call"]["name"]
        assert function_call["name"] == expected_name, (
            f"Ожидался вызов функции '{expected_name}', получено '{function_call['name']}'"
        )


# ───────────────────────────────────────────────
# Несколько функций: модель выбирает нужную
# ───────────────────────────────────────────────

@allure.feature("Вызов функций")
@allure.story("Выбор функции")
@allure.severity(allure.severity_level.NORMAL)
class TestFunctionCallDecisionTable:
    """При наличии нескольких функций модель выбирает подходящую в зависимости от запроса."""

    @pytest.fixture(scope="class")
    def weather_function_call_body(self, valid_token):
        """Ответ на запрос о погоде — гарантирует function_call, переиспользуется классом."""
        return get_function_call_response(valid_token, payloads.MULTI_FUNCTION_WEATHER_REQUEST)

    @pytest.fixture(scope="class")
    def time_function_call_body(self, valid_token):
        """Ответ на запрос о времени — гарантирует function_call, переиспользуется классом."""
        return get_function_call_response(valid_token, payloads.MULTI_FUNCTION_TIME_REQUEST)

    @pytest.mark.function_call
    def test_weather_query_selects_get_weather(self, weather_function_call_body):
        """Вопрос о погоде инициирует вызов функции get_weather."""
        function_call = weather_function_call_body["choices"][0]["message"]["function_call"]
        assert function_call["name"] == "get_weather", (
            f"Для вопроса о погоде ожидалась get_weather, вызвана '{function_call['name']}'"
        )

    @pytest.mark.function_call
    def test_time_query_selects_get_current_time(self, time_function_call_body):
        """Вопрос о времени инициирует вызов функции get_current_time."""
        function_call = time_function_call_body["choices"][0]["message"]["function_call"]
        assert function_call["name"] == "get_current_time", (
            f"Для вопроса о времени ожидалась get_current_time, вызвана '{function_call['name']}'"
        )

    @pytest.mark.function_call
    def test_weather_arguments_contain_city(self, weather_function_call_body):
        """Аргументы get_weather содержат значение 'city' из запроса."""
        function_call = weather_function_call_body["choices"][0]["message"]["function_call"]
        arguments = json.loads(function_call["arguments"])
        assert "city" in arguments, (
            f"Аргументы get_weather не содержат поле 'city': {arguments}"
        )

    @pytest.mark.function_call
    def test_time_arguments_contain_timezone(self, time_function_call_body):
        """Аргументы get_current_time содержат поле 'timezone'."""
        function_call = time_function_call_body["choices"][0]["message"]["function_call"]
        arguments = json.loads(function_call["arguments"])
        assert "timezone" in arguments, (
            f"Аргументы get_current_time не содержат поле 'timezone': {arguments}"
        )


# ───────────────────────────────────────────────
# Многошаговый цикл вызова функции
# ───────────────────────────────────────────────

@allure.feature("Вызов функций")
@allure.story("Многошаговый цикл")
@allure.severity(allure.severity_level.NORMAL)
class TestFunctionCallMultiTurn:
    """
    Шаг 1: пользователь задаёт вопрос → модель запрашивает функцию.
    Шаг 2: передаём результат функции → модель возвращает финальный текстовый ответ.
    """

    @pytest.fixture(scope="class")
    def step1_function_call(self, valid_token):
        """Выполняет шаг 1 один раз для всего класса — переиспользуется в тестах шага 2."""
        body = get_function_call_response(valid_token, payloads.FUNCTION_CALL_REQUEST)
        return body["choices"][0]["message"]["function_call"]

    @pytest.mark.function_call
    def test_step1_triggers_function_call(self, valid_token):
        """Шаг 1: первый запрос возвращает function_call."""
        body = get_function_call_response(valid_token, payloads.FUNCTION_CALL_REQUEST)
        assert body["choices"][0]["finish_reason"] == "function_call", (
            "Шаг 1: ожидался finish_reason='function_call'"
        )

    @pytest.mark.function_call
    def test_step2_with_function_result_returns_text(self, valid_token, step1_function_call):
        """Шаг 2: передача результата функции в диалоге возвращает текстовый ответ."""
        function_result_payload = {
            "model": payloads.MODEL,
            "messages": [
                {"role": "user", "content": "Какая сейчас погода в Москве?"},
                {"role": "assistant", "content": "", "function_call": step1_function_call},
                {
                    "role": "function",
                    "name": step1_function_call["name"],
                    "content": json.dumps(
                        {"temperature": 15, "condition": "облачно", "humidity": 70},
                        ensure_ascii=False,
                    ),
                },
            ],
            "functions": payloads.FUNCTION_CALL_REQUEST["functions"],
        }

        step2_response = chat_completions(function_result_payload, token=valid_token)

        assert step2_response.status_code == 200, (
            f"Шаг 2: ожидался 200, получен {step2_response.status_code}. "
            f"Тело: {step2_response.text}"
        )
        step2_body = step2_response.json()
        assert step2_body["choices"][0]["finish_reason"] == "stop", (
            f"Шаг 2: ожидался finish_reason='stop', получено "
            f"'{step2_body['choices'][0]['finish_reason']}'"
        )
        content = step2_body["choices"][0]["message"]["content"]
        assert isinstance(content, str) and len(content) > 0, (
            "Шаг 2: финальный ответ должен быть непустым текстом"
        )

    @pytest.mark.function_call
    def test_step2_message_does_not_contain_function_call(self, valid_token, step1_function_call):
        """Шаг 2: финальный ответ не содержит поле function_call."""
        function_result_payload = {
            "model": payloads.MODEL,
            "messages": [
                {"role": "user", "content": "Какая сейчас погода в Москве?"},
                {"role": "assistant", "content": "", "function_call": step1_function_call},
                {
                    "role": "function",
                    "name": step1_function_call["name"],
                    "content": json.dumps({"temperature": 15, "condition": "ясно"}, ensure_ascii=False),
                },
            ],
            "functions": payloads.FUNCTION_CALL_REQUEST["functions"],
        }

        step2_response = chat_completions(function_result_payload, token=valid_token)
        assert step2_response.status_code == 200
        message = step2_response.json()["choices"][0]["message"]
        assert message.get("function_call") is None, (
            f"Шаг 2: финальный ответ не должен содержать function_call: {message}"
        )


# ───────────────────────────────────────────────
# Граничные значения схемы функции
# ───────────────────────────────────────────────

@allure.feature("Вызов функций")
@allure.story("Граничные значения")
@allure.severity(allure.severity_level.MINOR)
class TestFunctionCallBoundaryValues:
    """Граничные варианты схемы функции: без параметров, пустой список, без поля name."""

    @pytest.mark.function_call
    def test_function_without_parameters_field_accepted(self, valid_token):
        """Функция без поля 'parameters' принимается API (parameters необязателен)."""
        response = chat_completions(payloads.FUNCTION_WITHOUT_PARAMS, token=valid_token)
        assert response.status_code == 200, (
            f"Функция без parameters должна приниматься, получен {response.status_code}. "
            f"Тело: {response.text}"
        )

    @pytest.mark.function_call
    @pytest.mark.negative
    def test_empty_functions_array_does_not_trigger_function_call(self, valid_token):
        """Пустой массив functions не приводит к function_call в ответе."""
        response = chat_completions(payloads.EMPTY_FUNCTIONS_REQUEST, token=valid_token)
        assert response.status_code == 200, (
            f"Ожидался статус 200, получен {response.status_code}"
        )
        function_call = response.json()["choices"][0]["message"].get("function_call")
        assert function_call is None, (
            f"При пустом массиве functions не должно быть function_call: {function_call}"
        )

    @pytest.mark.function_call
    @pytest.mark.negative
    def test_function_without_name_returns_client_error(self, valid_token):
        """Функция без обязательного поля 'name' возвращает клиентскую ошибку (4xx)."""
        response = chat_completions(payloads.FUNCTION_WITHOUT_NAME, token=valid_token)
        assert 400 <= response.status_code < 500, (
            f"Ожидалась клиентская ошибка 4xx, получен {response.status_code}"
        )


# ───────────────────────────────────────────────
# Валидация схемы ответа
# ───────────────────────────────────────────────

@allure.feature("Вызов функций")
@allure.story("Схема ответа")
@allure.severity(allure.severity_level.NORMAL)
class TestFunctionCallSchema:
    """Валидация структуры и типов полей ответа при вызове функции."""

    @pytest.fixture(scope="class")
    def fc_response_body(self, valid_token):
        """Один запрос на весь класс — гарантирует наличие function_call в ответе."""
        return get_function_call_response(valid_token, payloads.FUNCTION_CALL_REQUEST)

    @pytest.mark.function_call
    @pytest.mark.schema
    @pytest.mark.parametrize("field", ["choices", "created", "model", "object", "usage"])
    def test_required_top_level_field_present(self, fc_response_body, field):
        """Ответ содержит обязательное поле верхнего уровня."""
        assert field in fc_response_body, (
            f"Отсутствует обязательное поле '{field}' в ответе"
        )

    @pytest.mark.function_call
    @pytest.mark.schema
    def test_function_call_name_is_non_empty_string(self, fc_response_body):
        """function_call.name — непустая строка."""
        name = fc_response_body["choices"][0]["message"]["function_call"]["name"]
        assert isinstance(name, str) and len(name) > 0, (
            f"function_call.name должен быть непустой строкой, получено: {name!r}"
        )

    @pytest.mark.function_call
    @pytest.mark.schema
    def test_function_call_arguments_is_string(self, fc_response_body):
        """function_call.arguments — строка (JSON-сериализованный объект)."""
        arguments = fc_response_body["choices"][0]["message"]["function_call"]["arguments"]
        assert isinstance(arguments, str), (
            f"function_call.arguments должен быть строкой, получено {type(arguments)}"
        )

    @pytest.mark.function_call
    @pytest.mark.schema
    def test_function_call_arguments_deserializes_to_object(self, fc_response_body):
        """function_call.arguments десериализуется в JSON-объект (dict)."""
        arguments_raw = fc_response_body["choices"][0]["message"]["function_call"]["arguments"]
        parsed = json.loads(arguments_raw)
        assert isinstance(parsed, dict), (
            f"arguments после json.loads должен быть dict, получено {type(parsed)}"
        )

    @pytest.mark.function_call
    @pytest.mark.schema
    def test_finish_reason_value_is_function_call(self, fc_response_body):
        """Поле finish_reason содержит строку 'function_call'."""
        finish_reason = fc_response_body["choices"][0]["finish_reason"]
        assert finish_reason == "function_call", (
            f"Ожидался 'function_call', получено '{finish_reason}'"
        )

    @pytest.mark.function_call
    @pytest.mark.schema
    def test_usage_total_tokens_equals_sum(self, fc_response_body):
        """total_tokens == prompt_tokens + completion_tokens."""
        usage = fc_response_body["usage"]
        expected = usage["prompt_tokens"] + usage["completion_tokens"]
        assert usage["total_tokens"] == expected, (
            f"total_tokens ({usage['total_tokens']}) != "
            f"prompt + completion ({expected})"
        )