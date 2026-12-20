# Мера · справочник единиц измерения

Проект по дисциплине «Основы web-технологий», тема 12. А. С. Соболев, ПИН-252т.

[Открыть статическую версию](https://anatoly-sobolev.github.io/web/) · [Перейти к макетам Figma](https://www.figma.com/design/sCt5ju49i6680hCjosaYHh/) · [Проверка и демонстрация](docs/Проверка_готовности.txt)

Справочник переводит величины между единицами одной категории. В каталоге можно найти единицу по русскому или английскому названию и обозначению. В карточке показаны размерность, коэффициенты и формулы пересчёта. В базе 140 единиц из 12 категорий.

## Как устроен проект

[**Пособие по архитектуре, PDF**](docs/architecture.pdf) · [Материалы для сдачи на GitHub](https://github.com/Anatoly-Sobolev/web/tree/main/Сдача)

На страницах 3–9 разобраны экраны, модули и формулы. На страницах 10–14 можно проследить пересчёт, поиск и открытие карточки. На страницах 15–18 описаны подготовка данных, запуск и демонстрация. Указатель на странице 17 ведёт к конкретным строкам кода.

Для первого знакомства с кодом проследите один поиск по слову «метр».

1. [catalog.php](app/public/catalog.php) получает текст и категорию из адреса страницы.
2. [UnitRepository.php](app/src/UnitRepository.php) передаёт эти условия в запрос к базе. В `catalog.php` результат превращается в таблицу.
3. [unit.php](app/public/unit.php) открывает карточку по ссылке из строки таблицы и формирует переход в конвертер.
4. На главной странице [index.php](app/public/index.php) подставляет коэффициенты в форму. В [app.js](site/js/app.js) функция `initConverter()` подключает мгновенный пересчёт.

В статической версии поиск выполняет `initCatalog()` в том же файле JavaScript. Комментарии перед блоками кода объясняют различия между версиями.

## Лабораторные работы

| № | Работа | Материалы | Отчёт |
|---|---|---|---|
| 1 | Прототипирование | [Карта и прототипы draw.io](design/prototypes.drawio) | [PDF](docs/lab-01/Отчёт_ЛР1_Соболев.pdf) · [Word](docs/lab-01/Отчёт_ЛР1_Соболев.docx) |
| 2 | Визуальный дизайн | [Проект Figma](https://www.figma.com/design/sCt5ju49i6680hCjosaYHh/) | [PDF](docs/lab-02/Отчёт_ЛР2_Соболев.pdf) · [Word](docs/lab-02/Отчёт_ЛР2_Соболев.docx) |
| 3 | Адаптивная вёрстка | [HTML, CSS и JavaScript](site/) | [PDF](docs/lab-03/Отчёт_ЛР3_Соболев.pdf) · [Word](docs/lab-03/Отчёт_ЛР3_Соболев.docx) |
| 4 | Настройка сервера | [Docker Compose](compose.yaml) и [настройки](docker/) | [PDF](docs/lab-04/Отчёт_ЛР4_Соболев.pdf) · [Word](docs/lab-04/Отчёт_ЛР4_Соболев.docx) |
| 5 | Данные на веб-страницах | [PHP](app/) и [PostgreSQL](database/) | [PDF](docs/lab-05/Отчёт_ЛР5_Соболев.pdf) · [Word](docs/lab-05/Отчёт_ЛР5_Соболев.docx) |

## Запуск с Docker Compose

Команды выполняются в каталоге с `compose.yaml`. Для первого запуска нужны Docker с поддержкой Linux-контейнеров, доступ к сети и свободный локальный порт 8080.

```sh
docker compose up -d --build --wait
docker compose ps
```

- [Серверная версия](http://mera.localhost:8080/) работает через NGINX, PHP-FPM и PostgreSQL. Также можно открыть [127.0.0.1](http://127.0.0.1:8080/).
- [Состояние сервера](http://mera.localhost:8080/status.php) показывает версии служб, интерфейс `fpm-fcgi`, подключение к базе и запрос по категориям.
- [Статическая версия](http://static.mera.localhost:8080/) использует те же стили и JavaScript. На GitHub Pages опубликована только эта версия.

NGINX принимает соединения только с локального компьютера. Порты PHP и PostgreSQL доступны внутри сети Compose. При первом запуске база `mera` создаётся из `database/schema.sql` и `database/seed.sql` в отдельном томе. Учебный пароль по умолчанию можно заменить через `DB_PASSWORD` до создания тома.

Для остановки с сохранением данных выполните `docker compose stop`. Для повторного запуска используйте `docker compose up -d --wait`.

На новом компьютере схема базы уже учитывает точность малых коэффициентов. Если том был создан до 21.12.2026, после запуска служб однократно выполните следующую команду в PowerShell. Команда расширяет поле `factor` и восстанавливает коэффициент атомной единицы массы без перезаполнения таблиц.

```powershell
Get-Content -Raw database/upgrade_factor.sql | docker compose exec -T db psql -v ON_ERROR_STOP=1 -U mera_app -d mera
```

## Проверка

```sh
docker compose exec -T nginx nginx -t
docker compose exec -T php php-fpm -t
docker compose exec -T php php /var/www/scripts/check_database.php
```

Сценарий выполняет 14 проверок на учебной базе с 140 единицами. Он проверяет поиск и точность коэффициентов, добавляет контрольную запись, находит её на странице сайта и удаляет. Проверка пустых таблиц выполняется в транзакции с откатом.

Для автоматической проверки интерфейса нужны Node.js и Playwright. Выполните эти команды в PowerShell из корня проекта при запущенных службах Docker Compose.

```powershell
npm install --no-save --package-lock=false playwright
npx playwright install firefox chromium
$env:MERA_CHROMIUM = node -p "require('playwright').chromium.executablePath()"
node scripts/check_site.cjs
```

В каждом браузере проходит 101 проверка статической и серверной версий, включая PHP без JavaScript. Если переменная `MERA_CHROMIUM` не задана, используется только Firefox. Результаты сохраняются в `.local/review/checks.json`.

## Структура и повторная сборка

- `data/units.json` содержит данные справочника. Команда `node scripts/build_data.js` обновляет SQL и файл для статической версии.
- `node scripts/build_prototypes.js` создаёт редактируемый файл `design/prototypes.drawio`.
- `python scripts/build_architecture.py` создаёт `docs/architecture.pdf` и обновляет ссылки на строки исходников. Нужны Python, ReportLab и шрифты Segoe UI, Segoe UI Bold, Consolas. По умолчанию используется `C:/Windows/Fonts`. Другую папку можно указать в `MERA_FONT_DIR`.
- `python scripts/build_reports.py` формирует все пять отчётов в Word и PDF. Для одного отчёта укажите номер, например `python scripts/build_reports.py 4`. Нужны Python, python-docx, Pillow, pypdf, шрифт Times New Roman или Liberation Serif и LibreOffice. Путь к исполняемому файлу LibreOffice можно задать в `REPORT_SOFFICE`.
- `server/` содержит сценарии для отдельной установки NGINX, PHP-CGI и PostgreSQL в Windows. Для демонстрации PHP-FPM используется Docker Compose.
