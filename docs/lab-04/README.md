# Лабораторная работа № 4. Настройка серверного окружения разработчика

[← ЛР № 3](../lab-03/) · [Все работы](../README.md) · [Запуск](../Запуск.md) · [ЛР № 5 →](../lab-05/)

[**Читать отчёт в PDF**](../../Отчёты/ЛР4_Соболев_Настройка%20серверного%20окружения%20разработчика.pdf) · [Открыть Word](Отчёт_ЛР4_Соболев.docx) · [Все иллюстрации](screenshots/)

Команда `docker compose up -d --build --wait` поднимает NGINX 1.30.9, PHP-FPM 8.4.29 и PostgreSQL 18.7. На [странице состояния](http://mera.localhost:8080/status.php) видны интерфейс `fpm-fcgi`, соединение с базой и результаты SQL-запроса. Проверки `nginx -t` и `php-fpm -t` прошли успешно. В [конфигурации NGINX](../../docker/nginx/default.conf) настроены два виртуальных хоста.

## Последовательность проверки

[Настройки служб](../../compose.yaml) → [Состояние контейнеров](screenshots/services.png) → [Проверка NGINX](screenshots/nginx.png) → [Проверка PHP-FPM](screenshots/php.png) → [Подключение PostgreSQL](screenshots/db.png)

Сравните [результат psql](screenshots/counts.png) и [таблицу на странице состояния](screenshots/status.png).
