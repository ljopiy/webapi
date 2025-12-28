# 🌤️ Weather API Project

## 📋 Описание проекта
REST API сервис для получения и хранения данных о погоде с интеграцией WebSocket для реального времени и фоновыми задачами обновления. Проект использует:
- **FastAPI** - веб-фреймворк
- **SQLAlchemy + SQLModel** - работа с базой данных
- **NATS** - обмен сообщениями между компонентами
- **WebSocket** - рассылка обновлений в реальном времени
- **Open-Meteo API** - получение актуальных данных о погоде

---

## 🚀 Быстрый запуск

### 1. Клонирование и настройка
```bash
# Перейдите в директорию проекта
cd project_webapi

# Создайте виртуальное окружение
python3 -m venv venv

# Активируйте виртуальное окружение
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows

# Установите зависимости
pip install -r requirements.txt
```

### 2. Запуск NATS сервера (через Docker)
```bash
# Запустите NATS сервер в контейнере
docker run -d --name nats-server -p 4222:4222 -p 8222:8222 nats:latest

# Проверьте запуск
docker ps
```

### 3. Запуск приложения
```bash
# Активируйте виртуальное окружение (если еще не активировано)
source venv/bin/activate

# Запустите FastAPI сервер
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Проверка работы
Откройте в браузере:
- 📚 **API документация (Swagger)**: http://localhost:8000/docs
- 📖 **Альтернативная документация**: http://localhost:8000/redoc
- 📊 **NATS мониторинг**: http://localhost:8222
- 🔌 **WebSocket тест**: ws://localhost:8000/ws/items

---

## 📁 Структура проекта

```
project_webapi/
├── main.py              # Точка входа FastAPI
├── config.py           # Конфигурация приложения
├── requirements.txt    # Зависимости Python
├── weather.db         # База данных SQLite (создаётся автоматически)
│
├── db.py              # Настройка подключения к БД
├── models.py          # Модели SQLModel
├── schemas.py         # Pydantic схемы
│
├── api_items.py       # REST API роутер
├── weather_service.py # Сервис работы с Open-Meteo API
├── tasks_scheduler.py # Фоновые задачи
├── nats_client.py     # Клиент для работы с NATS
└── ws_items.py        # Менеджер WebSocket соединений
```

---

## 🔧 Конфигурация

### Файл `config.py`
```python
DB_URL = "sqlite+aiosqlite:///./weather.db"
NATS_URL = "nats://127.0.0.1:4222"
NATS_SUBJECT_ITEMS = "items.updates"
WEATHER_UPDATE_PERIOD_SECONDS = 300  # 5 минут

CITIES = [
    {"city": "Yekaterinburg", "latitude": 56.8389, "longitude": 60.6057},
    {"city": "Moscow", "latitude": 55.7558, "longitude": 37.6173},
]
```

---

## 📡 API документация

### 🔍 Основные эндпоинты

#### 1. Работа с записями о погоде

| Метод | Эндпоинт | Описание |
|-------|----------|----------|
| **GET** | `/items` | Получить все записи о погоде |
| **GET** | `/items/{id}` | Получить запись по ID |
| **POST** | `/items` | Создать новую запись о погоде |
| **PATCH** | `/items/{id}` | Обновить запись о погоде |
| **DELETE** | `/items/{id}` | Удалить запись |

#### 2. Фоновые задачи

| Метод | Эндпоинт | Описание |
|-------|----------|----------|
| **POST** | `/tasks/run` | Запустить фоновую задачу обновления погоды |

#### 3. WebSocket

| Протокол | Эндпоинт | Описание |
|----------|----------|----------|
| **WebSocket** | `/ws/items` | Подключение для получения обновлений в реальном времени |

---

## 📝 Примеры использования

### 📍 GET /items - Получить все записи
```bash
curl http://localhost:8000/items
```
**Ответ:**
```json
[
  {
    "id": 1,
    "city": "Moscow",
    "latitude": 55.7558,
    "longitude": 37.6173,
    "temperature": 15.5,
    "humidity": 65.0,
    "wind_speed": 3.2,
    "measured_at": "2024-01-15T12:30:00",
    "source": "manual"
  }
]
```

### ➕ POST /items - Создать запись
```bash
curl -X POST "http://localhost:8000/items" \
  -H "Content-Type: application/json" \
  -d '{
    "city": "London",
    "latitude": 51.5074,
    "longitude": -0.1278,
    "temperature": 10.5,
    "humidity": 80.0,
    "wind_speed": 5.5
  }'
```

### 🔄 PATCH /items/{id} - Обновить запись
```bash
curl -X PATCH "http://localhost:8000/items/1" \
  -H "Content-Type: application/json" \
  -d '{
    "temperature": 22.0,
    "humidity": 50.0
  }'
```

### 🗑️ DELETE /items/{id} - Удалить запись
```bash
curl -X DELETE "http://localhost:8000/items/1"
```

### 🚀 POST /tasks/run - Запуск фоновой задачи
```bash
curl -X POST "http://localhost:8000/tasks/run"
```
**Ответ:**
```json
{
  "message": "Weather background task started",
  "status": "accepted"
}
```

### 🔌 WebSocket подключение
```javascript
// JavaScript в браузере
const ws = new WebSocket('ws://localhost:8000/ws/items');

ws.onopen = () => {
    console.log('WebSocket подключен');
};

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('Получено обновление:', data);
    
    // Типы событий:
    // - "item_created" - новая запись
    // - "item_updated" - обновление записи
    // - "item_deleted" - удаление записи
    // - "items_imported" - импорт данных из API
};

ws.onclose = () => {
    console.log('WebSocket отключен');
};
```

---

## 🎯 Модели данных

### 📋 Item (Чтение)
```json
{
  "id": 1,
  "city": "string",
  "latitude": 0.0,
  "longitude": 0.0,
  "temperature": 0.0,
  "humidity": 0.0,
  "wind_speed": 0.0,
  "measured_at": "2024-01-15T12:30:00",
  "source": "manual"
}
```

### ➕ ItemCreate (Создание)
```json
{
  "city": "string",
  "latitude": 0.0,
  "longitude": 0.0,
  "temperature": 0.0,
  "humidity": 0.0,
  "wind_speed": 0.0
}
```

### 🔄 ItemUpdate (Обновление)
```json
{
  "city": "string",
  "latitude": 0.0,
  "longitude": 0.0,
  "temperature": 0.0,
  "humidity": 0.0,
  "wind_speed": 0.0
}
```

---

## 🔄 Фоновые задачи

### Автоматическое обновление
- **Периодичность**: каждые 5 минут (300 секунд)
- **Города**: Москва, Екатеринбург (настраивается в config.py)
- **Источник данных**: Open-Meteo API
- **Тип обновления**: только новые данные (дубли не сохраняются)

### Ручной запуск
```bash
POST /tasks/run
```

---

## 🌐 WebSocket события

### Формат сообщения
```json
{
  "type": "item_created",
  "timestamp": "2024-01-15T12:30:00",
  "data": {
    "id": 1,
    "city": "Moscow",
    "temperature": 15.5
  }
}
```

### Типы событий
| Тип события | Описание | Пример данных |
|------------|----------|---------------|
| `item_created` | Создана новая запись | Данные новой записи |
| `item_updated` | Обновлена существующая запись | Обновлённые данные |
| `item_deleted` | Удалена запись | `{"id": 1, "city": "Moscow"}` |
| `items_imported` | Импортированы данные из API | `{"count": 2, "items": [...]}` |

