# Збереження і читання історії (завдання 4)

Код: [`functions/db.py`](../functions/db.py), [`functions/history.py`](../functions/history.py). Terraform: [`rds.tf`](../terraform/rds.tf).

## Таблиця

База — RDS MySQL 8.4 (`db.t4g.micro`), як у лабораторних 1–2. Таблицю створює функція при першому підключенні (`CREATE TABLE IF NOT EXISTS`).

```sql
CREATE TABLE measurements (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    sensor_id   VARCHAR(64) NOT NULL,
    sensor_type VARCHAR(16) NOT NULL,
    value       DOUBLE      NOT NULL,
    unit        VARCHAR(16) NOT NULL,
    status      VARCHAR(16) NOT NULL,
    lat         DOUBLE      NOT NULL,
    lon         DOUBLE      NOT NULL,
    measured_at DATETIME(3) NOT NULL,
    received_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    UNIQUE KEY uq_sensor_time (sensor_id, measured_at)
);
```

- `value` і `unit` — уже оброблене значення (°C, %, lx), `status` — `ok` або `out_of_range`.
- Час — у UTC з мілісекундами.
- `received_at` — коли рядок записано: різниця з `measured_at` показує затримку конвеєра.

**Одна таблиця з полем `sensor_type`, а не окрема на кожен тип.** Усі три типи мають однаковий набір полів: значення, одиниця, координати, час. Окремі таблиці повторили б ту саму структуру тричі, а запит історії мав би спершу з'ясовувати, в якій таблиці шукати датчик. Новий тип датчика з тими самими полями не потребує зміни схеми. Окремі таблиці мали б сенс, якби типи мали різні поля (камера з посиланням на файл, GPS-трекер з маршрутом).

**Індекс.** Унікальний ключ `(sensor_id, measured_at)` — це водночас B-tree індекс, який повністю обслуговує запит історії: спершу рівність за `sensor_id`, потім діапазон і сортування за `measured_at`. MySQL читає індекс у зворотному порядку і зупиняється після `limit` рядків, без сортування всієї таблиці. Той самий ключ забезпечує ідемпотентність (див. [PROCESSING.md](PROCESSING.md)).

## Запит історії

`GET /sensors/{sensor_id}/history?from=&to=&limit=`

| Параметр | За замовчуванням | Опис |
|---|---|---|
| `from`, `to` | без обмеження | ISO 8601; без часового поясу вважається UTC |
| `limit` | 100 | 1–1000 |

```powershell
$API = terraform -chdir=terraform output -raw api_url
$KEY = terraform -chdir=terraform output -raw api_key
Invoke-RestMethod "${API}sensors/temp-lviv-01/history?from=2026-12-16T18:00:00Z&to=2026-12-16T19:00:00Z&limit=3" -Headers @{ "x-api-key" = $KEY }
```

Відповідь — масив від нових до старих (приклад з локальної перевірки):

```json
[
  {"sensor_id": "temp-lviv-01", "sensor_type": "temperature", "value": 22.43, "unit": "C", "status": "ok",
   "location": {"lat": 49.8397, "lon": 24.0297}, "measured_at": "2026-12-16T18:25:29.804Z"},
  {"sensor_id": "temp-lviv-01", "sensor_type": "temperature", "value": 22.46, "unit": "C", "status": "ok",
   "location": {"lat": 49.8397, "lon": 24.0297}, "measured_at": "2026-12-16T18:25:29.783Z"},
  {"sensor_id": "temp-lviv-01", "sensor_type": "temperature", "value": 22.33, "unit": "C", "status": "ok",
   "location": {"lat": 49.8397, "lon": 24.0297}, "measured_at": "2026-12-16T18:25:29.758Z"}
]
```

Невірний `limit` або час — `400` з поясненням, без ключа — `401`.

## Як функції підключаються до бази

- `processor` і `history` підключені до приватних підмереж VPC з групою безпеки, якій база дозволяє вхід на порт 3306. Ззовні база недоступна.
- Адреса, користувач і пароль передаються змінними середовища з Terraform. Пароль генерує `random_password`, у репозиторії його немає.
- Драйвер PyMySQL лежить в окремому шарі Lambda (`build/layer`).
- З'єднання створюється один раз на копію функції і зберігається в глобальній змінній. Наступні виклики тієї ж копії використовують його повторно (`ping(reconnect=True)` відновлює, якщо база його закрила).

## Чому кількість з'єднань — обмеження для безсерверних функцій

Контейнер з лаби 2 — один процес з невеликим пулом з'єднань. Lambda масштабується інакше: кожна копія функції — окреме середовище зі своїм з'єднанням. Під навантаженням Lambda може за секунди запустити сотні копій, і кожна відкриє своє з'єднання. А MySQL на `db.t4g.micro` має обмеження приблизно в 80 з'єднань, і кожне з'єднання займає пам'ять. Коли ліміт вичерпано, нові функції отримують помилку `Too many connections`, а база витрачає ресурси на з'єднання замість запитів.

Що зроблено тут:

- Обробник черги обмежений двома копіями (`maximum_concurrency = 2`) і бере повідомлення пакетами по 10. Тобто до бази максимум 2 з'єднання від обробки, хоч би скільки повідомлень було в черзі; надлишок просто чекає в черзі.
- З'єднання перевикористовується між викликами однієї копії.

Інші рішення: RDS Proxy (пул з'єднань між функціями і базою), Aurora Serverless з Data API (запити через HTTPS без постійних з'єднань), обмеження `reserved_concurrency` для функції історії.
