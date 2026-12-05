# WonderTale AI: подключение настоящей AI-генерации в Preview

Состояние: серверный код готов к проверке с настоящим OpenAI API, но **включение провайдера и успешный реальный вызов не подтверждены**. ChatGPT-подписка и ChatGPT-сессия не являются серверным API-ключом.

## Где настраивать

Изолированный проект Vercel: **wondertaleai-api-preview**. Не использовать Frontend, Production или публичные клиентские переменные для секретов.

В Settings → Environment Variables для **Preview** разместить:

| Имя | Значение и назначение |
| --- | --- |
| `OPENAI_API_KEY` | Секретный проектный ключ OpenAI Platform. Вводить только в интерфейсе Vercel, не в GitHub, коде, скриншотах или чате. |
| `ENABLE_TEXT_AI` | `true` только после проверки ключа, биллинга, согласия на передачу данных и разрешённого пилотного аккаунта; в остальных случаях `false`. |
| `AI_ALLOWED_EMAILS` | Email адрес(а) пилотных родительских аккаунтов; не включать весь интернет. |
| `STORY_TEXT_MODEL` | Модель Responses API, доступная именно для API-проекта. Если не задана, используется значение по умолчанию из `ai_generation.py`. |
| `MAX_AI_STORIES_PER_DAY` | Консервативный общий суточный предел (код по умолчанию использует 10). |

`AUTH_SECRET`, `DATABASE_URL`, `CORS_ORIGINS`, `PUBLIC_APP_ORIGIN` и email verification должны настраиваться как отдельные серверные средства защиты. Не переключать Production.

## Проверка до реальных запросов

1. Подтвердить владельца AI-проекта, права на использование API, расходы и маршрут обработки данных детей.
2. Убедиться, что `/api/ready` отвечает без секретов и база доступна.
3. Войти под тестовым родительским аккаунтом, проверить `GET /api/billing/status`: `ai_pilot_access: true`, `ai_remaining_today > 0`.
4. В конструкторе выбрать **AI (аккаунт)**. Использовать вымышленное имя ребёнка; фотографии не загружать.
5. Отправить тестовую сказку и проверить, что `POST /api/books/generate` вернул статус 201, 8 страниц, правильный язык, что книга принадлежит только этому аккаунту и читается.
6. Проверить 403, 429, 502, 503 и истечение сессии. Убедиться, что неуспешные вызовы не списывают лимит и не создают чужих книг.
7. После теста при необходимости вновь поставить `ENABLE_TEXT_AI=false`.

## Что делает код

- Запросы выполняются **только из Backend**, через `client.responses.create`. Ключ никогда не добавляется в браузерный бандл.
- Используется `store=False`; фотографии не принимаются. Для текста применяется строгий JSON Schema формат, затем независимая серверная валидация языка, количества и длины страниц.
- Доступ требует подтверждённой серверной сессии, допуска пилотного аккаунта и квот. Frontend перед генерацией проверяет `/api/billing/status`.
- Ошибки провайдера не раскрываются клиенту как технические подробности; применение текста и сетевая безопасность требуют отдельной проверки на реальном Preview.

**Не считать функцию запущенной, пока не выполнен реальный тест с авторизованным API-ключом, Preview и тестовым аккаунтом.**


## Дополнительная проверка перед запуском (2026-12-01)

Обязательно проверить аудит зависимостей и новый CI. Предыдущий аудит
сообщил об уязвимостях Pillow 12.3.0 (исправление 13.0.0) и esbuild 0.24.x.
Обновление ограничений версий не является подтверждением успешного аудита.
Не запускать реальные запросы до повторной проверки.

Установить консервативный отдельный MAX_AI_PROVIDER_ATTEMPTS_PER_DAY.
Нулевые или некорректные лимиты закрывают доступ, а статус тарифа учитывает
как лимит сохранённых сказок, так и число попыток провайдера.


## Проверка конфигурации без расходов

В доверенной среде изолированного backend Preview, с уже переданными
переменными окружения, запустить `python backend/ai_preview_preflight.py`
из корня репозитория. Скрипт проверяет форму настроек до включения
генерации: APP_ENV=preview, PostgreSQL с TLS, HTTPS origins, отдельное
подтверждение email, наличие ключей, ограниченный список пилотных
аккаунтов и явно заданные лимиты от 1 до 2 попыток/сказок в сутки.
ENABLE_TEXT_AI, ENABLE_AI_JOBS, ENABLE_BILLING_AI_PREVIEW,
ENABLE_AI_ILLUSTRATIONS и ENABLE_DEV_VEO_PAID_PILOT должны быть false
или отсутствовать. Не включать их для прохождения этой проверки.

Скрипт не импортирует secure_main, не читает .env, не обращается к базе
или внешним сервисам и выводит только фиксированные коды проверок.
Успех не подтверждает принадлежность базы, валидность ключа,
стоимость, согласие родителей, email-доставку или доступность модели.
Для включения реальной генерации нужно отдельное разрешение оператора.

CI предыдущего коммита c7c84645e14fd946f5f1d6007e9b3c737638d2c2:
895 frontend-тестов, secure-api, PostgreSQL, Billing Sandbox и аудит
зависимостей успешно пройдены. npm и pip-audit сообщили ноль известных
уязвимостей в проверенном дереве. Это не заменяет lockfile или аудит
реальной конфигурации Preview.


## SDK transport verification (candidate, 2026-12-01)

The new tests in tests/test_ai_generation.py construct the real installed
OpenAI Python SDK with a strictly isolated httpx.MockTransport and an
.invalid endpoint. They exercise the production constructor path, mandatory
input and output moderation, request JSON, store=false, response decoding,
incomplete results, and no automatic retry on timeout. Five cases, pending
CI. Synthetic responses and keys do not establish real model entitlement,
provider availability, consent, spend limits or valid deployment secrets.
No provider request or database connection is made by these tests.

Latest verified release baseline 106f2332d83fc4aff4fbc8d3233ec66d7383016a:
frontend 905 tests, all browser scenarios including offline video,
backend all four CI jobs, both Netlify previews passed. Vercel build-rate
limit remains a blocker. Do not set real AI flags before operator approval.
