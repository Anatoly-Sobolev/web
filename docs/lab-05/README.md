# Лабораторная работа № 5. Вывод данных из базы данных на веб-странице

[← ЛР № 4](../lab-04/) · [Все работы](../README.md) · [Запуск](../Запуск.md)

[**Читать отчёт в PDF**](../../Отчёты/ЛР5_Соболев_Вывод%20данных%20из%20базы%20данных%20на%20веб-странице.pdf) · [Открыть Word](Отчёт_ЛР5_Соболев.docx) · [Все иллюстрации](screenshots/)

## Где проверить результат

| Страницы | Что проверить | Материалы |
|---|---|---|
| 7–8 | Связь таблиц и начальные данные | [Диаграмма](screenshots/schema.png) · [draw.io](../../design/schema.drawio) · [Структура БД](../../database/schema.sql) · [Таблицы](screenshots/tables.png) · [Данные](screenshots/seed.png) |
| 9–11 | Как данные попадают на страницу | [PDO](screenshots/pdo.png) → [Параметры запроса](screenshots/prepare.png) → [Фильтры SQL](screenshots/params.png) → [SQL в pgAdmin](screenshots/sample.png) → [Цикл вывода](screenshots/foreach.png) → [Каталог](screenshots/catalog.png) |
| 12–15 | Изменение данных без правок сайта | [20 единиц](screenshots/before.png) → [Вставка](screenshots/insert.png) → [21 единица](screenshots/after.png) → [Поиск](screenshots/found.png) → [Карточка](screenshots/furlong.png) → [Удаление](screenshots/restore.png) → [Повторный поиск](screenshots/deleted.png) |
| 16–17 | Пустая выборка и ошибки | [HTTP 200](screenshots/none.png) · [HTTP 404](screenshots/missing.png) · [HTTP 503](screenshots/unavailable.png) · [Восстановление](screenshots/again.png) |

После удаления фурлонга [в базе снова 140 единиц](screenshots/stats-restored.png), из них 20 в категории «Длина». Для повторения проверки на учебной базе запустите службы по [инструкции](../Запуск.md) и выполните

```sh
docker compose exec -T php php /var/www/scripts/check_database.php
```

[Сценарий](../../scripts/check_database.php) использует отдельную временную запись и удаляет её после проверки. Пройдены все 14 проверок.

[Подключение](../../app/src/Database.php) · [Запросы к БД](../../app/src/UnitRepository.php) · [Вывод строк](../../app/public/catalog.php) · [Карточка единицы](../../app/public/unit.php)
