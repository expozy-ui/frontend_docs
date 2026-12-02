# kokoauto — плащане с карта през БОРИКА (задача за фронт агента)

> Общото описание на потока, endpoint-ите, отговорите и тестовите карти е в
> [`../payments-borica.md`](../payments-borica.md) — **прочети го първо**.
> Тук са само конкретните стъпки за kokoauto.
>
> **Статус (2026-12-02):** бекендът е в дев ядрото и endpoint-ите отговарят
> (`borica` и `borica_callback` връщат описаните грешки). Още не е тестван с
> тестов терминал на БОРИКА — чакаме данните от банката. Дотогава `borica?link=`
> за реална поръчка връща `BORICA ... not configured`/`terminal ID` грешка —
> това е очаквано. Фронтът може да се подготви сега.

Repo: `NetBeansProjects/kokoauto` → качва се в `public_html` на фронта.
SPA: Alpine.js, страниците са в `static/pages/bg/*.html`.

---

## Задачи

### 1. Checkout — иконка за метода

`static/pages/bg/checkout.html`, функцията `paymentIcon(code)` (около ред 217):
добави `borica: 'fa-credit-card'` в картата с иконки.

Методът `borica` идва от `Payments.get_payment_methods` — **не го хардкодвай**.
Появява се, когато е включен в админа.

### 2. След създаване на поръчката — отиди на `redirect`

Поръчката се праща с `Shop.post_orders` (`submitMethod()`). При `borica`
отговорът съдържа:

```json
{ "status": 1, "order_id": 1234, "redirect": "/gateway/payment/<hash>", "url": "/gateway/payment/<hash>" }
```

Провери какво прави checkout-ът сега след успешен `post_orders`:

- ако вече следва `redirect` от отговора (както за други онлайн плащания) — нищо не правиш;
- ако не — при `status: 1` и непразен `redirect`, който започва с `/gateway/` →
  **пълно зареждане** на страницата (`window.location.href = res.redirect`),
  не `href()` на SPA router-а. Gateway страницата е PHP (т.3), не SPA страница.

### 3. Gateway страница — `payments/gateway.php` + rewrite

`/gateway/payment/<hash>` е фиксиран път от ядрото. В kokoauto го обслужваме
с PHP файл, защото формата трябва да тръгне веднага с POST към БОРИКА.

**`.htaccess`** (в секцията с `RewriteRule`-ите, ПРЕДИ общото правило на SPA-то):

```apache
RewriteRule ^gateway/payment/([A-Za-z0-9]+)/?$ payments/gateway.php?link=$1 [L,QSA]
```

**`payments/gateway.php`** (нов файл, до `callback.php`):

```php
<?php
define("_VALID_PHP", true);
require_once("../core/autoload.php");

$link = preg_replace('/[^A-Za-z0-9]/', '', $_GET['link'] ?? '');

// БЕЗ кеш — всеки отговор е еднократен (нов NONCE/TIMESTAMP)
$res = Api::cache(false)->data(['link' => $link, 'lang' => 'bg'])->get()->borica();

if (($res['status'] ?? 0) == 1) {
    echo $res['html'];   // скрита форма + auto-submit към БОРИКА
    exit;
}

$error = $res['error'] ?? '';
```

След `$error` — проста страница в стила на сайта (заглавие, текст, бутон),
без SPA:

| `error` | Текст към клиента | Бутон |
|---|---|---|
| `Order is already paid` | „Тази поръчка вече е платена." | „Към поръчката" → `/bg/ordersummary?order_id=<$res["order_id"]>` |
| всичко друго | „Плащането не може да започне. Опитайте отново или изберете друг начин на плащане." | „Обратно" → `/bg/checkout` |

Докато формата тръгне, страницата е празна за миг. Може да добавиш
„Пренасочване към БОРИКА…" преди `echo $res['html']`.

### 4. BACKREF — `payments/borica.php`

Нов файл до `callback.php`. Кодът е в общия документ, т.5, без промени.
Използвай `Api::cache(false)`.

Адресите, които се дават на банката като BACKREF:

| Среда | BACKREF |
|---|---|
| тест | `https://kokoauto.studiowebdemo.com/payments/borica.php` |
| прод | `https://<прод домейн на kokoauto>/payments/borica.php` ← да се потвърди |

### 5. Страница за успех — `ordersummary`

`static/pages/bg/ordersummary.html` вече чете `data.pageUrl.order_id` и зарежда
поръчката (`get.orders`). Ядрото пренасочва към
`/bg/ordersummary?order_id=<id>`, така че работи без промяна.

Добави: ако има `data.pageUrl.cardholder_info` — покажи го в информационна
кутия над поръчката. **Задължително по изискване на БОРИКА.**

### 6. Страница за неуспех — `ordererror`

Ядрото пренасочва към `/bg/ordererror`. Ако страницата я няма в
`static/pages/bg/` — създай я.

Съдържание:

- заглавие „Плащането не беше потвърдено";
- текст: „Ако сумата е удържана от картата ви, поръчката ще бъде потвърдена
  автоматично до 20 минути и ще получите имейл.";
- ако има `data.pageUrl.cardholder_info` — покажи го;
- бутони „Опитай отново" → `/bg/checkout` и „Контакти" → `/bg/contacts`.

---

## Тест (когато бекендът е готов с тестов терминал)

Сценариите и тестовите карти са в общия документ, т.7. За kokoauto допълнително:

1. Checkout с `borica` → отива на `/gateway/payment/<hash>` → страницата на БОРИКА.
2. Успешна VISA `4341792000000044` → `/bg/ordersummary?order_id=…`, поръчката е платена.
3. Сума `…,65` → `/bg/ordererror`.
4. Сума `1234,56` с VISA → `cardholder_info` се вижда на страницата за резултат.
5. Отвори пак `/gateway/payment/<hash>` на платената поръчка → „Тази поръчка вече е платена".
