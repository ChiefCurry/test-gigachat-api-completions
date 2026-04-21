# GigaChat API — Автотесты для POST /chat/completions

Проект содержит автотесты для метода **POST /chat/completions** GigaChat API.  
Покрыты сценарии: генерация текста, генерация изображений, вызов функций, потоковая генерация, валидация схемы и обработка ошибок.

---

## Структура проекта

```
├── conftest.py                   # Общие фикстуры (токены авторизации)
├── pytest.ini                    # Конфигурация pytest и маркеры
├── requirements.txt              # Зависимости
├── .env.example                  # Шаблон переменных окружения
│
├── fixtures/
│   └── payloads.py               # Тестовые данные для запросов
│
├── utils/
│   └── api_client.py             # HTTP-клиент для GigaChat API
│
└── tests/
    ├── test_positive.py          # Генерация текста — позитивные сценарии
    ├── test_negative.py          # Обработка ошибок (400, 401, 404, 422)
    ├── test_schema.py            # Валидация схемы ответа
    ├── test_streaming.py         # Потоковая генерация (stream=True, SSE)
    ├── test_image_generation.py  # Генерация изображений
    └── test_function_calling.py  # Вызов функций (function calling)
```

---

## Установка

**1. Клонировать репозиторий и перейти в папку проекта**

```bash
cd files
```

**2. Установить зависимости**

```bash
pip install -r requirements.txt
```

**3. Настроить переменные окружения**

```bash
cp .env.example .env
```

Открыть `.env` и заполнить:

```env
GIGACHAT_AUTH_KEY=<ваш Base64-ключ из личного кабинета>
GIGACHAT_MODEL=GigaChat           # опционально, по умолчанию GigaChat
```

---

## Запуск тестов

```bash
# Все тесты
pytest

# Конкретный файл
pytest tests/test_positive.py

# С подробным выводом
pytest -v

# По маркеру
pytest -m smoke
pytest -m "negative or schema"
pytest -m image
pytest -m function_call

# Конкретный тест
pytest tests/test_positive.py::TestMinimalRequest::test_status_code_200
```

---

## Запуск с отчётом Allure

Allure-результаты записываются автоматически при каждом запуске `pytest` (настроено в `pytest.ini`).

**1. Установить Allure CLI** (если не установлен)

```bash
# macOS
brew install allure

# Или скачать вручную:
# https://github.com/allure-framework/allure2/releases
```

**2. Запустить тесты**

```bash
pytest
```

Результаты сохранятся в папку `allure-results/`.

**3. Открыть отчёт в браузере**

```bash
allure serve allure-results
```

Или сгенерировать статичный HTML-отчёт:

```bash
allure generate allure-results -o allure-report --clean
allure open allure-report
```

---

## Маркеры тестов

| Маркер          | Описание                               |
|-----------------|----------------------------------------|
| `smoke`         | Дымовые тесты — базовая работоспособность |
| `positive`      | Позитивные сценарии                    |
| `negative`      | Негативные сценарии (ошибки)           |
| `schema`        | Валидация схемы ответа                 |
| `streaming`     | Тесты потоковой генерации              |
| `image`         | Тесты генерации изображений            |
| `function_call` | Тесты вызова функций                   |