# Плащане с карта през БОРИКА — фронтенд (дефолтен темплейт)

> **Статус:** бекендът е в дев ядрото (`devcore.myexpozy.com`), още не е тестван
> с тестов терминал на БОРИКА. Endpoint-ите по-долу са финалният договор, но при
> първите тестове може да има корекции — следи този файл.
>
> Спецификация на БОРИКА: P-OM-41 v7.0 (CGI/WWW Forms, EMV 3DS, MAC_GENERAL).
> Всичко криптографско (подпис, проверка на подписа) е в ядрото. **Фронтът не
> подписва нищо, не пипа ключове и не решава дали плащането е успешно.**

---

## 1. Как работи — поток

```
Checkout ──POST /?route=orders (payment_code=borica)──▶ ядро
   ◀── { redirect: "/gateway/payment/<hash>" }

/gateway/payment/<hash> ──GET /?route=borica&link=<hash>──▶ ядро
   ◀── { status:1, url, fields:{...}, html }
   └─ браузърът POST-ва fields към url (сайтът на БОРИКА)

Клиентът въвежда картата и минава 3DS на сайта на БОРИКА

БОРИКА ──POST (браузърът)──▶ https://<домейн>/payments/borica.php   ← BACKREF
   └─ borica.php препраща ВСИЧКИ POST полета ──POST /?route=borica_callback──▶ ядро
         ◀── { status, order_id, redirect, cardholder_info }
   └─ пренасочва към redirect
        успех:   /<lang>/ordersummary?order_id=<id>
        неуспех: /<lang>/ordererror
```

Ако клиентът затвори браузъра след плащането, отговор към BACKREF няма.
Тогава ядрото само проверява статуса в БОРИКА (крон, до ~16 мин) и маркира
поръчката. Фронтът не прави нищо за това.

---

## 2. Какво трябва да има фронтът

| # | Какво | Къде |
|---|---|---|
| 1 | Метод на плащане `borica` в checkout-а | идва от `payment_methods` — не се хардкодва |
| 2 | Страница `/gateway/payment/<hash>` | SPA страница или PHP — изпраща формата към БОРИКА |
| 3 | BACKREF файл `payments/borica.php` | PHP в `public_html/payments/`, до `callback.php` |
| 4 | Страници за резултат | `ordersummary` (с `order_id`) и `ordererror` — обикновено ги има |

---

## 3. Checkout

Нищо специално. Методът идва от `GET /?route=payment_methods` с `code: "borica"`.
Поръчката се създава както винаги (`POST /?route=orders`, `payment_code=borica`).

Отговорът при `borica`:

```json
{
  "status": 1,
  "order_id": 1234,
  "url": "/gateway/payment/Xk3...50 символа",
  "redirect": "/gateway/payment/Xk3...50 символа",
  "obj": { "...": "Order" }
}
```

Фронтът отива на `redirect` (както при ePay/myPOS).

---

## 4. Страницата `/gateway/payment/<hash>`

`<hash>` е последният сегмент от пътя.

### GET /?route=borica

- Auth: само `saas_key` (без потребителски токен)
- Params: `link` (string, задължителен) — `<hash>` от URL-а

Успех:

```json
{
  "status": 1,
  "url": "https://3dsgate-dev.borica.bg/cgi-bin/cgi_link",
  "fields": {
    "TERMINAL": "V1800001",
    "TRTYPE": "1",
    "AMOUNT": "80.05",
    "CURRENCY": "EUR",
    "ORDER": "000042",
    "DESC": "Order 1234",
    "MERCHANT": "1600000001",
    "MERCH_NAME": "Име на магазина",
    "MERCH_URL": "https://example.com",
    "COUNTRY": "BG",
    "MERCH_GMT": "+02",
    "LANG": "BG",
    "ADDENDUM": "AD,TD",
    "AD.CUST_BOR_ORDER_ID": "0000421234",
    "TIMESTAMP": "20261202103011",
    "M_INFO": "eyJjYXJkaG9sZGVyTmFtZSI6...",
    "NONCE": "DC221A460F21374894BD289AE3B34AB4",
    "P_SIGN": "61F1EDF1...512 HEX символа"
  },
  "html": "<form id=\"boricaRedirectForm\" ...>...</form><script>...submit()</script>"
}
```

Грешка (`status: 0`) — показва се съобщение и бутон „Обратно към поръчката":

| `error` | Кога |
|---|---|
| `Missing payment` | няма такъв `link` |
| `Missing order` | поръчката е изтрита |
| `Order is already paid` | поръчката вече е платена; отговорът съдържа и `order_id` → прати към `ordersummary?order_id=<order_id>` |
| `Order price is 0` | сума 0 |
| `BORICA ... not configured` / `Signature error` | грешна настройка в админа — не е проблем на фронта |

### Как се изпраща формата

**Сглоби формата от `fields`, не вмъквай `html` с `innerHTML`** — `<script>` в
`innerHTML` не се изпълнява и формата няма да тръгне.

```js
function submitBorica(res) {
  const form = document.createElement('form');
  form.method = 'POST';
  form.action = res.url;
  for (const [name, value] of Object.entries(res.fields)) {
    const input = document.createElement('input');
    input.type = 'hidden';
    input.name = name;          // имената 1:1, вкл. "AD.CUST_BOR_ORDER_ID" с точката
    input.value = value;        // стойностите 1:1 — промяна = невалиден подпис
    form.appendChild(input);
  }
  document.body.appendChild(form);
  form.submit();
}
```

Правила:

- **Не променяй, не добавяй и не махай полета.** Подписът (`P_SIGN`) е върху тях.
- **Не трябва `BACKREF` поле** — адресът е зададен в БОРИКА за терминала.
- Показвай „Пренасочване към БОРИКА…" докато формата тръгне.
- Всяко зареждане на страницата прави **нов опит** (нов `ORDER`/`NONCE`) в ядрото.
  Не викай `borica` повече от веднъж на зареждане и не прави авто-retry в цикъл.
- **Без кеш.** Всеки отговор на `borica` е еднократен (нов `NONCE`, нов `TIMESTAMP`,
  валиден 15 мин). Кеширан отговор = отказ от БОРИКА (дублиран `ORDER`/`NONCE`
  или изтекъл `TIMESTAMP`). В PHP — `Api::cache(false)`; в JS — не през кеширащ слой.
- Ако страницата е PHP (не SPA) — може и `echo $res['html'];`, там скриптът се изпълнява:

```php
<?php
define("_VALID_PHP", true);
require_once("../core/autoload.php");

$link = preg_replace('/[^A-Za-z0-9]/', '', $_GET['link'] ?? '');
$res  = Api::cache(false)->data(['link' => $link])->get()->borica();

if (($res['status'] ?? 0) == 1) {
    echo $res['html'];     // формата + auto-submit
    exit;
}
// иначе — страница с грешка според $res['error'] (вж. таблицата горе)
```

---

## 5. BACKREF — `payments/borica.php`

БОРИКА връща резултата с **POST от браузъра** на клиента към адрес, който е
зададен в БОРИКА за терминала (не идва от нас в заявката). Затова файлът е PHP
на фиксиран път: `https://<домейн>/payments/borica.php`.

Задачата му е само да **препрати всички POST полета без промяна** към ядрото и
да пренасочи клиента.

```php
<?php
define("_VALID_PHP", true);

require_once("../core/autoload.php");

// Всички полета на БОРИКА 1:1 (ACTION, RC, ORDER, NONCE, P_SIGN, ...).
// Не филтрирай и не преименувай — ядрото проверява подписа върху тях.
$row = $_POST;

// Езикът за адреса на пренасочване — БОРИКА връща LANG (BG/EN)
$row['lang'] = strtolower($_POST['LANG'] ?? 'bg') === 'en' ? 'en' : 'bg';

$result = Api::cache(false)->data($row)->post()->borica_callback();

$redirect = $result['redirect'] ?? '/' . $row['lang'] . '/ordererror';

// CARDHOLDERINFO: по изискване на БОРИКА търговецът е ДЛЪЖЕН да го покаже на
// картодържателя, ако го има. Подава се към страницата за резултат.
if (!empty($result['cardholder_info'])) {
    $redirect .= (str_contains($redirect, '?') ? '&' : '?')
               . 'cardholder_info=' . urlencode($result['cardholder_info']);
}

header('Location: ' . $redirect);
exit;
```

Бележки:

- Ако някой отвори файла с GET (без полета) — ядрото връща грешка и
  пренасочването е към `ordererror`. Това е нормално.
- Не логвай `$_POST` във файлове — съдържа маскиран номер на карта.
- PHP сменя точка в имената на POST полетата с `_`. За подписа това няма
  значение — `AD.CUST_BOR_ORDER_ID` не участва в него.

### POST /?route=borica_callback

- Auth: само `saas_key` (автентичността се проверява по подписа на БОРИКА)
- Body: всички POST полета от БОРИКА 1:1 + `lang`
- Задължителни: `TERMINAL`, `ORDER`, `NONCE`, `P_SIGN` (иначе `status: 0` с грешка по поле)

Отговор:

```json
{
  "status": 1,
  "order_id": 1234,
  "rc": "00",
  "cardholder_info": "",
  "redirect": "https://example.com/bg/ordersummary?order_id=1234"
}
```

| Поле | Тип | Значение |
|---|---|---|
| `status` | int | `1` — платено; `0` — не е платено (отказ, грешка, невалиден подпис) |
| `order_id` | int | поръчката (липсва при невалиден подпис / непозната транзакция) |
| `rc` | string | код на БОРИКА: `00` успех; положителен — отказ от банката; отрицателен — грешка/незавършено |
| `cardholder_info` | string | текст от банката към картодържателя — **трябва да се покаже**, ако не е празен |
| `redirect` | string | къде да отиде клиентът |
| `error` | string | само при `status: 0` от проверките: `Missing TERMINAL`, `Invalid signature`, `Transaction not found` |

---

## 6. Страници за резултат

**`/<lang>/ordersummary?order_id=<id>`** — плащането е минало. Поръчката вече е
с `payment_status_id = 1`. Ако има `cardholder_info` в URL-а — покажи го.

**`/<lang>/ordererror`** — плащането не е минало. Текстът трябва да допуска, че
плащането може да е в процес:

> „Плащането не беше потвърдено. Ако сумата е удържана от картата ви, поръчката
> ще бъде потвърдена автоматично до 20 минути и ще получите имейл."

Причината: при отрицателен код (напр. клиентът е натиснал „Назад" в браузъра)
резултатът не е окончателен — ядрото го проверява пак след 16 минути.

Ако има `cardholder_info` в URL-а — покажи го и тук.

---

## 7. Тест (среда на БОРИКА за тестове)

| Карта | Номер |
|---|---|
| VISA | `4341792000000044` |
| Mastercard | `5100789999999895` |

- Валидност: произволна бъдеща дата (MMYY), CVV: произволен
- 3DS парола, ако бъде поискана: `111111`
- Сума завършваща на `.65` → отказ с код 65/1A (Soft Decline)
- Сума `1234.56` с VISA → връща `CARDHOLDERINFO` (тествай показването му)

Какво да се провери:

1. Успешно плащане → `ordersummary?order_id=…`, поръчката е платена.
2. Отказ (`.65`) → `ordererror`.
3. „Назад" от страницата на БОРИКА → `ordererror` без грешка в конзолата.
4. Повторно отваряне на `/gateway/payment/<hash>` за платена поръчка → съобщение, не нова форма.
5. `1234.56` с VISA → текстът на `cardholder_info` се вижда.

---

## 8. Дефолтният фронтенд (`ecommerce`) — какво вече е направено

Официалният Alpine фронтенд (repo `ecommerce`) носи всичко от т.2 в кода си.
Нов проект от него има нужда само от страниците в редактора и BACKREF адреса.

| Какво | Къде | Бележка |
|---|---|---|
| Rewrite `^gateway/payment/([A-Za-z0-9]+)/?$ → payments/gateway.php?link=$1` | `.htaccess` | до другите PHP маршрути, преди езиковото правило |
| `payments/gateway.php` | git | `Api::cache(false)`, `echo $res['html']`; при грешка самостоятелна страница на bg/en; „already paid" → `ordersummary?order_id=` |
| `payments/borica.php` (BACKREF) | git | кодът от т.5, без промени |
| Пренасочване след поръчка | `components/core/api/api.js` | `ApiClass.request()` прави `location.href = json.redirect` за всеки отговор с `redirect` — **нищо не се пише в checkout-а**. `Shop.post_orders` връща веднага при `redirect`, за да не навигира SPA-то към `ordersummary` паралелно. |
| DDoS проверката | `core/autoload.php` | `payments/*.php` дефинират `SKIP_DDOS_CHECK` преди autoload — POST-ът от банката не може да мине JS challenge |
| `ordersummary` / `ordererror` | редактора (`static/pages/{lang}/`) | кутия с `data.pageUrl.cardholder_info` през `x-text`; `ordererror` трябва да съществува като **страница в админа** (slug), иначе 404 |
| AI версия | `ai_version/config.php` | `ordererror` в `noindex` |

Език в `gateway.php`: `?lang=` от `redirect`-а на ядрото, ако го има, иначе езикът
по подразбиране на сайта. Препоръка към ядрото: `redirect` да носи `?lang=<език на
поръчката>`.

BACKREF за ecommerce (тест): `https://ecommerce.myexpozy.com/payments/borica.php`
