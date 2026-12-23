# Лабораторная работа № 5. Вывод данных из базы данных на веб-странице

[← ЛР № 4](../lab-04/) · [Все работы](../README.md) · [Запуск](../Запуск.md)

[**Читать отчёт в PDF**](../../Отчёты/ЛР5_Соболев_Вывод%20данных%20из%20базы%20данных%20на%20веб-странице.pdf) · [Открыть Word](Отчёт_ЛР5_Соболев.docx) · [Все иллюстрации](screenshots/)

Таблицы categories и units связаны внешним ключом category_id. Приложение получает данные через подготовленные запросы PDO. При добавлении фурлонга число единиц длины выросло с 20 до 21. Неизвестный идентификатор возвращает HTTP 404, ошибка соединения с базой даёт HTTP 503. В Docker прошли все 14 проверок [сценария](../../scripts/check_database.php). После тестов в справочнике 12 категорий и 140 единиц.

## Проверка изменения данных

[Связь таблиц](screenshots/schema.png) · [Создание БД](../../database/schema.sql) · [Запросы PHP](../../app/src/UnitRepository.php)

[20 единиц](screenshots/before.png) → [Добавление фурлонга](screenshots/insert.png) → [21 единица](screenshots/after.png) → [Карточка](screenshots/furlong.png) → [Удаление](screenshots/restore.png) → [Проверка исходных данных](screenshots/stats-restored.png)

[Пустой поиск](screenshots/none.png) · [Нет карточки](screenshots/missing.png) · [БД недоступна](screenshots/unavailable.png)
