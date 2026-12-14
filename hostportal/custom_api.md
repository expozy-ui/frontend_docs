# hostportal — къстъм API (front)

Къстъм front endpoint-ите на hostportal (`devcore/projects/hostportal/api/front/`).
Ядрените endpoint-и са в `core-v4-front.md`. Admin endpoint-ите не се описват тук.

Базов адрес (дев ядро): `https://devcore.myexpozy.com/api/`

---

## POST /hostportal_channex_webhook

Известието (webhook) от Channex за резервациите от каналите (Booking.com, Airbnb…).
**Вика го само Channex** — фронтът не го ползва. Настройва се от админа на сайта на
Админа: „Изпратено към Channex“ → „Настрой известието“.

При известие ядрото чете промяната от Channex (`GET /booking_revisions/:id`), записва
резервацията в базата на Фирмата, на която е имотът, и я потвърждава в Channex (ack).

### Автентикация

| Заглавка | Стойност |
|---|---|
| `Authentication` | `Basic <saas_key на сайта на Админа>` — задава се в известието при настройката |
| `x-hmac-timestamp` | Unix време на подписа (от Channex) |
| `x-hmac-signature-256` | HMAC-SHA256 с тайната върху `<x-hmac-timestamp>.<тялото>`, hex; може няколко, разделени със запетая |
| `X-Hostportal-Secret` | Тайната — само ако известието е без подпис (резервен вариант, когато Channex не даде ключ за подпис) |

Подпис, по-стар или по-нов от 300 секунди, се отказва. Токен (`Authorization`) не се иска.

### Тяло (JSON, изпраща го Channex)

| Поле | Тип | Описание |
|---|---|---|
| `event` | string | `booking` (или `test` при тестово известие) |
| `payload.booking_id` | string | id на резервацията в Channex |
| `payload.property_id` | string | id на имота в Channex |
| `payload.revision_id` | string | id на промяната (booking revision) — по него се чете резервацията |
| `property_id` | string | id на имота |
| `user_id` | string | id на потребителя в Channex |
| `timestamp` | string | време на събитието (ISO 8601) |

```json
{
  "event": "booking",
  "payload": {
    "booking_id": "8bd3a5ab-0b4f-4a1c-a2e9-6a3a5a2f6a11",
    "property_id": "52397a6e-c330-44f4-a293-47042d3a3607",
    "revision_id": "c3bb6b1f-2a5c-4f0a-9f4e-1c7d2b0e9a55"
  },
  "property_id": "52397a6e-c330-44f4-a293-47042d3a3607",
  "user_id": "0a8f2b8e-1b5d-4b8a-9b1e-2d9f0c3e4a77",
  "timestamp": "2026-12-14T12:00:00.000000Z"
}
```

### Отговор

**200** — известието е прието.

| Поле | Тип | Описание |
|---|---|---|
| `status` | int | `1` |
| `acked` | bool | промяната е записана и потвърдена в Channex |
| `reservations` | int[] | id-тата на резервациите при Фирмата (по една на стая) |
| `warning` | string | защо промяната не е потвърдена (напр. невързан тип стая); празно, ако е потвърдена. Такава промяна остава в Channex и кронът на 5 минути я опитва пак |
| `event` | string | само при известие без промяна (напр. `test`) |

```json
{ "status": 1, "acked": true, "reservations": [125], "warning": "" }
```

**401** — грешен или липсващ подпис / тайна.

```json
{ "status": 0, "error": "Invalid signature", "errors": ["Invalid signature"] }
```

**500** — временна грешка (Channex или базата не отговаря). Channex праща известието пак
(до 11 пъти за около 24 часа); кронът също чете непотвърдените промени на 5 минути.
