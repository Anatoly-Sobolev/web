# Лабораторная работа № 3. Вёрстка веб-сайта по готовому дизайну

[← ЛР № 2](../lab-02/) · [Все работы](../README.md) · [Запуск](../Запуск.md) · [ЛР № 4 →](../lab-04/)

[**Читать отчёт в PDF**](../../Отчёты/ЛР3_Соболев_Вёрстка%20веб-сайта%20по%20готовому%20дизайну.pdf) · [Открыть Word](Отчёт_ЛР3_Соболев.docx) · [Все иллюстрации](screenshots/)

В каталоге [site](../../site/) находятся три страницы, общие стили, JavaScript и данные справочника. По сравнению с исходным макетом число категорий выросло с 6 до 12. На телефоне добавлен выбор единицы с поиском. В Firefox 153 и Chromium 145 пройдены все 82 проверки статической версии. В том числе проверены перевод 100 °C в 212 °F, граница абсолютного нуля, смена единиц, неверные ссылки и поиск по названию.

## От кода к результату

[Открыть сайт](https://anatoly-sobolev.github.io/web/) · [Главная](../../site/index.html) · [Каталог](../../site/catalog.html) · [Карточка](../../site/unit.html) · [Стили](../../site/css/style.css) · [Сценарии](../../site/js/app.js)

На снимках редактора сохранена нумерация строк проекта. На с. 5 можно сравнить [макет Figma](../lab-02/screenshots/figma-home.png) с [результатом в браузере](screenshots/desktop.png).

| Страницы | Что реализовано | Фрагмент кода | Результат |
|---|---|---|---|
| 6–7 | Структура и навигация | [Разметка](screenshots/nav.png) · [Медиазапрос](screenshots/navigation.png) | [Файлы](screenshots/tree.png) · [Шапка](screenshots/mobile.png) |
| 8–9 | Конвертер | [HTML](screenshots/form.png) · [CSS Grid](screenshots/grid.png) | [Компьютер](screenshots/desktop.png) |
| 10–11 | Адаптивная сетка | [До 1024 px](screenshots/breakpoint.png) · [До 600 px](screenshots/mobilegrid.png) | [Планшет](screenshots/tablet.png) · [Телефон](screenshots/phoneform.png) |
| 12–13 | Меню и выбор единицы | [Переключение меню](screenshots/navjs.png) · [Поиск в списке](screenshots/pickerjs.png) | [Меню](screenshots/menu.png) · [Выбор километра](screenshots/picker.png) |
| 14–15 | Таблица и поиск | [Разметка](screenshots/catalog-html.png) · [Ячейки](screenshots/render-row.png) · [Отбор](screenshots/filter.png) · [Обработчики](screenshots/wiring.png) | [Семь совпадений](screenshots/search.png) |
| 16–17 | Мобильный каталог и карточка | [Стили](screenshots/mobilecss.png) · [Характеристики](screenshots/facts.png) · [Заполнение](screenshots/cardjs.png) | [Каталог](screenshots/msearch.png) · [Метр на компьютере](screenshots/unit.png) · [Метр на телефоне](screenshots/mobile-unit.png) |
| 18–19 | Пересчёт и проверка ввода | [Формула](screenshots/convert.png) · [Проверка](screenshots/validation.png) · [Ошибка](screenshots/showerror.png) | [212 °F](screenshots/temp.png) · [0 К](screenshots/firefox.png) · [Ниже границы](screenshots/below.png) |
