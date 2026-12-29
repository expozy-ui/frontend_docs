# autochinabg — Custom API (front)

Документация за **всички къстъм front endpoint-и** на проекта —
`projects/autochinabg/api/front/{Get,Post,Delete,Put}.php` в devcore.
Ядрените endpoint-и (вход, профил, адреси, блог и т.н.) са в `core-v4-front.md` и тук не се повтарят.
Админските (`api/admin/*`) не са част от този документ.

Сайт: `https://autochina.bg` · език на текстовете в отговорите: **български**.

---

## Съдържание

1. [Общи конвенции](#1-общи-конвенции)
2. [Каталог — автомобили](#2-каталог--автомобили)
3. [Каталог — мотоциклети](#3-каталог--мотоциклети)
4. [Каталог — камиони](#4-каталог--камиони)
5. [Обяви — публично](#5-обяви--публично)
6. [Регистрация и профил](#6-регистрация-и-профил)
7. [Моите обяви (продавач)](#7-моите-обяви-продавач)
8. [Заявки — резервация, покупка, лизинг](#8-заявки--резервация-покупка-лизинг)
9. [Огледи](#9-огледи)
10. [Аукцион — наддаване, депозити, наблюдавани](#10-аукцион--наддаване-депозити-наблюдавани)
11. [Сделки](#11-сделки)
12. [Калкулатори и справочни данни](#12-калкулатори-и-справочни-данни)
13. [Въпроси и отговори (Q&A)](#13-въпроси-и-отговори-qa)
14. [Служебни — не за фронта](#14-служебни--не-за-фронта)
15. [Схеми](#15-схеми)
16. [Известни проблеми](#16-известни-проблеми)

---

## 1. Общи конвенции

### 1.1. URL и хедъри

**Base URL:** `https://devcore.myexpozy.com/api` (дев). Името на PHP метода = пътят:
`my_cars_inspections()` → `/my_cars_inspections`. Единичен запис: `/<endpoint>/<id>` или `?id=<id>`.

| Хедър | Кога | Описание |
|---|---|---|
| `Authentication: Basic <saas_key>` | винаги | Ключът на проекта (публичен — `const SAAS_KEY` в HTML-а на сайта). Може и `?saas_key=`. |
| `Authorization: Bearer <token>` | 🔒 endpoint-ите | Токенът на логнатия потребител. |

В документа: 🔓 — публичен (само `saas_key`), 🔒 — изисква логнат потребител.
Роли: **продавач** (`userlevel` = marketplace seller, има запис `CarsSeller`) и **клиент/купувач** (има запис `CarsClient`).

POST/DELETE тялото е `application/x-www-form-urlencoded` или `multipart/form-data` (при файлове).
Масиви се подават с `[]` (`image_order[]=5&image_order[]=3`), групи — с bracket notation (`car_info[year]=2024`).

### 1.2. Формат на отговора

| Случай | Тяло |
|---|---|
| Единичен обект | обектът директно `{ "id": 5, ... }` |
| Списък (`get_all`) | плосък масив `[ {...}, {...} ]` |
| Списък с пагинация | `{ "pagination": {...}, "result": [ ... ] }` |
| Успешен запис | `{ "status": 1, "msg": "...", "obj": {...} }` (`obj` не винаги) |
| Грешка | HTTP **400** + `{ "status": 0, "error": "текст", "errors": ["текст"] }` |
| Липсващ задължителен параметър | HTTP **400** + `{ "status": 0, "errors": { "[name=\"deal_id\"]": "..." } }` |
| Без токен на 🔒 endpoint | HTTP **403** + `{ "status": 0, "errors": ["Login first v4!"] }` |
| Невалиден/изтекъл токен | `{ "errors": ["Failed authorization 1"], "redirect": "/logout" }` |

Пагинация:

```json
{
  "pagination": { "total_results": 11, "total_pages": 2, "current_page": 1, "results_per_page": 10 },
  "result": [ { "id": 96, "...": "..." } ]
}
```

| Параметър | Описание |
|---|---|
| `page` | номер на страница (от 1) |
| `limit` | брой на страница |
| `no_pagination=1` | плосък масив без обвивка |

### 1.3. Общи филтри на списъците

Всеки списък, който минава през `get_all`, приема филтър по **всяко поле на обекта**:
стрингове → `LIKE %v%`, числа/bool → `=`, `date_*` → по дата. Плюс `order_by` + `order_direction` (`ASC`/`DESC`).
Номенклатурите (горива, каросерии и т.н.) връщат само активните (`status_id = 1`).

### 1.4. Прикачени файлове

Снимки (`SimpleImage`) — `{ id, object_id, filename, sort_order, date_created, url, url_10x10 }`;
снимките на обява имат и `type` (`exterior` / `interior` / `detail`).
Файлове (`SimpleFile` — видео, репорт, брошура) — `{ id, object_id, filename, url, path, date_created }`.
Липсващ единичен файл идва като обект с `id: 0` и празни стрингове, не `null`.

---

## 2. Каталог — автомобили

Всички са 🔓 `GET`. Номенклатурите са плосък масив, подреден по `sort`.

| Endpoint | Връща | Бележки |
|---|---|---|
| `GET /cars_manufacturers` | `CarsManufacturer[]` | `?id=` — една марка |
| `GET /cars_models` | пагиниран `CarsModel[]` | само активни модели на активни марки; по подразбиране `order_by=manufacturer_title` (марка, после модел); филтри: `manufacturer_id`, `title`… |
| `GET /cars_models_after_2024` | пагиниран `CarsModel[]` | същото, но само модели с поне една вариация от 2024 г. нататък |
| `GET /cars_model_variants` | `CarsModelVariant[]` | `?model_id=` — вариациите на модел. ⚠ без филтър връща всички (~9000) |
| `GET /cars_model_specifications` | `CarsSpecification` / `[]` | `?variant_id=` → обект (спецификацията на вариацията); `?model_id=` → обект (първата за модела); `?id=`. ⚠ без филтър връща **всички** без пагинация (~90 MB) — винаги подавай филтър |
| `GET /cars_model_specifications_template?fuel_id=` | `{ секция: { поле: "" } }` | празен шаблон на `specs` за вид гориво; без `fuel_id` — само общите полета |
| `GET /cars_fuels` | `Nomenclature[]` | `{ id, title, sort, status_id }` |
| `GET /cars_transmissions` | `Nomenclature[]` | |
| `GET /cars_drivetrains` | `Nomenclature[]` | |
| `GET /cars_body_types` | `Nomenclature[]` | |
| `GET /cars_battery_types` | `Nomenclature[]` | |
| `GET /cars_adas_levels` | `Nomenclature[]` | |

Пример `GET /cars_fuels`:

```json
[ { "id": 8, "title": "BEV", "sort": 10, "status_id": 1 } ]
```

Пример `GET /cars_model_specifications_template?fuel_id=1` (съкратен):

```json
{
  "Основна информация": { "Премиера": "", "Гориво": "", "Дължина/Ширина/Височина": "" },
  "Каросерия": { "Купе": "", "Брой врати": "" },
  "Трансмисия": { "Описание на трансмисията": "", "Брой предавки": "", "Тип трансмисия": "" }
}
```

Схеми: [CarsManufacturer](#151-каталог-автомобили), [CarsModel](#151-каталог-автомобили), [CarsSpecification](#151-каталог-автомобили).

---

## 3. Каталог — мотоциклети

Всички са 🔓 `GET`. Атрибутите имат и `title_cn` (оригиналното китайско име).

| Endpoint | Връща | Бележки |
|---|---|---|
| `GET /moto_manufacturers` | `MotoManufacturer[]` | `?id=` |
| `GET /moto_models` | пагиниран `MotoModel[]` | `?manufacturer_id=`, `?no_pagination=1` |
| `GET /moto_model_variants` | `MotoModelVariant[]` | `?model_id=`. ⚠ без филтър — всички (~2400) |
| `GET /moto_model_specifications` | пагиниран `MotoSpecification[]` / обект | `?variant_id=` / `?model_id=` → обект. Диапазони: `price_from/to`, `displacement_from/to`, `range_from/to`, `power_from/to`, `seat_height_from/to`, `weight_from/to` |
| `GET /moto_types` | `MotoNomenclature[]` | скутер, нейкид, ендуро… |
| `GET /moto_categories` | `MotoNomenclature[]` | правни категории (ел. мотоциклет, ел. велосипед…) |
| `GET /moto_energies` | `MotoNomenclature[]` | задвижване |
| `GET /moto_battery_types` | `MotoNomenclature[]` | |
| `GET /moto_coolings` | `MotoNomenclature[]` | |
| `GET /moto_drives` | `MotoNomenclature[]` | предаване (верига, кардан…) |

`MotoNomenclature`: `{ id, title, title_cn, sort, status_id }`. Схеми: [мотоциклети](#152-каталог-мотоциклети).

---

## 4. Каталог — камиони

Всички са 🔓 `GET`.

| Endpoint | Връща | Бележки |
|---|---|---|
| `GET /truck_manufacturers` | `TruckManufacturer[]` | `?id=` |
| `GET /truck_models` | пагиниран `TruckModel[]` (серии) | `?manufacturer_id=`, `?category_id=`, `?on_sale=1` (без спрените от продажба), `?no_pagination=1` |
| `GET /truck_model_variants` | `TruckModelVariant[]` | `?model_id=`, `?in_production=1` |
| `GET /truck_model_specifications` | пагиниран `TruckSpecification[]` / обект | `?variant_id=` / `?model_id=` → обект. Диапазони: `price_from/to`, `power_from/to`, `horsepower_from/to`, `displacement_from/to`, `gross_weight_from/to`, `payload_from/to`, `range_from/to`, `wheelbase_from/to`, `length_from/to` |
| `GET /truck_categories` | `TruckNomenclature[]` (+ `source_id`) | товарен, самосвал, влекач… |
| `GET /truck_tonnages` | `TruckNomenclature[]` | |
| `GET /truck_energies` | `TruckNomenclature[]` | |
| `GET /truck_emissions` | `TruckNomenclature[]` | |
| `GET /truck_drive_forms` | `TruckNomenclature[]` | 4X2, 6X4… |
| `GET /truck_cabs` | `TruckNomenclature[]` | |
| `GET /truck_transmissions` | `TruckNomenclature[]` | |
| `GET /truck_battery_types` | `TruckNomenclature[]` | |
| `GET /truck_body_types` | `TruckNomenclature[]` | |

`TruckNomenclature`: `{ id, title, title_cn, sort, status_id }`. Схеми: [камиони](#153-каталог-камиони).

---

## 5. Обяви — публично

### `GET /cars_auctions` 🔓

Каталогът на обявите. Пагиниран `CarsAuctionFrontend[]`. Връща само статуси **Предстоящ (5)** и **Активен (6)**;
свалените от продавача (`hidden`) не излизат.

| Параметър | Тип | Описание |
|---|---|---|
| `id` | int | единична обява (без филтъра по статус) |
| `slug` | string | единична обява по slug (`96-byd-tang-l-ev-2025`) |
| `type` | string | `reservation` / `auction` |
| `location` | string | `china` (в Китай) / `on_road` (на път) / `bg` (в БГ) |
| `manufacturer_id`, `model_id` | int | |
| `manufacturer_name`, `model_name` | string | текстово търсене по име |
| `search` | string | ключови думи — марка, модел, двигател, град, оборудване, доп. информация |
| `year_from`, `year_to` | int | |
| `power_from`, `power_to` | int | к.с. (`car_info.power_hp`) |
| `battery_from`, `battery_to` | float | kWh |
| `price_from`, `price_to` | float | `price` (за `type=auction` — `start_price`) |
| `fuel_id`, `transmission_id`, `drivetrain_id`, `body_type_id` | int | |
| `is_new` | 0/1 | |
| `city` | string | LIKE |
| `exterior_color` | string | точно съвпадение |
| `featured` | 0/1 | |
| `buy_now` | 1 | само с buy-now цена (аукциони) |
| `order_by` | string | `price`, `year`, `mileage`, `date_created`, `date_end` + `order_direction`; или съкратено `price_desc`, `year_asc`… По подразбиране — най-скоро обновените (`date_updated DESC`) |
| `page`, `limit` | int | пагинация |

Пример (съкратен):

```json
{
  "pagination": { "total_results": 11, "total_pages": 2, "current_page": 1, "results_per_page": 10 },
  "result": [
    {
      "id": 96, "title": "BYD Tang L EV 2025", "type": "reservation", "location": "bg",
      "status_id": 6, "price": 70000, "reservation_fee": 7000, "reservation_fee_percent": 10,
      "can_reserve": false, "can_buy_now": true, "can_lease": true,
      "slug": "96-byd-tang-l-ev-2025", "url": "https://autochina.bg/bg/auction/96-byd-tang-l-ev-2025",
      "status": { "id": 6, "title": "Активен", "color": "emerald" },
      "car_info": { "year": 2025, "mileage": 6100, "power_hp": 1102, "battery_kwh": 100.5, "...": "..." },
      "seller": { "id": 40, "phone_code": "359", "phone": "883341911", "...": "..." },
      "images_exterior": [ { "id": 1156, "url": "https://r2.expozy.com/...", "type": "exterior" } ]
    }
  ]
}
```

Схема: [CarsAuctionFrontend](#154-обява).

### `GET /cars_auctions_related?id=` 🔓

Свързани обяви за страницата на обява — блокът „Подобни обяви“ под нея.
Първо връща други обяви **за същия модел**, а ако не стигнат до `limit`, допълва с обяви **от същата марка**.
Самата обява не влиза. Връща само публичните обяви, както `GET /cars_auctions`: Предстоящ (5) и Активен (6), без `hidden`.
Подредбата е като в каталога: най-скоро обновените първо.

| Параметър | Тип | Описание |
|---|---|---|
| `id` | int, задълж. | обявата, на която сме |
| `limit` | int | колко обяви да върне. По подразбиране `4`, най-много `12` |

Отговор: масив `CarsAuctionFrontend[]` (същият обект като в каталога), **без пагинация**. Празен масив `[]`, ако няма свързани обяви или обявата не съществува.

```json
[
  { "id": 108, "title": "Zeekr 8X Shadow", "price": 52000, "car_info": { "manufacturer_id": 473, "model_id": 6279, "...": "..." }, "...": "..." },
  { "id": 95,  "title": "Zeekr 9X 2026",   "price": 81000, "car_info": { "manufacturer_id": 473, "model_id": 6280, "...": "..." }, "...": "..." }
]
```

Грешки: липсва `id` → `{ "status": 0, "errors": { "[name=\"id\"]": "Моля, въведете" } }`.

### `GET /cars_by_vin?vin=` 🔓

Всичко, което имаме за колата по VIN: обявата + пълната спецификация на вариацията. Само от нашата база,
без външно декодиране.

| Параметър | Тип | Описание |
|---|---|---|
| `vin` | string, задълж. | VIN; интервалите се махат, главни/малки букви не са от значение |

- Ако обявите с този VIN са няколко (клонирана, препусната), връща се **най-новата**.
- Видимост като при `/cars_auctions?id=`: само публична и несвалена обява; собственикът и админът виждат и своите чернови/скрити.
- VIN-ът в отговора остава маскиран (`auction.vin_masked`).

Отговор:

```json
{
  "status": 1,
  "auction": { "id": 96, "title": "BYD Tang L EV 2025", "car_info": { "manufacturer": {}, "model": {}, "variant_id": 12, "year": 2025, "...": "..." }, "...": "..." },
  "specification": { "id": 7, "variant_id": 12, "title": "...", "power_kw": 810, "battery_kwh": 100.5, "range_km": 600, "specs": "{\"Двигател\":{...}}", "images": [], "videos": [], "...": "..." }
}
```

- `auction` — [CarsAuctionFrontend](#154-обява), същият обект като от `/cars_auctions?id=`.
- `specification` — [CarsVariationSpecification](#151-каталог-автомобили) на `car_info.variant_id`; `null`, ако обявата няма вариация или вариацията няма спецификация.

Грешки (HTTP 400): без `vin` → `errors: {"[name=\"vin\"]": "Моля, въведете"}`; няма видима обява с този VIN →
`{ status: 0, error: "Обявата не е намерена." }`.

### `GET /cars_auctions_statuses` 🔓

`[{ id, title, color }]`. Статуси на обява:

| id | title | |
|---|---|---|
| 0 | Чернова | |
| 1 | Очаква одобрение | (само аукциони) |
| 2 | Нужни корекции | |
| 3 | Отхвърлена | |
| 4 | Одобрена | |
| 5 | Предстоящ | |
| 6 | Активен | публикувана |
| 7 | Завършил | продадена / изтекла |

> Резервационните обяви (`type=reservation`) се публикуват **директно** — при създаване стават `6` с валидност 30 дни,
> без чернова и без одобрение. Аукционите минават `0 → 1 → 4 → 5 → 6 → 7`.

### `GET /cars_auctions_bids?auction_id=` 🔓

Наддаванията по публична обява — масив от `{ id, auction_id, user_id, amount, date_created, ... }`.
Грешка, ако обявата не е публична.

### `POST /cars_auctions_calls` 🔓

Брои показване на телефона („Обади се"). Повторен клик от същия IP до 10 мин. не се брои.

| Параметър | Тип | Задължителен |
|---|---|---|
| `auction_id` | int | да |

```json
{ "status": 1, "calls_count": 4 }
```

### `POST /cars_model_specifications_views` 🔓

Брои отваряне на спецификация. Повторно от същия IP до 10 мин. не се брои.

| Параметър | Тип | Задължителен |
|---|---|---|
| `specification_id` | int | да |

```json
{ "status": 1, "views_count": 6 }
```

---

## 6. Регистрация и профил

### `POST /users` 🔓 — регистрация

Замества ядрената регистрация. Полетата на потребителя са тези на ядрото (`core-v4-front.md` → регистрация):
`email`, `password`, `first_name`, `last_name`, телефон и т.н.

| Параметър | Тип | Задължителен | Описание |
|---|---|---|---|
| `password` | string | да | |
| `first_name`, `last_name` | string | да | |
| `seller` | 1 | не | `1` → регистрация като **продавач** (статус „Нов" — активира го админът); без него → **клиент** |
| … | | | останалите полета на ядрената регистрация |

Отговор: резултатът от ядрената регистрация + `seller` (`CarsSeller`) или `client` (`{ id, user_id }`).

> Нов продавач не може да публикува, докато админът не го активира (`status_id = 1`).

### `GET /my_cars_seller` 🔒

Търговският профил на логнатия. Обект [CarsSeller](#155-продавач-и-клиент) (`id: 0`, ако не е продавач).

### `POST /cars_seller` 🔒 — редакция на търговския профил

Всички полета са по избор; подават се само тези за промяна.

| Параметър | Тип | Описание |
|---|---|---|
| `email_notification` | 0/1 | мейл известия |
| `nolink`, `whatsapp`, `viber`, `telegram` | string | канали за връзка |

Отговор: `{ status: 1, obj: CarsSeller }`. Грешка: `_BC_ERR_SELLER_NOT_FOUND`.

### `GET /my_cars_client` 🔒

`{ id, user_id }` — клиентският профил (`id: 0`, ако няма).

### `GET /my_cars_dashboard` 🔒

Продавач:

```json
{ "active_listings": 15, "total_bids": 0, "completed_sales": 0, "total_revenue": 0 }
```

Клиент — статистиката на купувача (`CarsClientDashboard`). Без профил → грешка `_BC_ERR_NO_PROFILE`.

### `GET /my_web_notifications` 🔒

Непрочетените известия, масив от [CarsWebNotification](#159-известие).

### `POST /web_notifications_read` 🔒

| Параметър | Тип | Описание |
|---|---|---|
| `id` | int | една нотификация **или** |
| `all` | 1 | всички непрочетени на потребителя |

Грешки: `_BC_ERR_NOTIFICATION_NOT_FOUND`, `_BC_ERR_NOTIFICATION_NO_ACCESS`.

### `DELETE /my_account` 🔒

Изтрива собствения акаунт (ядрото). Параметър `password` (задължителен).
Ако е продавач — всичките му обяви се спират и профилът се деактивира.

### `GET /cars_sellers` 🔒

Активните търговци за избор при прехвърляне на обява. Само за **активен** търговец; собственият профил не влиза.

| Параметър | Тип | Описание |
|---|---|---|
| `search` | string | по име |

```json
[ { "id": 44, "user_id": 44, "name": "AutoChina Burgas" } ]
```

Грешка: `_BC_ERR_SELLER_NOT_ACTIVE`.

---

## 7. Моите обяви (продавач)

### `GET /my_cars_auctions` 🔒

- **Продавач** → неговите обяви, масив от [CarsAuction](#154-обява) (всички статуси; с `vin`, `hidden`, `reserved`, `admin_notes`).
- `?id=` → една негова обява (грешка `_BC_ERR_AUCTION_NO_ACCESS` за чужда).
- Само тук обявите имат попълнени и:
  - `active_requests` (int) — брой онлайн заявки по обявата в статус 0, 1, 2 или 6 (без офлайн поръчките);
  - `offline_request_id` (int) — id на офлайн поръчката в статус 7, `0` ако няма (виж [`POST /my_cars_requests_offline`](#post-my_cars_requests_offline--продавач)).

  В другите отговори с `CarsAuction` (`obj`, `auction` в заявка) двете полета винаги са `0` и не се ползват.
- **Клиент** → обявите, по които е наддавал (бид, pre-bid, buy now) — `CarsAuctionFrontend[]`.

### `POST /cars_auctions` 🔒 — създаване / редакция (чернова)

Без `id` → нова обява; с `/cars_auctions/<id>` → редакция. Подават се само полетата за промяна.

Редактира се в статус Чернова (0) и Нужни корекции (2); резервационните — и в Активен (6).
Само **активен** продавач. Обява без ДДС изисква попълнени банкови данни на продавача.

| Параметър | Тип | Описание |
|---|---|---|
| `type` | string | `reservation` (по подразбиране) / `auction` |
| `location` | string | `china` (по подразбиране) / `on_road` / `bg` |
| `title` | string | заглавие |
| `quality` | string | `A` / `B` / `C` / `D` |
| `registered_bg` | 0/1 | регистрирана в БГ |
| `expected_import` | 0/1 | очакван внос |
| `vat_charging` | 0/1 | с начислен ДДС. `0` само ако продавачът има `can_no_vat_charging` |
| `reserved` | 0/1 | маркер „резервирана" |
| `hidden` | 0/1 | свалена от сайта |
| `price` | float | цена (`type=reservation`) |
| `auto_renew` | 0/1 | автоматично подновяване с още 30 дни при изтичане (`type=reservation`). **По подразбиране `1`** — ако не се подаде, обявата се подновява; `0` я оставя да приключи. Във формата чекбоксът трябва да е отметнат по подразбиране |
| `start_price`, `reserve_price`, `buy_now_price`, `bid_step` | float | (`type=auction`) |
| `prebid_active` | 0/1 | (`type=auction`) |
| `video_url` | string | линк към видео (алтернатива на качено видео) |
| `service_history`, `known_defects`, `modifications`, `extras`, `equipment`, `additional_info` | string | описание |
| `car_info[...]` | | данните на колата: `manufacturer_id`, `model_id`, `variant_id`, `year`, `is_new`, `mileage`, `fuel_id`, `transmission_id`, `drivetrain_id`, `body_type_id`, `engine`, `power_hp`, `battery_kwh`, `ev_range`, `seats`, `doors`, `exterior_color`, `steering` (0 ляв / 1 десен), `city`, `country_id`, `vin` |

`location=bg` → `car_info[city]` е задължително.

Статус: нова резервационна обява става **Активен (6)** веднага, `date_start` = сега, `date_end` = +30 дни.
Редакция на резервационна запазва статуса и датите. Аукционът е Чернова (0).

Отговор: `{ status: 1, obj: CarsAuction }`.

Грешки: `_BC_ERR_AUCTION_NO_ACCESS`, `_BC_ERR_AUCTION_NOT_EDITABLE`, `_BC_ERR_SELLER_NOT_ACTIVE`, `_BC_ERR_SELLER_NO_BANK_INFO`,
`_BC_ERR_SELLER_NO_VAT_CHARGING`, `_BC_ERR_AUCTION_CITY_REQUIRED`.

### `POST /cars_auctions_confirm/<id>` 🔒 — подаване / потвърждение

Проверява задължителните полета и публикува.

- Резервационна в **Активен (6)** → остава активна, срокът (`date_start`/`date_end`) **не се пипа**.
- Резервационна в чернова/корекции → **Активен (6)** за 30 дни.
- Аукцион → **Очаква одобрение (1)**.

Задължителни за потвърждение: `car_info` — `manufacturer_id`, `model_id`, `year`, `mileage`, `fuel_id`, `transmission_id`,
`drivetrain_id`, `body_type_id`, `engine`, `seats`, `doors`, `exterior_color`; `price > 0` (резервация) / `start_price > 0` (аукцион);
видео (качено или `video_url`); `car_info.city` при `location=bg`.

Отговор: `{ status: 1, msg, obj: CarsAuction }`.
Грешки: `_BC_ERR_AUCTION_FIELD_REQUIRED` (`%s` = полето), `_BC_ERR_AUCTION_FIELD_INVALID_NUMBER`, `_BC_ERR_RESERVATION_PRICE_REQUIRED`,
`_BC_ERR_AUCTION_START_PRICE_REQUIRED`, `_BC_ERR_AUCTION_MIN_VIDEO`, `_BC_ERR_AUCTION_CITY_REQUIRED` + тези от `POST /cars_auctions`.

### Медия на обява 🔒 (само продавачът на обявата)

| Endpoint | Параметри | Описание |
|---|---|---|
| `POST /cars_auctions_images` | `auction_id`, `type` (`exterior`/`interior`/`detail`), файлове `images[]` | качва снимки от един тип |
| `POST /cars_auctions_images_order` | `auction_id`, `image_order[]` (id-та) | подрежда снимките; първата става cover |
| `DELETE /cars_auctions_images/<id>` | | трие снимка (не и в Завършил) |
| `POST /cars_auctions_videos` | `auction_id`, файл `video` | качва видео |
| `DELETE /cars_auctions_videos/<id>` | | трие видео (не и в Завършил) |
| `POST /cars_auctions_report` | `auction_id`, файл `report` | качва репорт (PDF) |
| `DELETE /cars_auctions_reports/<id>` | | трие репорт (не и в Активен/Завършил) |
| `POST /cars_auctions_brochure` | `auction_id`, файл `brochure` | брошура (PDF) — една на обява, новата заменя старата |
| `DELETE /cars_auctions_brochure/<id>` | | трие брошурата |

Отговор при качване: `{ status: 1, ... }` със записаните файлове.
Грешки: `_BC_ERR_AUCTION_NO_ACCESS`, `_BC_ERR_IMAGE_TYPE_INVALID`, `_BC_ERR_NO_PHOTOS_UPLOADED`, `_BC_ERR_NO_VIDEO_UPLOADED`,
`_BC_ERR_NO_BROCHURE_UPLOADED`, `_BC_ERR_IMAGES_ORDER_INVALID`, `_BC_ERR_PHOTO_NOT_FOUND`, `_BC_ERR_VIDEO_NOT_FOUND`,
`_BC_ERR_REPORT_NOT_FOUND`, `_BC_ERR_BROCHURE_NOT_FOUND`, `_BC_ERR_AUCTION_CANT_DELETE_PHOTOS` / `_VIDEO` / `_REPORT`.

### Действия по обява 🔒 (само продавачът)

| Endpoint | Параметри | Описание | Отговор |
|---|---|---|---|
| `POST /my_cars_auctions_reserved` | `auction_id`, `reserved` (0/1, задълж.) | маркер „резервирана"; обявата остава активна | `{ status: 1, msg, obj }` |
| `POST /my_cars_auctions_hidden` | `auction_id`, `hidden` (0/1, задълж.) | сваля/връща обявата от сайта; статусът не се пипа | `{ status: 1, msg, obj }` |
| `POST /my_cars_requests_offline` | `auction_id` | „Продадена другаде" — офлайн поръчка + скрива обявата (виж т.8) | `{ status: 1, msg, obj: CarsRequest }` |
| `POST /my_cars_auctions_bump` | `auction_id` | вдига обявата напред в каталога (обновява `date_updated`) | `{ status: 1, msg, obj, date_updated }` |
| `POST /my_cars_auctions_transfer` | `auction_id`, `seller_id` (= user_id на търговеца) | прехвърля обявата на друг активен търговец. Сделките/заявките/огледите остават при стария. Обява със заявка не се мести. Подписът се трие. | `{ status: 1, msg, obj }` |
| `POST /cars_auctions_republish` | `auction_id` | копие на своя обява (без бидове, сделки, дати); резервационна → Активен за 30 дни, аукцион → Очаква одобрение | `{ status: 1, auction_id }` — id на новото копие |
| `DELETE /cars_auctions/<id>` | | изтрива обява: аукцион — само в 0/2; резервационна — и в 6 | `{ status: 1 }` |

Грешки: `_BC_ERR_AUCTION_NO_ACCESS`, `_BC_ERR_AUCTION_NOT_FOUND`, `_BC_ERR_AUCTION_RESERVED_REQUIRED`, `_BC_ERR_AUCTION_HIDDEN_REQUIRED`,
`_BC_ERR_AUCTION_TRANSFER_SAME_SELLER`, `_BC_ERR_SELLER_NOT_FOUND`, `_BC_ERR_AUCTION_TRANSFER_SELLER_NOT_ACTIVE`,
`_BC_ERR_AUCTION_TRANSFER_NO_VAT_RIGHT`, `_BC_ERR_AUCTION_TRANSFER_HAS_REQUESTS`, `_BC_ERR_REPUBLISH_AUCTION_NOT_FOUND`,
`_BC_ERR_AUCTION_DELETE_ONLY_DRAFT`.

### Спецификации в каталога 🔒 (активен търговец)

Спецификациите са общи каталожни данни — редактира ги всеки активен търговец.

**`POST /cars_model_specifications`**

| Параметър | Тип | Описание |
|---|---|---|
| `id` | int | редакция на съществуваща спецификация **или** |
| `title` + `model_id` (+ `variant_id`) | | нова; без `variant_id` вариацията се създава от `title` (или се ползва съществуващата със същото име) |
| `year`, `body_type_id`, `fuel_id`, `drivetrain_id`, `transmission_id`, `battery_type_id`, `adas_level_id`, `seats`, `motors` | int | |
| `power_kw`, `torque_nm`, `battery_kwh`, `range_km` | number | |
| `specs` | object / JSON string | `{ секция: { поле: стойност } }` (виж шаблона в т.2) |
| `videos` | array / text | линкове към видео на **модела** (по един на ред) |
| `images[]` / `image` | файл | снимки на **модела** (общи за всички вариации) |
| `type` | string | тип на качените в заявката снимки: `exterior` (по подразбиране) / `interior` / `detail` |

Снимките на модела (`model.images[]`, `specification.images[]`) имат поле `type` (`exterior` / `interior` / `detail`) —
като снимките на обява. Импортът от autohome го попълва сам; старите снимки са `exterior`.

Отговор: `{ status: 1, obj: CarsSpecification }` (с `videos` и `images`).
Грешки: `_BC_ERR_SELLER_NOT_ACTIVE`, `_BC_ERR_SPECIFICATION_NOT_FOUND`, `_BC_ERR_SPECIFICATION_CREATE_FIELDS`, `_BC_ERR_VARIANT_NOT_FOUND`,
`_BC_ERR_SPECIFICATION_MODEL_MISMATCH`, `_BC_ERR_SPECIFICATION_SPECS_INVALID`.

**`DELETE /cars_model_images/<id>`** — трие снимка на модел. Грешки: `_BC_ERR_SELLER_NOT_ACTIVE`, `_BC_ERR_PHOTO_NOT_FOUND`.

### Нов модел от autohome.com.cn 🔒 (активен търговец)

Когато моделът (или версията) го няма в каталога, търговецът пише името му **на китайски** (както е в autohome.com.cn,
напр. `元UP`, `海狮07 EV`, `比亚迪 夏`) **или поставя линк** от autohome — към модел (`https://www.autohome.com.cn/7538/`)
или към конкретна версия (`https://www.autohome.com.cn/spec/79231`) — **или линк към обява в che168**
(`https://global.che168.com/en/detail/60610681`, виж по-долу). Бекендът намира модела в autohome, AI превежда
версиите в нашия формат и създава модела (ако го няма), вариациите със спецификациите и снимките на модела. Всичко
е в каталога веднага.

- **Моделът го няма** → създава се с всички версии в продажба.
- **Моделът го има** → добавят се само липсващите версии (вече внесените не се пипат; при модели отпреди импорта
  година, която вече я има, не се внася отново — без дубли).
- **Линк към версия** → внася се серията по горното правило + тази версия, дори да не е в продажба; в отговора
  `variant_id` е нейната вариация, за да се избере директно във формата.

Поток на фронта:

1. `POST /cars_model_import` с `name`.
2. `result = candidates` → покажи списъка, търговецът избира → пак `POST /cars_model_import` със `series_id`.
3. `result = existing` → моделът вече е в каталога, продължи с него (`model`, `variants`).
4. `result = started` → импортът тече на заден план. Питай `GET /cars_model_import/<import.id>` на ~3–5 сек.:
   - след **~10–20 сек.** в отговора идват `model` и `variants` (още при `status_id = 1`) → търговецът вече може да
     избере модел и вариация и да продължи с обявата (цена, пробег, снимки…);
   - характеристиките на вариациите се дописват паралелно (`progress_done / progress_total`), обикновено до ~30 сек.;
     при `status_id = 2` са готови — тогава формата може да попълни техническите данни от спецификацията;
   - `status_id = 3` → грешка, покажи `error`.
5. Снимките на модела (`model.images`, с `type`) се свалят в отделен процес и **може да продължат да идват и след
   `status_id = 2`** (до 50 снимки — 30 екстериор + 20 интериор, ≈ 4–5 мин.) — презареди модела по-късно. Търговецът ги взима в обявата с
   `POST /cars_auctions_images_from_model` или качва свои.

**`POST /cars_model_import`**

| Параметър | Тип | Описание |
|---|---|---|
| `name` | string | името на модела на китайски (марката отпред не е задължителна) **или** линк от autohome (модел / версия) **или** линк към обява в che168 |
| `series_id` | int | вместо `name` — избраният кандидат от `candidates` |

**Линк към обява в che168** (`https://global.che168.com/<lang>/detail/<id>`, езикът и query параметрите са по
избор). Обявата носи номерата на серията и версията в autohome. Бекендът ги взима от страницата на обявата и
продължава точно както при линк към версия в autohome: `existing` / `started`, `variant_id` на версията и т.н.
`candidates` не се връща. Отговорът (`existing` и `started`) има в повече:

```json
"che168": { "id": "60610681", "series_id": 6091, "spec_id": 69441 }
```

| Поле | Тип | Описание |
|---|---|---|
| `che168.id` | string | id на обявата в che168 |
| `che168.series_id` | int | серията в autohome |
| `che168.spec_id` | int | версията в autohome (0, ако обявата няма версия — тогава се внася само серията) |

Страницата на обявата се тегли веднъж и се пази 24 h заедно със снимките ѝ. Затова след като моделът е избран,
фронтът може веднага да отвори `POST /cars_auctions_images_che168_preview` със същия линк: снимките идват от кеша,
без нова заявка към che168.

Грешки при линк от che168 — `{ "status": 0, "error": "<текст>", "error_code": "<код>" }` (HTTP 400):

| `error_code` | Кога | Текст (bg) |
|---|---|---|
| `not_found` | обявата не съществува в che168 | „Обявата не е намерена в che168.“ |
| `no_model` | в обявата няма данни за модела | „В обявата в che168 няма данни за модела. Добавете го с линк от autohome.com.cn.“ |
| `source_blocked` | che168 е върнал проверка срещу ботове | „che168 не позволи достъп. Качете снимките ръчно.“ |
| `unreachable` | che168 не отговаря / таймаут | „che168 не отговаря. Опитайте пак.“ |
| `parse_failed` | страницата е с непознат формат | „Снимките не могат да се прочетат. Качете ги ръчно.“ |

Линк, който не е към обява (напр. `https://global.che168.com/en/list`), не се разпознава като che168 и се търси
като име. Грешките от autohome след превода на линка (модел не е намерен, няма версии) са същите като при линк от autohome.

Отговори:

```json
{ "status": 1, "result": "candidates", "candidates": [
  { "brand_id": 15, "brand": "比亚迪", "series_id": 7977, "series": "海狮07 DM-i", "discontinued": false },
  { "brand_id": 15, "brand": "比亚迪", "series_id": 6851, "series": "海狮07 EV", "discontinued": true }
] }
```

```json
{ "status": 1, "result": "existing", "model": { "id": 6434, "title": "Yuan Plus", "manufacturer": {}, "images": [] }, "variants": [ { "id": 19001, "title": "2025 …", "year": 2025 } ], "variant_id": 0 }
```

`existing` = моделът е в каталога и няма какво да се добави. `variant_id` — вариацията на версията от линка (0, ако
не е подаден линк към версия или тя не е при нас). `photos_pending: true` — моделът имаше под 10 снимки и в момента
се допълват от autohome на заден план (до 30 екстериор + 20 интериор) — презареди `model.images` след 4–5 мин.

Същото важи и при `started`: модел с под 10 снимки се допълва; вече свалените не се дублират.

```json
{ "status": 1, "result": "started", "import": { "id": 12, "status_id": 0, "progress_total": 0, "progress_done": 0, "...": "..." } }
```

Ако същият модел вече се внася (от друг търговец), връща се същият импорт.

**`GET /cars_model_import/<id>`** — статусът; вижда го само търговецът, който го е пуснал.

| Поле | Тип | Описание |
|---|---|---|
| `id` | int | |
| `query` | string | написаното от търговеца |
| `series_id`, `series_title`, `brand_title` | | серията в autohome (китайските имена) |
| `status_id` | int | `0` чака, `1` тече, `2` готово, `3` грешка |
| `progress_total`, `progress_done` | int | версии за внасяне / внесени |
| `error` | string | текст на грешката при `status_id = 3` |
| `model_id` | int | създаденият (или намереният) модел |
| `mode` | string | `""` — пълен импорт; `"photos"` — само снимки (`POST /cars_model_photos_import`) |
| `spec_id` | int | версията от линка (0 без линк към версия) |
| `variant_id` | int | при `status_id = 2` — вариацията на `spec_id` (0, ако няма) |
| `model` | CarsModel \| null | при `status_id = 2` — с `manufacturer`, `images` |
| `variants` | CarsModelVariant[] | при `status_id = 2` — `[{ id, model_id, title, year, status_id, sort, autohome_spec_id }]` |
| `date_created`, `date_updated` | datetime | |

Спецификацията на всяка вариация: `GET /cars_model_specifications?variant_id=`.

Грешки (HTTP 400 `{ status: 0, error }`):

| Кога | Текст |
|---|---|
| търговецът не е активен | `_BC_ERR_SELLER_NOT_ACTIVE` |
| без `name` и `series_id` | `[name="name"]`: „Въведете името на модела (на китайски)." |
| моделът го няма в autohome | „Моделът не е намерен в autohome.com.cn — проверете името…" |
| autohome не отговаря | „Няма връзка с autohome.com.cn — опитайте отново по-късно или въведете данните ръчно." |
| autohome са сменили формата | „autohome.com.cn са сменили формата на данните си — импортът временно не работи, въведете данните ръчно." |
| няма версии в продажба | „В autohome.com.cn няма версии в продажба за този модел." |
| AI не успя / няма AI ключ | „Неуспешен превод на характеристиките с AI — опитайте отново." / „Не е настроен AI ключ…" |
| процесът спря (>15 мин. без промяна) | „Импортът спря да отговаря — пуснете го отново." |
| `GET` на чужд/несъществуващ импорт | „Импортът не е намерен." |

**`POST /cars_model_photos_import`** 🔒 (активен търговец) — **само снимките** от autohome към избран модел, без
характеристики и без AI. За бутона „Снимки от autohome": търговецът е избрал модела във формата и поставя линк.

| Параметър | Тип | Описание |
|---|---|---|
| `model_id` | int, задълж. | моделът при нас, към който отиват снимките |
| `link` | string, задълж. | линк от autohome — към версия (`https://www.autohome.com.cn/spec/79231`) или към модел (`https://www.autohome.com.cn/7538/`) |

- Снимките се взимат от **галерията на версията**. При линк към модел — от най-новата версия в продажба.
- До **50 снимки**: 30 екстериор + 20 интериор (`model.images[].type` = `exterior` / `interior`).
- Снимки, които моделът вече има, не се свалят втори път. Ограничението от 10 снимки при пълния импорт тук не важи —
  сваля се дори моделът да има много снимки.
- Ако моделът още не е вързан с autohome, връзва се с модела от линка.

Отговор — както `started` при пълния импорт:

```json
{ "status": 1, "result": "started", "import": { "id": 31, "mode": "photos", "status_id": 0, "model_id": 6434, "progress_total": 0, "progress_done": 0, "...": "..." } }
```

Следи се със същия `GET /cars_model_import/<import.id>` на ~3–5 сек. Тук `progress_total` е броят **нови** снимки
за сваляне, `progress_done` — свалените до момента (≈ 5 сек. на снимка, 50 снимки ≈ 3–4 мин.). При `status_id = 2`
снимките са в `model.images`. `progress_total = 0` при `status_id = 2` значи, че моделът вече ги има всичките.
Свалените снимки се виждат в `model.images` още докато импортът тече.

Грешки:

| Кога | Текст |
|---|---|
| търговецът не е активен | `_BC_ERR_SELLER_NOT_ACTIVE` |
| липсва / грешен `model_id` | `[name="model_id"]`: „Изберете модел." |
| липсва `link` или не е линк към autohome | `[name="link"]`: „Въведете линк към модела или версията в autohome.com.cn." |
| моделът е вързан с друг модел в autohome | „Линкът е към друг модел в autohome.com.cn, не към избрания." |
| моделът от линка го няма в autohome | „Моделът не е намерен в autohome.com.cn — проверете името…" |
| autohome не отговаря / сменен формат | същите текстове като при пълния импорт |
| в галерията няма снимки (`status_id = 3`) | „В autohome.com.cn няма снимки за тази версия." |
| друга грешка при свалянето (`status_id = 3`) | „Снимките не можаха да бъдат свалени — опитайте отново." |

**`POST /cars_auctions_images_from_model`** 🔒 (само продавачът на обявата) — копира снимки на модела в обявата
(като нови снимки на обявата — после се подреждат/трият като останалите). Слагат се след вече качените.

| Параметър | Тип | Описание |
|---|---|---|
| `auction_id` | int, задълж. | |
| `image_ids[]` | int[] | id-та от `model.images` |
| `type` | string | по избор: `exterior` / `interior` / `detail` — за всички подадени снимки. **Без него всяка снимка
влиза с типа си от модела** (`model.images[].type`) — така може всички наведнъж |

Отговор: `{ status: 1, objs: CarsAuctionImage[] }`. Грешки: `_BC_ERR_AUCTION_NO_ACCESS`, `_BC_ERR_PHOTO_NOT_FOUND` (нито една
снимка не е копирана).

### Снимки от обява в che168 🔒

Търговецът поставя линк към обява в global.che168.com, вижда снимките ѝ и отмята кои да се
копират в неговата обява. Копираните са негови снимки (пренареждат се и се трият като качените).
Само autochina.bg. Задание и поток: `che168_photo_import.md`.

**`POST /cars_auctions_images_che168_preview`** 🔒 (активен търговец) — списъкът снимки от обявата в che168.
Нищо не записва. Не иска обява — работи и преди първия запис на черновата.

| Параметър | Тип | Описание |
|---|---|---|
| `link` | string, задълж. | линк към обявата: `https://global.che168.com/<lang>/detail/<id>` (езикът и query параметрите са по избор) |

Отговор:

```json
{
  "status": 1,
  "source": { "site": "che168", "id": "60610681", "title": "ZEEKR Zeekr 001 2025 WE Edition 95kWh AWD" },
  "images": [
    {
      "url":   "https://erscglobal2.autoimg.cn/escimg/auto/g34/M08/2D/16/autohomecar__ChtpWGsCsEKAd2kHAANka1cxpqM778.jpg",
      "thumb": "https://erscglobal2.autoimg.cn/escimg/auto/g34/M08/2D/16/480x360_c42_autohomecar__ChtpWGsCsEKAd2kHAANka1cxpqM778.jpg.webp"
    }
  ]
}
```

| Поле | Тип | Описание |
|---|---|---|
| `source.site` | string | винаги `che168` |
| `source.id` | string | id на обявата в che168 |
| `source.title` | string | името на колата в che168 (може да е празно) |
| `images[].url` | string | оригиналът (JPEG). Праща се **непроменен** в `cars_auctions_images_from_url` |
| `images[].thumb` | string | миниатюра 480×360 (WebP) — зарежда се директно от CDN-а на che168, без прокси |

Редът на снимките е като в che168 (първата обикновено е предницата). Дублираните адреси са махнати.

**Кеш:** успешният преглед се пази на сървъра **24 h** по id на обявата. Повторно отваряне на същата
обява (същото id, независимо от езика в линка и query параметрите) връща същия отговор, без заявка към che168.
Грешките не се кешират.

Грешки — `{ "status": 0, "error": "<текст>", "error_code": "<код>" }` (HTTP 400):

| `error_code` | Кога | Текст (bg) |
|---|---|---|
| `invalid_link` | линкът не е към обява в che168 (id-то трябва да е 5–12 цифри) | „Линкът не е към обява в che168.“ |
| `not_found` | обявата не съществува в che168 | „Обявата не е намерена в che168.“ |
| `no_photos` | обявата няма снимки | „Обявата в che168 няма снимки.“ |
| `source_blocked` | che168 е върнал проверка срещу ботове | „che168 не позволи достъп. Качете снимките ръчно.“ |
| `unreachable` | che168 не отговаря / таймаут | „che168 не отговаря. Опитайте пак.“ |
| `parse_failed` | страницата е с непознат формат | „Снимките не могат да се прочетат. Качете ги ръчно.“ |

Без `error_code`: „Акаунтът ви не е активен.“ (търговецът не е активен), „Login first“ (без токен).

> ⚠️ che168 (Tencent EdgeOne) блокира IP-то на сървъра — понякога още след първия преглед — за 4–12 часа и
> тогава всеки преглед на нова обява връща `source_blocked` (кешираните продължават да идват). Бутонът „Покажи снимките“ да не се натиска автоматично
> (например при всяка промяна на полето) — само при изрично натискане. Изключение: след `POST /cars_model_import`
> с линк от che168 прегледът със същия линк може да се отвори сам — идва от кеша.

**`POST /cars_auctions_images_from_url`** 🔒 (само продавачът на обявата) — копира избраните снимки в обявата.
Слагат се след вече качените. Всяка снимка се тегли и обработва около 6 секунди — **пращайте на порции по 5**
(порция от 5 е около 30 s).

| Параметър | Тип | Описание |
|---|---|---|
| `auction_id` | int, задълж. | обявата (при нова — след записа на черновата) |
| `urls[]` | string[], задълж. | `images[].url` от прегледа, **най-много 10** |
| `type` | string | по избор: `exterior` / `interior` / `detail` — за всички подадени снимки. Без него — `exterior` |

Приемат се само адреси от `https://erscglobal2.autoimg.cn/escimg/…` (`.jpg` / `.jpeg` / `.png` / `.webp`).
Ако оригиналът не се свали, бекендът опитва варианта 1400 px.

Отговор — частичен успех е `status 1`; неуспелите адреси са във `failed`:

```json
{
  "status": 1,
  "objs": [ { "id": 901, "object_id": 123, "filename": "123-oKOCpF2qgY6ufTDTJQEz.webp", "type": "exterior", "sort_order": 16, "url": "https://r2.expozy.com/autochinabg/cars/auctions/123/123-oKOCpF2qgY6ufTDTJQEz.webp" } ],
  "failed": [ "https://erscglobal2.autoimg.cn/escimg/…" ]
}
```

`objs[]` е `CarsAuctionImage` (схема 15.4).

Грешки (`status 0`):

| Кога | Текст (bg) |
|---|---|
| чужда обява | „Нямате достъп до тази обява.“ |
| повече от 10 адреса | „Най-много 10 снимки на заявка.“ |
| адрес извън che168 (нищо не се тегли; адресът е във `failed`) | „Адресът на снимката не е от che168.“ |
| нито една снимка не е копирана (`failed` е пълен) | „Снимката не е намерена“ |

---

## 8. Заявки — резервация, покупка, лизинг

Една заявка (`CarsRequest`) с четири типа:

| `type` | Действие | Дължимо (`amount`) |
|---|---|---|
| `reservation` | „Резервирай" — кола в Китай / на път | такса 10% от цената |
| `purchase` | „Купи сега" — кола в БГ | цялата цена |
| `leasing` | кандидатстване за лизинг | 0 |
| `offline` | „Продадена другаде" — продавачът отбелязва продажба по друг канал; без клиент и без плащания | цената (само за справка, `due_amount` = 0) |

Статуси на заявка:

| id | | |
|---|---|---|
| 0 | Нова | подадена, нищо не е платено |
| 1 | Частично платена | капаро / такса |
| 2 | Платена | цялата сума |
| 3 | Приключена | колата е предадена |
| 4 | Отказана | |
| 5 | Анулирана | от клиента |
| 6 | Одобрена | само лизинг |
| 7 | Продадена извън сайта / Sold off-site | само `offline`; краен статус като 3 |

Плащанията са **по банка** — въвежда ги продавачът (или админът). Първото плащане / одобрение сваля обявата (Завършил).

### `POST /cars_reservations` 🔒 / `POST /cars_purchases` 🔒

Клиентът заявява резервация / покупка. Само за **Активна** резервационна обява, само клиент, не по собствена обява.
Резервацията е за коли извън БГ (`can_reserve`), покупката — за коли в БГ (`can_buy_now`).

| Параметър | Тип | Задължителен | Описание |
|---|---|---|---|
| `auction_id` | int | да | |
| `names`, `email`, `phone` | string | не | по подразбиране — от профила |
| `city`, `note` | string | не | |

Огледът се заявява отделно — `POST /cars_inspections`.

Отговор: `{ status: 1, obj: CarsRequest }`.
Грешки: `_BC_ERR_RESERVATION_NOT_FOUND`, `_BC_ERR_RESERVATION_NOT_AVAILABLE`, `_BC_ERR_PURCHASE_NOT_AVAILABLE`,
`_BC_ERR_RESERVATION_OWN`, `_BC_ERR_RESERVATION_NO_CLIENT`.

### `POST /cars_leasing_applications` 🔓 — лизинг (и за гости)

| Параметър | Тип | Задължителен | Описание |
|---|---|---|---|
| `auction_id` | int | да | само обява, за която `can_lease = true` (кола в БГ) |
| `names`, `email`, `phone` | string | да | |
| `city`, `note` | string | не | |
| `down_payment_percent` | float | да | |
| `months` | int | да | |
| `residual_percent` | float | не | по подразбиране от схемата |

Нов/употребяван се чете от обявата. Изчислението е на сървъра (виж `GET /cars_leasing_scheme`).
Отговор: `{ status: 1, obj: CarsRequest }`. Грешки: `_BC_ERR_LEASING_FIELD_REQUIRED`, `_BC_ERR_LEASING_EMAIL_INVALID`,
`_BC_ERR_LEASING_NOT_AVAILABLE` + грешките на калкулатора.

### `POST /my_cars_requests_offline` 🔒 (продавач)

„Продадена другаде": колата е продадена по друг канал (шоурум, mobile.bg…). Създава поръчка `type = offline` направо в
статус 7 и скрива обявата от сайта (`hidden = 1`; статусът на обявата не се пипа).

| Параметър | Тип | Задължителен | Описание |
|---|---|---|---|
| `auction_id` | int | да | своя обява |

В поръчката: `user_id = 0`; `names`, `email`, `phone`, `city`, `note`, `payment_method` са `""`; `total_price` = `amount` =
цената на обявата към момента; `due_amount` = 0; `payments` = `[]`.

Отговор: `{ status: 1, msg, obj: CarsRequest }`.

| Грешка | Кога | Текст (bg) |
|---|---|---|
| `_BC_ERR_AUCTION_NOT_FOUND` | няма такава обява | „Аукционът не е намерен.“ |
| `_BC_ERR_AUCTION_NO_ACCESS` | чужда обява | „Нямате достъп до тази обява.“ |
| `_BC_ERR_OFFLINE_AUCTION_NOT_ALLOWED` | обявата е чернова (0) или приключена (7) | „Чернова или приключена обява не може да се отбележи като продадена извън сайта.“ |
| `_BC_ERR_OFFLINE_HAS_ACTIVE_REQUEST` | по обявата има онлайн заявка в статус 0, 1, 2 или 6 | „По обявата има активна заявка. Първо я приключете или откажете.“ |
| `_BC_ERR_OFFLINE_EXISTS` | вече има офлайн поръчка в статус 7 | „Обявата вече е отбелязана като продадена извън сайта.“ |

Архивираните онлайн заявки също се броят за активни (и в `active_requests`), ако са в статус 0, 1, 2 или 6. Търговецът ги
вижда само в архива (`GET /my_cars_requests?archived=1`) и първо трябва да ги приключи или откаже там.

Имената на грешките са на константите в бекенда — в отговора идва само текстът (`error`) на езика на заявката.

Докато поръчката е в статус 7, нова резервация, покупка или лизинг по обявата се отказва
(`_BC_ERR_RESERVATION_NOT_AVAILABLE` / `_BC_ERR_LEASING_NOT_AVAILABLE`) — напр. от отворена стара страница.

### `POST /my_cars_requests_offline_buyer` 🔒 (продавач)

Данни на купувача към своя офлайн поръчка — за договора за продажба. Договорът се печата от фронта, бекендът само пази данните.

| Параметър | Тип | Задължителен | Описание |
|---|---|---|---|
| `request_id` | int | да | своя заявка с `type = offline` |
| `names`, `phone`, `email` | string | не | купувачът |
| `company_name`, `company_eik`, `company_address`, `company_rep` | string | не | фирма купувач |
| `vin` | string | не | |
| `mileage_note` | string | не | |

Сменят се само подадените полета, празен низ изчиства полето. Форматът на ЕИК, VIN и имейл не се проверява, само дължината — до 255 символа на поле.
Може при всеки статус на поръчката (7 и 4).

Отговор: `{ status: 1, msg, obj: CarsRequest }` — данните са в `obj.offline_buyer`.

| Грешка | Кога | Текст (bg) |
|---|---|---|
| `_BC_ERR_REQUEST_NO_ACCESS` | чужда или несъществуваща заявка | „Нямате достъп до тази заявка.“ |
| `_BC_ERR_REQUEST_NOT_OFFLINE` | онлайн заявка | „Данни за купувач се въвеждат само към продажба извън сайта.“ |
| `_BC_ERR_OFFLINE_BUYER_TOO_LONG` | поле над 255 символа | „Всяко поле за купувача може да е до 255 символа.“ |

### `GET /my_cars_requests` 🔒

Заявките на логнатия — като клиент **и** като продавач. Масив от [CarsRequest](#156-заявка), подреден по `id` DESC. `admin_notes` винаги е `""`.

| Параметър | Тип | Описание |
|---|---|---|
| `type` | string | `reservation` / `purchase` / `leasing` — филтрира **само** частта „като клиент" |
| `archived` | 1 | само архивираните (като продавач) — виж [архив](#архив) |

Офлайн поръчките (`type = offline`) излизат в частта „като продавач" (в `GET /my_cars_reservations` ги няма).

Съвместимост (стари): `GET /my_cars_reservations` (резервации + покупки), `GET /my_cars_leasing_applications` (лизинг като клиент).

### `POST /my_cars_requests_status` 🔒 (продавач)

| Параметър | Тип | Задължителен | Описание |
|---|---|---|---|
| `request_id` | int | да | своя заявка |
| `status_id` | int | да | онлайн заявка — всеки статус от 0 до 6 (0 е валидна стойност); офлайн поръчка — само 7 и 4 |

**Офлайн поръчка** (`type = offline`):

- 7 → 4 („Отказана") — обявата се връща на сайта (`hidden = 0`), ако я е скрила поръчката. Ако е била скрита още преди нея, остава скрита.
- 4 → 7 — обявата се скрива отново. Важат същите проверки и грешки като при `POST /my_cars_requests_offline`.
- друг статус → `_BC_ERR_REQUEST_STATUS_NOT_ALLOWED`. Същата грешка идва и за 7 при онлайн заявка.

Отказан лизинг праща мейл на кандидата. Грешки: `_BC_ERR_REQUEST_NO_ACCESS`, `_BC_ERR_REQUEST_STATUS_NOT_ALLOWED`, `_BC_ERR_REQUEST_STATUS_REQUIRED`.

### `POST /my_cars_requests_payments` 🔒 (продавач)

Въвежда получено плащане по своя заявка (резервация/покупка). Сборът движи статуса: частично → платена.

| Параметър | Тип | Задължителен | Описание |
|---|---|---|---|
| `request_id` | int | да | |
| `amount` | float | да | > 0 |
| `payment_date` | string | не | `Y-m-d`, по подразбиране днес |

Отговор: `{ status: 1, obj: CarsRequestPayment }`. Грешки: `_BC_ERR_REQUEST_NO_ACCESS`, `_BC_ERR_PAYMENT_NOT_ALLOWED` (лизинг и офлайн поръчка), `_BC_ERR_PAYMENT_AMOUNT_INVALID`.

### `DELETE /my_cars_requests_payments/<id>` 🔒 (продавач)

Изтрива въведено плащане; статусът се преизчислява. Грешки: `_BC_ERR_PAYMENT_NOT_FOUND`, `_BC_ERR_REQUEST_NO_ACCESS`.

### `POST /my_cars_requests_archive` 🔒 (продавач)

Виж [архив](#архив). Параметри: `request_id` (int, задълж.), `archived` (1 архивира / 0 разархивира, по подразбиране 1).
Отговор: `{ status: 1, msg, obj: CarsRequest }`. Грешка: `_BC_ERR_REQUEST_NO_ACCESS`.

### Архив

Огледите, заявките и сделките имат поле **`archived`** (bool).

- **Архивира само продавачът** — по огледи/заявки за своите обяви и по своите сделки.
- Архивираният обект изчезва **само от неговия** списък. **Купувачът го вижда винаги.**
- Админът не архивира; в админ панела се виждат всички.

| Заявка | Частта „като купувач" | Частта „като продавач" |
|---|---|---|
| без `archived` | всички | **само неархивираните** |
| `?archived=1` | *не се връща* | **само архивираните** |

> **Промяна в поведението (2026-10-15):** преди продавачът получаваше всичките си обекти;
> сега архивираните не излизат без `?archived=1`.

---

## 9. Огледи

Купувачът заявява оглед; продавачът го потвърждава. Статуси (`GET /cars_inspections_statuses` 🔓):

| id | title |
|---|---|
| 0 | Изчакващ |
| 1 | Одобрен |
| 2 | Отказан от продавача |
| 3 | Отказан от купувача |

### `POST /cars_inspections` 🔒

**Без `inspection_id` → нова заявка (купувачът):**

| Параметър | Тип | Задължителен | Описание |
|---|---|---|---|
| `auction_id` | int | да | |
| `inspection_date` | string | да | `Y-m-d` |
| `inspection_time` | string | не | `H:i` |
| `names`, `phone_code`, `phone` | string | не | по подразбиране от профила |

**С `inspection_id` → редакция (продавачът по обявата):** `inspection_date`, `inspection_time`, `status_id` (0 / 1).
Преход към Одобрен праща известие на купувача.

Отговор: `{ status: 1, obj: CarsInspection }`.
Грешки: `_BC_ERR_AUCTION_NOT_FOUND`, `_BC_ERR_INSPECTION_DATE_REQUIRED`, `_BC_ERR_INSPECTION_NO_ACCESS`, `_BC_ERR_INSPECTION_STATUS_INVALID`.

### `GET /my_cars_inspections` 🔒

Огледите на логнатия — като купувач и като продавач. Масив от [CarsInspection](#157-оглед), `id` DESC.

| Параметър | Тип | Описание |
|---|---|---|
| `status_id` | int | 0, 1, 2, 3 — без него всички |
| `archived` | 1 | само архивираните (като продавач) |

### `POST /my_cars_inspections_cancel` 🔒

Отказ — и от купувача, и от продавача, и в двата активни статуса. Статусът се избира според това кой отказва; другата страна получава известие.

| Параметър | Тип | Задължителен |
|---|---|---|
| `inspection_id` | int | да |

Грешки: `_BC_ERR_INSPECTION_NO_ACCESS`, `_BC_ERR_INSPECTION_ALREADY_CANCELLED`.

### `POST /my_cars_inspections_archive` 🔒 (продавач)

Виж [архив](#архив). `inspection_id` (int, задълж.), `archived` (1/0, по подразбиране 1).
Отговор: `{ status: 1, msg, obj: CarsInspection }`. Грешка: `_BC_ERR_INSPECTION_NO_ACCESS`.

---

## 10. Аукцион — наддаване, депозити, наблюдавани

Важи за обяви с `type=auction`. За наддаване клиентът трябва да има **активен депозит**.

| Endpoint | Параметри | Описание | Отговор / грешки |
|---|---|---|---|
| `POST /cars_auctions_bids` 🔒 | `auction_id`, `amount` | бид по Активен аукцион | `{ status: 1, obj }`; `_BC_ERR_BID_AUCTION_NOT_LIVE`, `_BC_ERR_BID_OWN_AUCTION`, `_BC_ERR_BID_NO_CLIENT_PROFILE`, `_BC_ERR_BID_NO_DEPOSIT`, `_BC_ERR_BID_AMOUNT_TOO_LOW`, `_BC_ERR_BID_STEP_INVALID`, `_BC_ERR_NOT_AUCTION_TYPE` |
| `POST /cars_auctions_prebids` 🔒 | `auction_id`, `amount` | pre-bid по Предстоящ аукцион (`prebid_active`) | `_BC_ERR_PREBID_NOT_SCHEDULED`, `_BC_ERR_PREBID_NOT_ENABLED`, `_BC_ERR_PREBID_OWN_AUCTION`, `_BC_ERR_PREBID_AMOUNT_TOO_LOW` |
| `GET /my_cars_auctions_prebids?auction_id=` 🔒 | `auction_id` (int, задълж.) | pre-bid-ът на логнатия за обявата | `CarsAuctionPrebid` `{ id, auction_id, user_id, amount, date_created, date_updated }`; ако няма pre-bid — същият обект с `id: 0`, `amount: 0`, датите `null`; без `auction_id` → HTTP 400 `errors["[name=\"auction_id\"]"]` |
| `POST /cars_auctions_buy_now` 🔒 | `auction_id` | купува аукцион на buy-now цена; аукционът приключва | `{ status: 1, msg }`; `_BC_ERR_BUYNOW_NOT_LIVE`, `_BC_ERR_BUYNOW_NOT_AVAILABLE`, `_BC_ERR_BUYNOW_OWN_AUCTION`, `_BC_ERR_BUYNOW_NO_DEPOSIT` |
| `POST /cars_deposits` 🔒 | | депозит — Stripe checkout | `{ status: 1, deposit_id, checkout_url }` |
| `GET /my_cars_deposits` 🔒 | | депозитите на клиента (статусът се синхронизира със Stripe) | `CarsDeposit[]` |
| `POST /cars_deposits_refund` 🔒 | `deposit_id` | заявка за връщане (само Активен депозит) | `_BC_ERR_DEPOSIT_NOT_FOUND`, `_BC_ERR_DEPOSIT_NO_ACCESS`, `_BC_ERR_DEPOSIT_REFUND_ONLY_ACTIVE`, `_BC_ERR_DEPOSIT_REFUND_PENDING_EXISTS` |
| `POST /cars_auctions_watchlist` 🔒 | `auction_id` | добавя в наблюдавани (само публична обява) | `_BC_ERR_WATCHLIST_AUCTION_NOT_FOUND`, `_BC_ERR_WATCHLIST_ALREADY_ADDED` |
| `DELETE /cars_auctions_watchlist?auction_id=` 🔒 | | маха от наблюдавани | `_BC_ERR_WATCHLIST_NOT_IN_LIST` |
| `GET /my_cars_auctions_watchlist` 🔒 | | наблюдаваните обяви | `CarsAuction[]` |

Статуси на депозит: 1 Изчакващ, 2 Активен, 3 Блокиран, 4 Върнат, 5 Конфискуван.

---

## 11. Сделки

Сделка (`CarsAuctionDeal`) се създава автоматично при приключил аукцион с победител или при buy now.

Статуси на сделка:

| id | |
|---|---|
| 1 | Очаква контраоферта |
| 3 | Контраофертата е отказана |
| 4 | Начална |
| 5 | Потвърдена |
| 6 | Платена комисионна |
| 7 | Платена сума |
| 8 | Предадена (двете страни потвърдили) |
| 10 | Приключена (от админ) |
| 20 | Анулирана |
| 21 | Анулирана — купувачът не потвърди |
| 22 | Анулирана — неплатена комисионна |
| 23 | Анулирана — неплатена сума |

### `GET /my_deals` 🔒

Сделките на логнатия — като купувач и като продавач. Масив от [CarsAuctionDeal](#158-сделка).

| Параметър | Тип | Описание |
|---|---|---|
| `id` | int | една сделка (само за участник), с пълен VIN; **не се влияе** от архива |
| `archived` | 1 | само архивираните (като продавач) |

Грешки: `_BC_ERR_DEAL_NOT_FOUND`, `_BC_ERR_DEAL_NO_ACCESS`.

### `GET /my_deals_counter_offers?deal_id=` 🔒

Контраофертите по сделка (само участник): масив от `{ id, deal_id, amount, note, status (pending|accepted|rejected|expired), expires_at, responded_at, ... }`.

### `GET /my_deal_payment?deal_id=` 🔒

Плащането на комисионната по сделка: `{ id, deal_id, buyer_id, amount, stripe_intent_id, date_created, date_updated }` (`id: 0`, ако няма).

### Действия по сделка 🔒

Всички приемат `deal_id` (int, задължителен).

| Endpoint | Кой | Описание | Грешки |
|---|---|---|---|
| `POST /cars_auctions_deals_offer` | редуват се | оферта с цена; продавачът започва. + `amount` (задълж.), `note` | `_BC_ERR_OFFER_MAX_ROUNDS`, `_BC_ERR_OFFER_NOT_YOUR_TURN`, `_BC_ERR_OFFER_AMOUNT_REQUIRED`, `_BC_ERR_OFFER_AMOUNT_TOO_LOW` |
| `POST /cars_auctions_deals_accept` | чийто ред е | приема активната оферта (без оферта — продавачът приема top bid-а) | `_BC_ERR_OFFER_NOT_TURN`, `_BC_ERR_OFFER_NONE_ACTIVE`, `_BC_ERR_OFFER_EXPIRED` |
| `POST /cars_auctions_deals_reject` | чийто ред е | отказва — сделката се затваря | `_BC_ERR_OFFER_NOT_TURN` |
| `POST /cars_auctions_deals_confirm` | двете страни | потвърждава Начална сделка в срока (24 ч) | `_BC_ERR_DEAL_NOT_INITIAL`, `_BC_ERR_DEAL_CONFIRM_DEADLINE`, `_BC_ERR_DEAL_ALREADY_CONFIRMED`, `_BC_ERR_DEAL_NO_ACCESS` |
| `POST /cars_auctions_deals_cancel` | двете страни | отказ в статуси 1, 4, 5. Купувач → депозитът се конфискува; продавач → депозитът се отключва | `_BC_ERR_DEAL_NOT_CANCELLABLE` |
| `POST /cars_auction_payments` | купувачът | плащане на комисионната (Stripe) — сделката трябва да е Потвърдена | `{ status: 1, checkout_url }`; `_BC_ERR_DEAL_NOT_CONFIRMED`, `_BC_ERR_COMMISSION_ALREADY_PAID` |
| `POST /cars_auctions_deals_payment_received` | продавачът | потвърждава получено плащане | `_BC_ERR_DEAL_NOT_COMMISSIN_PAYED`, `_BC_ERR_DEAL_SELLER_PAYMENT_ADMIN` |
| `POST /cars_auctions_deals_handover` | двете страни | продавачът — предал, купувачът — приел. При двете → 8 | `_BC_ERR_DEAL_NOT_AUCTION_PAYED`, `_BC_ERR_DEAL_ALREADY_HANDOVER_BUYER` / `_SELLER` |
| `POST /my_deals_archive` | продавачът | [архив](#архив) + `archived` (1/0, по подразбиране 1) | `_BC_ERR_DEAL_NOT_FOUND`, `_BC_ERR_DEAL_NO_ACCESS` |

Всички връщат `{ status: 1, ... }`; навсякъде е възможна и `_BC_ERR_DEAL_NOT_FOUND` / `_BC_ERR_DEAL_NO_ACCESS`.

---

## 12. Калкулатори и справочни данни

### `GET /cars_calculator` 🔓 — крайна цена с доставка и мито

| Параметър | Тип | Задължителен | Описание |
|---|---|---|---|
| `auction_id` | int | да | обявата (трябва да има страна на произход) |
| `port_id` | int | да | `GET /cars_shipping_ports` |
| `tax_id` | int | да | `GET /cars_customs_taxes` |

```json
{
  "final_price": {
    "lot_price": 20000, "custom_price": false, "auction_fee": 800, "fee_percent": 4,
    "shipping": 100, "total": 20900,
    "port": { "id": 6, "city": "Burgas", "country_code": "BG", "title": "Бургас, България" },
    "country": { "id": 102, "code": "CN", "title": "Китай" },
    "error": ""
  },
  "customs": {
    "show": true, "customs_value": 20900, "tax_rate": 22, "tax_amount": 4598,
    "vat_rate": 20, "vat_amount": 5099.6, "total": 9697.6,
    "tax": { "id": 3, "title": "Камион", "rate": 22 },
    "error": ""
  },
  "error": ""
}
```

Грешка (напр. обява без страна на произход): `{ status: 0, error }`.

### `GET /cars_leasing_scheme` 🔓

Схемата на лизинговия калкулатор — фронтът смята вноските локално; авторитетното изчисление е при кандидатстване.

```json
{
  "interest": { "new": 7.95, "used": 8.95 },
  "min_months": 12, "max_months": 60, "default_months": 60, "months_step": 1,
  "min_down_payment_percent": 20, "max_down_payment_percent": 60, "default_down_payment_percent": 30,
  "down_payment_step": 1,
  "down_payment_tiers": [
    { "price_from": 100000, "min_percent": 20 },
    { "price_from": 50000,  "min_percent": 20 },
    { "price_from": 0,      "min_percent": 20 }
  ],
  "min_residual_percent": 10, "max_residual_percent": 40, "default_residual_percent": 20, "residual_step": 1,
  "min_price": 5000, "max_price": 250000,
  "examination_fee_percent": 1.5, "vat_divider": 1.2
}
```

`down_payment_tiers` — минималната първоначална вноска според цената на колата. Проверяват се отгоре надолу и важи
първият праг, за който `цена >= price_from`. В момента всички прагове са **20%** — минимумът не зависи от цената.
`min_down_payment_percent` е базовият минимум (последният праг).

> **Промяна (2026-10-16):** минималната първоначална вноска е **20% за всички цени** (беше 10% / 40% от 50 000 / 50% от 100 000).
> Слайдерът не бива да позволява под 20%; по-ниска стойност при `POST /cars_leasing_applications` връща грешка от калкулатора.
> Структурата `down_payment_tiers` остава, за да може праговете да се върнат без промяна по фронта.

### Справочни

| Endpoint | Връща |
|---|---|
| `GET /cars_shipping_ports` 🔓 | `[{ id, city, country_code, sort_order, status_id, title }]` |
| `GET /cars_customs_taxes` 🔓 | `[{ id, title, rate, sort, status_id }]` — ставки на мито по вид МПС |
| `GET /cars_platform_bankinfo` 🔒 | банковата сметка на платформата: `{ id, bank_name, iban, names }` |

---

## 13. Въпроси и отговори (Q&A)

| Endpoint | Параметри | Описание |
|---|---|---|
| `POST /qa` 🔒 | `product_id` (= auction_id), `text` | въпрос по обява (чака модерация, `status_id = 0`) |
| `POST /qa_answer` 🔒 | `qa_id`, `text` | отговор от продавача на обявата |

Четенето е през ядрените Q&A endpoint-и.

---

## 14. Служебни — не за фронта

| Endpoint | Описание |
|---|---|
| `POST /stripe_webhook`, `POST /stripe_webhook_deposit` | Stripe webhooks (`payload`, `stripe_signature`) |
| `POST /cron_test`, `POST /cron_calculate_finalprice` | ръчно пускане на крона — само за разработка |

---

## 15. Схеми

Типовете са по реалните отговори. `object` = вложен обект, `X[]` = масив.

### 15.1. Каталог автомобили

**CarsManufacturer** — `id` int, `title` string, `status_id` int, `sort` int, `top` bool, `logo` Image.

**CarsModel** — `id` int, `manufacturer_id` int, `title` string, `status_id` int, `sort` int, `videos_json` string,
`videos` string[] (линкове), `manufacturer` CarsManufacturer, `image` Image (първата), `images` Image[].

**CarsModelVariant** — `id` int, `model_id` int, `title` string, `year` int, `status_id` int, `sort` int.

**CarsSpecification**

| Поле | Тип | |
|---|---|---|
| `id`, `model_id`, `variant_id` | int | |
| `title` | string | името на вариацията |
| `year` | int | |
| `body_type_id`, `fuel_id`, `drivetrain_id`, `transmission_id`, `battery_type_id`, `adas_level_id` | int | |
| `power_kw`, `torque_nm`, `range_km`, `seats`, `motors` | int | |
| `battery_kwh` | float | |
| `specs` | string | JSON `{ секция: { поле: стойност } }` |
| `views_count` | int | |
| `videos` | string[] | видеата на модела |
| `images` | Image[] | снимките на модела |
| `status_id`, `sort` | int | |

### 15.2. Каталог мотоциклети

**MotoManufacturer** — `id`, `title`, `title_cn`, `source_id` (string), `status_id`, `sort`, `top` bool, `logo` Image.

**MotoModel** — `id`, `manufacturer_id`, `title`, `title_cn`, `source_id`, `type_id`, `energy_id`, `status_id`, `sort`, `manufacturer` MotoManufacturer, `image` Image.

**MotoModelVariant** — `id`, `model_id`, `title`, `title_cn`, `source_id`, `year`, `price`, `status_id`, `sort`.

**MotoSpecification** — `id`, `model_id`, `variant_id`, `title`, `year`, `type_id`, `category_id`, `energy_id`, `origin`, `license` string,
`price`, `displacement_cc`, `cylinders`, `cooling_id`, `torque_nm`, `emission_std` string, `fuel_tank_l`, `battery_type_id`,
`voltage_v`, `capacity_ah`, `battery_kwh` float, `range_km`, `range_const_km`, `charge_time_h`, `motor_layout` string,
`power_kw` float, `power_ps`, `drive_id`, `top_speed_kmh`, `seat_height_mm`, `wheelbase_mm`, `length_mm`, `width_mm`, `height_mm`,
`weight_kg`, `abs` string, `cbs` string, `specs` string (JSON), `status_id`, `sort`,
и вложени `type`, `category`, `energy`, `battery_type`, `cooling`, `drive` — MotoNomenclature.

### 15.3. Каталог камиони

**TruckManufacturer** — като MotoManufacturer.

**TruckModel** (серия) — `id`, `manufacturer_id`, `title`, `title_cn`, `source_id`, `category_id`, `tonnage_id`, `sale_status` int, `status_id`, `sort`, `manufacturer`, `image` Image.

**TruckModelVariant** — `id`, `model_id`, `title`, `title_cn`, `source_id`, `announcement_code` string, `discontinued` bool, `status_id`, `sort`.

**TruckSpecification** — `id`, `model_id`, `variant_id`, `title`, `category_id`, `tonnage_id`, `energy_id`, `emission_id`, `drive_form_id`,
`cab_id`, `body_type_id`, `announcement_code`, `origin` string, `wheelbase_mm`, `length_mm`, `width_mm`, `height_mm`, `curb_weight_kg`,
`gross_weight_kg`, `payload_kg`, `front_axle_kg`, `rear_axle_kg`, `cargo_length_mm`, `cargo_width_mm`, `cargo_height_mm`,
`engine_brand`, `engine_model` string, `displacement_l`, `power_kw` float, `power_hp`, `torque_nm`, `cylinders`, `fuel_cn` string,
`transmission_model` string, `gears_forward`, `battery_type_id`, `battery_brand` string, `battery_kwh`, `range_km`, `motor_model` string,
`motor_power_kw`, `seats`, `seat_rows`, `top_speed_kmh`, `tire_size` string, `tire_count`, `abs` string, `specs` string (JSON), `status_id`, `sort`,
и вложени `category`, `tonnage`, `energy`, `emission`, `drive_form`, `cab`, `body_type`, `battery_type` — TruckNomenclature.

### 15.4. Обява

**CarsAuctionFrontend** — публичният изглед (каталог, `GET /cars_auctions`). Без `vin`, `reserve_price`, `admin_notes`, `hidden`.

| Поле | Тип | Описание |
|---|---|---|
| `id`, `user_id` | int | `user_id` = продавачът |
| `title` | string | |
| `status_id` | int | виж статусите в т.5 |
| `type` | string | `reservation` / `auction` |
| `location` | string | `china` (в Китай) / `on_road` (на път) / `bg` (в БГ) |
| `quality` | string | |
| `registered_bg`, `expected_import`, `vat_charging`, `reserved`, `featured` | bool | |
| `price` | float | цена (резервационна обява) |
| `reservation_fee`, `reservation_fee_percent` | float | таксата за резервация (10%) |
| `can_reserve`, `can_buy_now`, `can_lease` | bool | кои бутони да се покажат |
| `auto_renew` | bool | |
| `start_price`, `buy_now_price`, `bid_step` | float | аукцион |
| `buy_now_active`, `prebid_active` | bool | аукцион |
| `bids` | Bid[] | |
| `bids_count` | int | |
| `current_bid` | float | |
| `slug`, `url` | string | `url` — пълен адрес на обявата в сайта |
| `calls_count` | int | |
| `date_start`, `date_end` | string | `Y-m-d H:i:s` |
| `date_end_label` | string | текст за оставащото време |
| `service_history`, `known_defects`, `modifications`, `extras`, `equipment`, `additional_info` | string | |
| `admin_note` | string | публична бележка от админа |
| `vin_masked` | string | |
| `video_url` | string | |
| `status` | `{ id, title, color }` | |
| `car_info` | CarsInfo | виж долу |
| `seller` | CarsSeller | |
| `report`, `brochure` | File | |
| `images_exterior`, `images_interior`, `images_detail` | Image[] | (+ `type`) |
| `videos` | File[] | |
| `date_created` | string | |

**CarsAuction** — пълният изглед (собственик / участник: `my_cars_auctions`, `obj` в отговорите, `auction` в заявки/огледи/сделки).
Полетата на Frontend без изчислените (`reservation_fee*`, `can_*`, `date_end_label`, `vin_masked`, `admin_note`), плюс:
`parent_auction_id` int, `hidden` bool, `reserve_price` float, `auto_renew_count` int, `admin_notes` string,
`forced_winner_id` int, `vin` string, `ending_soon_notified` bool, `extensions_count` int, `prebids_count` int,
`date_updated` string, `seller_signature` Image (+ `user_id`),
`active_requests` int, `offline_request_id` int (попълнени само в `GET /my_cars_auctions` — виж т.7).

**CarsInfo** (`car_info`)

| Поле | Тип | |
|---|---|---|
| `id`, `auction_id` | int | |
| `manufacturer_id`, `model_id`, `variant_id` | int | |
| `year`, `mileage` | int | |
| `is_new` | bool | |
| `fuel_id`, `transmission_id`, `drivetrain_id`, `body_type_id` | int | |
| `engine` | string | |
| `power_hp`, `ev_range`, `seats`, `doors` | int | |
| `battery_kwh` | float | |
| `steering` | int | 0 ляв / 1 десен волан |
| `city` | string | |
| `country_id` | int | страна на произход |
| `exterior_color` | string | |
| `manufacturer` | CarsManufacturer | |
| `model` | CarsModel | |
| `fuel`, `transmission`, `drivetrain`, `body_type` | Nomenclature | |
| `country` | `{ id, region_id, code, title, vat, flag, iso3, phoneCode }` | |

### 15.5. Продавач и клиент

**CarsSeller**

| Поле | Тип | |
|---|---|---|
| `id`, `user_id` | int | `id` = `user_id` |
| `status_id` | int | 0 Нов, 1 Активен, 2 Неактивен |
| `payment_status_id` | int | |
| `show_bank_info` | bool | показва ли се банковата сметка в обявите |
| `email_notification` | bool | |
| `can_no_vat_charging` | bool | може да публикува без ДДС (задава админът) |
| `nolink`, `whatsapp`, `viber`, `telegram` | string | |
| `phone_code`, `phone`, `phone_code2`, `phone2` | string | от потребителя |
| `date_created` | string | |
| `auctions_count`, `auctions_active_count`, `auctions_draft_count` | int | |
| `bank_info` | `{ id, user_id, bank_name, iban, names }` | |
| `status` | `{ id, title, color }` | |

**CarsClient** — `{ id, user_id }`.

### 15.6. Заявка

**CarsRequest**

| Поле | Тип | Описание |
|---|---|---|
| `id` | int | |
| `type` | string | `reservation` / `purchase` / `leasing` / `offline` |
| `auction_id` | int | |
| `user_id` | int | клиентът (0 = гост при лизинг; при `offline` винаги 0) |
| `seller_id` | int | |
| `names`, `email`, `phone`, `city`, `note` | string | |
| `total_price` | float | цената към момента |
| `amount` | float | дължимо |
| `payment_method` | string | `""` / `bank` / `stripe` |
| `fee_intent_id` | string | |
| `down_payment_percent`, `residual_percent` | float | лизинг |
| `is_new` | bool | лизинг |
| `months` | int | лизинг |
| `monthly_installment` | float | лизинг, без ДДС |
| `status_id` | int | виж т.8 |
| `admin_notes` | string | винаги `""` към фронта |
| `archived` | bool | архивирана от продавача |
| `hid_auction` | bool | само `offline`: обявата е скрита от тази поръчка и ще се върне на сайта при отказ |
| `offline_buyer` | object / null | само `offline`: купувачът за договора — `{ names, phone, email, company_name, company_eik, company_address, company_rep, vin, mileage_note }`, всички string; `null`, докато няма записани данни, и при онлайн заявка |
| `date_created`, `date_paid` | string / null | |
| `status` | `{ id, title, color }` | |
| `auction` | CarsAuction | |
| `payments` | `[{ id, request_id, amount, payment_date, user_id, date_created }]` | |
| `paid_amount`, `due_amount` | float | платено / остатък (при `offline` — 0 / 0) |

### 15.7. Оглед

**CarsInspection**

| Поле | Тип | |
|---|---|---|
| `id`, `auction_id`, `buyer_id`, `seller_id` | int | |
| `names`, `phone_code`, `phone` | string | |
| `inspection_date` | string | `Y-m-d` |
| `inspection_time` | string | `H:i` или `""` |
| `status_id` | int | виж т.9 |
| `archived` | bool | архивиран от продавача |
| `date_created`, `date_updated` | string | |
| `status` | `{ id, title, color }` | |
| `auction` | CarsAuction | |

### 15.8. Сделка

**CarsAuctionDeal**

| Поле | Тип | |
|---|---|---|
| `id`, `auction_id`, `buyer_id`, `seller_id` | int | |
| `status_id` | int | виж т.11 |
| `final_amount` | float | |
| `deposit_id` | int | |
| `buyer_confirmed`, `seller_confirmed` | bool | |
| `confirmation_deadline` | string | |
| `seller_handover`, `buyer_handover` | bool | |
| `seller_direct_payment`, `seller_received_payment` | bool | |
| `archived` | bool | архивирана от продавача |
| `vin` | string | |
| `date_created`, `date_updated` | string | |
| `phone_seller`, `phone_client` | string | |
| `seller_names` | string | |
| `auction` | CarsAuction | |
| `status` | `{ id, title, color }` | |
| `commission` | `{ id, deal_id, buyer_id, amount, stripe_intent_id, date_created, date_updated }` | |
| `counter_offers` | CounterOffer[] | |
| `client_info` | `{ id, email, first_name, middle_name, last_name, names, date_created }` | |

### 15.9. Известие

**CarsWebNotification** — `id` int, `user_id` int, `type` string (напр. `seller_auction_approved`), `message` string,
`url` string (относителен път във фронта), `auction_id` int, `deal_id` int, `is_read` bool, `time_left` string, `date_created` string.

---

## 16. Известни проблеми

| Endpoint | Проблем |
|---|---|
| `GET /cars_model_specifications` без филтър | връща всички спецификации без пагинация (~90 MB). Винаги подавай `variant_id`, `model_id` или `id`. |
| `GET /cars_model_variants`, `/moto_model_variants` без филтър | връщат всички вариации (хиляди). Подавай `model_id`. |
