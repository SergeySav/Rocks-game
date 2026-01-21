# План MVP: Информационно‑аналитическая система на базе рынков предсказаний

## 1) Цель MVP
Сайт (RU/EN) с:
- агрегатором рынков предсказаний из **Polymarket**, **Kalshi**, **Opinion.trade** (импорт из открытых источников: публичные API где доступны + парсинг сайтов как fallback);
- лентой **новостей** и **аналитических статей**;
- **комментариями** пользователей;
- **регистрацией/логином** (email + пароль) и простой админ‑зоной для публикаций.

> Важно: для Kalshi/Opinion.trade может потребоваться токен/ключ. В MVP делаем best‑effort импорт: публичные endpoints где доступны, иначе — парсинг публичных страниц (если страница/данные недоступны, возвращаем понятный статус источника).

---

## 2) Архитектура
### Frontend
- React + React Router
- Tailwind + shadcn/ui
- i18n: простой переключатель RU/EN (localStorage), контент хранится в БД в двух полях (ru/en).

### Backend
- FastAPI
- MongoDB (motor)
- JWT auth (с хранением `jwt_secret` в коллекции `settings`, чтобы не требовать .env)
- Коннекторы/парсеры источников:
  - Polymarket: Gamma API
  - Kalshi: парсинг публичной страницы (Next.js `__NEXT_DATA__`) как fallback, + готовность к токену позже
  - Opinion.trade: парсинг публичной страницы как fallback, + готовность к API ключу позже

---

## 3) Схема БД (Mongo)
### users
- id (uuid)
- email (unique)
- password_hash
- display_name
- is_admin (первый зарегистрированный пользователь становится admin)
- created_at

### markets
- id (uuid)
- provider: polymarket | kalshi | opinion
- external_id (строка)
- title
- slug (опционально)
- url
- category (опционально)
- yes_price / no_price (опционально)
- volume_24h (опционально)
- liquidity (опционально)
- status (active/closed/unknown)
- raw (обрезанный исходный json для отладки)
- fetched_at
- created_at
- updated_at

### news
- id
- title_ru, title_en
- summary_ru, summary_en
- body_ru, body_en (markdown/plain)
- source_url (опционально)
- tags: []
- published_at
- created_at, updated_at

### articles
- id
- title_ru, title_en
- excerpt_ru, excerpt_en
- body_ru, body_en
- tags: []
- published_at
- created_at, updated_at

### comments
- id
- entity_type: market | news | article
- entity_id
- user_id
- user_display_name
- text
- created_at

### settings
- key, value (например `jwt_secret`)

---

## 4) API (MVP)
### Health
- GET `/api/health`

### Auth
- POST `/api/auth/register` {email, password, display_name}
- POST `/api/auth/login` {email, password} -> {access_token}
- GET `/api/auth/me` (Bearer)

### Markets
- GET `/api/markets` (query: provider?, q?, limit?, offset?)
- GET `/api/markets/{market_id}`
- POST `/api/markets/refresh` (admin) {provider?} — подтянуть свежие данные из источников и обновить кэш
- GET `/api/providers/status` — показать статус источников (ok/needs_token/error)

### News
- GET `/api/news`
- GET `/api/news/{id}`
- POST `/api/news` (admin)
- PUT `/api/news/{id}` (admin)
- DELETE `/api/news/{id}` (admin)

### Articles
- GET `/api/articles`
- GET `/api/articles/{id}`
- POST `/api/articles` (admin)
- PUT `/api/articles/{id}` (admin)
- DELETE `/api/articles/{id}` (admin)

### Comments
- GET `/api/comments` (entity_type, entity_id)
- POST `/api/comments` (auth) {entity_type, entity_id, text}

---

## 5) Frontend flow (страницы)
- **/** Главная: hero + блок «Трендовые рынки» + последние новости + свежая аналитика
- **/markets**: список рынков, фильтр по источнику, поиск, сортировка, карточки
- **/markets/:id**: детали рынка + ссылка на оригинал + комментарии
- **/news** и **/news/:id**
- **/analytics** и **/analytics/:id**
- **/login**, **/register**
- **/admin** (только admin): создание/редактирование новостей и статей; кнопка «Refresh markets»
- Переключатель языка RU/EN в шапке

---

## 6) Тестирование
- Backend: curl проверки регистрации/логина, создание комментария, CRUD новостей/статей, refresh markets.
- Frontend: e2e через testing_agent_v3 (навигация, логин, создание комментария, просмотр рынков/публикаций).
- Проверка, что все интерактивные элементы и ключевой текст имеют `data-testid`.

---

## 7) Ограничения MVP
- Импорт Kalshi/Opinion.trade может быть частично ограничен без токенов/ключей; показываем статус источника и продолжаем работать с тем, что доступно.
