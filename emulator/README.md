# Емулятор датчиків (завдання 1)

Три датчики у Львові, кожен у своєму потоці надсилає вимірювання окремим `POST`-запитом:

| Датчик | Тип | Одиниця | Інтервал за замовчуванням |
|---|---|---|---|
| `temp-lviv-01` | temperature | °F | 50 мс |
| `hum-lviv-01` | humidity | % | 70 мс |
| `light-lviv-01` | light | lx | 100 мс |

Значення плавно змінюються від вимірювання до вимірювання. Приблизно 1 % вимірювань — "збій датчика" зі значенням −999, щоб було видно, як обробник позначає значення поза діапазоном.

Повідомлення:

```json
{
  "sensor_id": "temp-lviv-01",
  "sensor_type": "temperature",
  "value": 68.42,
  "unit": "F",
  "location": { "lat": 49.8397, "lon": 24.0297 },
  "measured_at": "2026-12-16T18:25:29.804Z"
}
```

Кожні 5 секунд у журнал пишеться, скільки повідомлень надіслано і скільки помилок для кожного датчика і разом.

## Налаштування

Змінні середовища (приклад — `.env.example`):

| Змінна | Що задає |
|---|---|
| `TARGET_URL` | адреса приймача (`terraform output ingest_url`) |
| `API_KEY` | ключ доступу (`terraform output -raw api_key`) |
| `TEMPERATURE_INTERVAL_MS`, `HUMIDITY_INTERVAL_MS`, `LIGHT_INTERVAL_MS` | інтервал між надсиланнями, 20–100 мс |
| `DURATION_SEC` | скільки секунд працювати (за замовчуванням 300) |

Інтервал поза 20–100 мс — емулятор не запуститься.

## Запуск

З кореня проєкту скопіювати `.env.example` в `.env` і вписати `TARGET_URL` та `API_KEY`:

```powershell
copy emulator\.env.example emulator\.env
docker build -t sensors-emulator emulator
docker run --rm --env-file emulator/.env sensors-emulator
```

Без Docker:

```powershell
pip install -r emulator/requirements.txt
$env:TARGET_URL = "..."; $env:API_KEY = "..."
python emulator/emulator.py
```

Зупинити раніше — `Ctrl+C`, наприкінці буде підсумок.
