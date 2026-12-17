# Лабораторна робота 3 — безсерверна обробка даних з датчиків

Емулятор трьох датчиків надсилає вимірювання на **API Gateway**. Функція-приймач перевіряє їх і кладе в чергу **SQS**, функція-обробник забирає повідомлення з черги і записує в **RDS MySQL**. Історію датчика віддає окрема функція. Усе в **AWS Lambda**, інфраструктура — у **Terraform**.

Виконані завдання: **1** (емулятор), **2** (приймання в чергу), **3** (обробка функціями), **4** (збереження й історія).

**Публічна адреса приймача:** `https://<api-id>.execute-api.eu-central-1.amazonaws.com/measurements` (`terraform output ingest_url`)

## Архітектура

```
Емулятор ──POST /measurements──► API Gateway ──► Lambda ingest ──► SQS
                                     │                               │ пакети по 10
                                     │                               ▼
Клієнт ──GET /sensors/{id}/history──►┘──► Lambda history      Lambda processor
                                              │                      │
                                              └──────► RDS MySQL ◄───┘
                                                    (приватні підмережі)
```

Детально — у [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Структура

| Папка | Що всередині |
|---|---|
| `emulator/` | емулятор датчиків і Dockerfile для нього |
| `functions/` | код трьох функцій Lambda і спільні модулі |
| `terraform/` | уся інфраструктура AWS |
| `docs/` | опис архітектури і кожного завдання |

## Ендпоінти

Обидва вимагають заголовок `x-api-key` (`terraform output -raw api_key`).

| Метод | Шлях | Опис |
|---|---|---|
| POST | `/measurements` | вимірювання в чергу: `202` з `message_id` або `400` з помилками |
| GET | `/sensors/{sensor_id}/history?from=&to=&limit=` | історія датчика, від нових до старих |

## Розгортання

Потрібні AWS CLI (`aws configure`), Terraform ≥ 1.6, Python 3 і Docker. Команди — з кореня проєкту, у PowerShell.

Спершу зібрати бібліотеки для MySQL у шар Lambda. Вони збираються під Linux, бо там працюють функції:

```powershell
python -m pip install -r functions/requirements.txt -t build/layer/python --platform manylinux2014_x86_64 --only-binary=:all: --python-version 3.12 --implementation cp
```

Потім створити інфраструктуру (~10 хв, найдовше створюється RDS):

```powershell
cd terraform
terraform init
terraform apply
terraform output ingest_url
terraform output -raw api_key
cd ..
```

## Демонстрація

Емулятор: скопіювати `emulator/.env.example` в `emulator/.env`, вписати `TARGET_URL` і `API_KEY`, потім:

```powershell
docker build -t sensors-emulator emulator
docker run --rm --env-file emulator/.env sensors-emulator
```

Журнал обробника в реальному часі (в іншому вікні):

```powershell
aws logs tail /aws/lambda/iot-sensors-processor --follow
```

Історія датчика:

```powershell
$API = terraform -chdir=terraform output -raw api_url
$KEY = terraform -chdir=terraform output -raw api_key
Invoke-RestMethod "${API}sensors/temp-lviv-01/history?limit=5" -Headers @{ "x-api-key" = $KEY }
```

RDS не входить у безоплатні ліміти назавжди, тому **після захисту — `terraform destroy`**.
