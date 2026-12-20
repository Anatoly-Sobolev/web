"""Пособие по архитектуре «Меры». Запуск из корня: python scripts/build_architecture.py."""
from math import atan2, cos, sin
from os import environ
from pathlib import Path
from urllib.parse import quote
import json

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'architecture.pdf'
SITE = 'https://anatoly-sobolev.github.io/web/'
REPO = 'https://github.com/Anatoly-Sobolev/web'
LOCAL = 'http://mera.localhost:8080/'
DATA = json.loads((ROOT / 'data/units.json').read_text(encoding='utf-8'))
LENGTH = [u for u in DATA['units'] if u['category'] == 'length']
MATCHES = [u['name'] for u in LENGTH if 'метр' in u['name'].lower()]
if (len(DATA['categories']), len(DATA['units']), len(LENGTH), len(MATCHES)) != (12, 140, 20, 7):
    raise ValueError('Изменились данные справочника. Проверьте числа в примерах.')

# Все координаты — в пунктах от верхнего левого угла A4.
W, H = A4
L, R = 44, W - 44
A = R - L
C = W / 2
NAVY, INK, SLATE = '#11254D', '#172C48', '#465D78'
BLUE, TEAL, RUST = '#1C52D4', '#006F68', '#994017'
ICE, MINT, SAND = '#EBF2FF', '#E2F6F1', '#FFF0E3'
TINT, LINE, WHITE = '#F3F6FB', '#CDD8E7', '#FFFFFF'
SKY, AQUA = '#AECFFF', '#74E3CF'
BASE = Path(environ.get('MERA_FONT_DIR', 'C:/Windows/Fonts'))
for family, file in [('Book', 'segoeui.ttf'), ('Bold', 'segoeuib.ttf'), ('Code', 'consola.ttf')]:
    pdfmetrics.registerFont(TTFont(family, str(BASE / file)))

pdf = Canvas(str(OUT), pagesize=A4, pageCompression=1, invariant=1, lang='ru-RU')
pdf.setTitle('Мера. Как устроен справочник единиц измерения')
pdf.setAuthor('А. С. Соболев · ПИН-252т')
pdf.setSubject('Архитектура веб-приложения, сценарии работы и демонстрация')
pdf.setCreator('Проект «Мера» / scripts/build_architecture.py')
pdf.showOutline()
headers = [
    'Как устроена «Мера»', 'Как читать схемы', 'Три экрана справочника',
    'Две версии одного сайта', 'Кто за что отвечает', 'Что делает браузер', 'Как устроен PHP-код',
    'Как связаны данные', 'Как работает пересчёт', 'Когда нужен сервер',
    'Откуда взялись семь строк', 'Из карточки в конвертер', 'Что сработало и когда',
    'Если результата нет', 'Откуда берутся данные', 'Как запустить проект',
    'Где искать нужный код', 'Как показать проект на защите'
]
levels = {3: 'Общий вид', 5: 'Устройство', 10: 'Сценарии', 15: 'Реализация'}
page_no = 0


def box(x, y, w, h, bg, radius=0, border=None):
    pdf.setFillColor(HexColor(bg))
    pdf.setStrokeColor(HexColor(border or bg))
    pdf.setLineWidth(.8)
    pdf.roundRect(x, H-y-h, w, h, radius, stroke=bool(border), fill=1)


def line(x1, y1, x2, y2, color=LINE, weight=1, dotted=False):
    pdf.setStrokeColor(HexColor(color))
    pdf.setLineWidth(weight)
    pdf.setDash([3, 3] if dotted else [])
    pdf.line(x1, H-y1, x2, H-y2)
    pdf.setDash([])


def dot(x, y, r, color):
    pdf.setFillColor(HexColor(color))
    pdf.circle(x, H-y, r, fill=1, stroke=0)


def arrow(x, y, endx, endy, color=BLUE, dashed=False):
    angle = atan2(endy-y, endx-x)
    line(x, y, endx, endy, color, 1.45, dashed)
    for tilt in (-.52, .52):
        line(endx, endy, endx-6*cos(angle+tilt), endy-6*sin(angle+tilt), color, 1.45)


def link(x, y, w, h, target):
    rect = (x, H-y-h, x+w, H-y)
    if isinstance(target, int):
        pdf.linkRect('', f'p{target}', rect, relative=0, thickness=0)
    else:
        pdf.linkURL(target, rect, relative=0, thickness=0)


def text(x, y, s, size=12, font='Book', color=INK, align='left', limit=None, dest=None):
    width = pdfmetrics.stringWidth(s, font, size)
    left = x - {'left': 0, 'center': .5, 'right': 1}[align] * width
    if left < 0 or left+width > W or (limit and width > limit + .2):
        raise ValueError(f'Стр. {page_no}, ширина {width:.1f} вместо {limit}: {s}')
    if any(ord(ch) not in pdfmetrics.getFont(font).face.charWidths for ch in s):
        raise ValueError(f'Нет символа в шрифте {font}: {s}')
    pdf.setFillColor(HexColor(color))
    pdf.setFont(font, size)
    pdf.drawString(left, H-y, s)
    if dest is not None:
        link(left, y-size, width, size+4, dest)
    return width


def para(x, y, w, s, size=12.1, leading=17.8, color=INK, font='Book', bottom=None):
    lines = []
    for part in s.split('\n'):
        current = ''
        for word in part.split(' '):
            test = (current+' '+word).lstrip()
            if pdfmetrics.stringWidth(test, font, size) > w:
                lines.append(current)
                current = word
            else:
                current = test
        lines.append(current)
    for sentence in lines:
        text(x, y, sentence, size, font, color, limit=w)
        y += leading
    if bottom is not None and y-leading > bottom:
        raise ValueError(f'Стр. {page_no}, низ {y-leading} > {bottom}: {s}')
    return y


def label(x, y, s, color=BLUE):
    text(x, y, s.upper(), 9.4, 'Bold', color)


def filelink(x, y, path, title=None, size=10.6):
    mode = 'tree' if path.endswith('/') else 'blob'
    text(x, y, title or path, size, 'Code', BLUE, dest=f'{REPO}/{mode}/main/{path}')


def code_link(x, y, path, fragment, title=None):
    """Ищем начало блока заново при каждой сборке, чтобы ссылки не устаревали."""
    lines = (ROOT / path).read_text(encoding='utf-8').splitlines()
    index = next(n for n, s in enumerate(lines, start=1) if fragment in s)
    target = f'{REPO}/blob/main/{path}#L{index}'
    text(x, y, title or f'{path}  ·  строка {index}', 10.8, 'Code', BLUE, dest=target)


def number(x, y, value, color=BLUE):
    dot(x, y, 11, color)
    text(x, y+3.6, str(value), 10.1, 'Bold', WHITE, 'center')


def ruler(x, y, width, n, color, down=True):
    line(x, y, x+width, y, color, 1.1)
    for i in range(n+1):
        a = x + i*width/n
        h = 12 if i % 10 == 0 else (8 if i % 5 == 0 else 4)
        line(a, y, a, y+(h if down else -h), color, .86)


def start():
    global page_no
    if page_no:
        pdf.showPage()
    page_no += 1
    pdf.bookmarkPage(f'p{page_no}')
    pdf.addOutlineEntry(f'{page_no:02d}   {headers[page_no-1]}', f'p{page_no}')


def page(lead):
    start()
    level = max((i for i in levels if i <= page_no), default=0)
    tag = f'{list(levels).index(level)+1:02d}    /    {levels[level].upper()}' if level else 'ПУТЕВОДИТЕЛЬ'
    ruler(L, 30, 34, 10, BLUE)
    text(L+45, 40, 'МЕРА', 11.4, 'Bold', NAVY, dest=1)
    text(R, 40, tag, 9.8, 'Bold', BLUE, 'right')
    line(L, 56, R, 56)
    text(L, 99, headers[page_no-1], 27.3, 'Bold', NAVY, limit=A)
    para(L, 129, A, lead, 13.2, 19.2, SLATE, bottom=169)
    line(L, 786, R, 786)
    text(L, 807, 'К содержанию', 10.3, 'Bold', BLUE, dest=2)
    text(C, 807, 'ОСНОВЫ WEB-ТЕХНОЛОГИЙ', 8.6, 'Book', SLATE, 'center')
    text(R, 807, f'{page_no:02d}  /  {len(headers)}', 10.5, 'Code', NAVY, 'right')


def node(x, y, w, a, b='', bg=ICE, color=BLUE, h=62, font='Bold'):
    box(x, y, w, h, bg, 7)
    text(x+w/2, y+h/2+(4 if not b else -3), a, 12.5, font, color, 'center', w-10)
    if b:
        text(x+w/2, y+h/2+15, b, 10.4, 'Book', INK, 'center', w-8)


def flow(y, items, gap=26, height=62):
    w = (A-gap*(len(items)-1))/len(items)
    for i, item in enumerate(items):
        x = L + (w+gap)*i
        node(x, y, w, *item, h=height)
        if i:
            arrow(x-gap+4, y+height/2, x-5, y+height/2, SLATE)


def detail(y, n, title, body, height=85, color=BLUE):
    number(L+12, y-4, n, color)
    text(L+36, y, title, 13.3, 'Bold', NAVY, limit=A-36)
    para(L+36, y+21, A-40, body, 11.9, 17.45, bottom=y+height-10)


def note(y, title, body, h=89, bg=MINT, accent=TEAL):
    box(L, y, A, h, bg, 8)
    text(L+16, y+23, title, 12.6, 'Bold', accent, limit=A-32)
    para(L+16, y+44, A-32, body, 11.65, 16.8, INK, bottom=y+h-10)


def columns(y, left, right, bottom):
    for x, (title, body) in zip([L, C+12], [left, right]):
        line(x, y, x+A/2-12, y, LINE, 1.2)
        text(x, y+23, title, 13.2, 'Bold', NAVY, limit=A/2-12)
        para(x, y+45, A/2-16, body, 11.7, 17.2, bottom=bottom)


def bar(y, code, target=None):
    box(L, y, A, 39, NAVY, 6)
    text(L+13, y+24, code, 11.6, 'Code', WHITE, limit=A-25)
    if target:
        link(L, y, A, 39, target)


# 1. Обложка. Три линейки отмечают одну и ту же температуру.
start()
box(0, 0, W, H, NAVY)
ruler(L, 43, 48, 10, AQUA)
text(L+63, 54, 'МЕРА', 14.5, 'Bold', WHITE)
text(R, 53, 'ОСНОВЫ WEB-ТЕХНОЛОГИЙ', 10.1, 'Bold', SKY, 'right')
text(L-2, 154, 'Как устроена', 49, 'Bold', WHITE)
text(L-3, 214, '«Мера»', 54, 'Bold', WHITE)
para(L+1, 259, 490, 'Архитектура справочника единиц измерения\nот действий на экране до запросов к базе данных', 16.2, 24, SKY)
box(L, 327, A, 299, '#173665', 12)
marker = L+22+0.75*(A-44)
line(marker, 358, marker, 600, AQUA, 1.2, True)
for k, (title, value, subtitle) in enumerate([
    ('Цельсий', '100 °C', 'ввод'), ('Кельвин', '373,15 К', 'через базовую единицу'), ('Фаренгейт', '212 °F', 'результат')
]):
    y = 386+k*90
    text(L+22, y-13, title, 13.2, 'Bold', WHITE)
    text(L+22, y+22, subtitle, 10.8, 'Book', SKY)
    ruler(L+22, y, A-44, 80, '#85A8DE')
    dot(marker, y, 7, NAVY)
    dot(marker, y, 4.1, AQUA)
    text(marker-12, y-12, value, 19, 'Bold', AQUA, 'right')
text(L, 682, 'Одна температура, три способа её записать.', 14.7, 'Bold', WHITE)
text(L, 708, 'Разбор пересчёта на странице 9  →', 12.5, 'Book', AQUA, dest=9)
line(L, 754, R, 754, '#43618D')
text(L, 781, 'А. С. Соболев   /   ПИН-252т', 12, 'Bold', WHITE)
text(L, 802, 'Омск   ·   2026', 10.7, 'Book', SKY)
text(R, 790, 'Содержание  →', 12.2, 'Bold', AQUA, 'right', dest=2)

# 2. Содержание и навигация.
page('Начните с трёх экранов. Затем разберите один пример и проследите, где он обрабатывается. Названия разделов и номера страниц ведут к нужной схеме.')
for i, (start_at, end_at, subtitle) in enumerate([
    (3, 4, 'Что видит пользователь?'), (5, 9, 'Кто отвечает за результат?'),
    (10, 14, 'Какие части включаются по очереди?'), (15, 18, 'Как собрать и показать проект?')
]):
    top = [175, 273, 432, 591][i]
    line(L, top, R, top)
    text(L, top+26, f'0{i+1}', 16, 'Code', BLUE)
    text(L+36, top+26, levels[start_at], 15, 'Bold', NAVY, dest=start_at)
    text(R, top+25, subtitle, 10.3, 'Book', SLATE, 'right')
    for j in range(start_at, end_at+1):
        y = top + 54 + (j-start_at)*21
        text(L+36, y, headers[j-1], 11.8, 'Book', INK)
        text(R-2, y, str(j).zfill(2), 11.4, 'Code', BLUE, 'right')
        link(L+32, y-14, A-32, 20, j)
text(L, 767, 'Синие имена файлов открывают исходный код на GitHub.', 10.5, 'Book', SLATE)

# 3. Реальные экраны проекта, снятые на ширине 360 px.
page('Допустим, вы хотите перевести метры в сантиметры. Ответ можно получить сразу. Если нужно понять, откуда взялось число, откройте каталог и карточку единицы.')
screen = ROOT / 'docs/lab-03/screenshots/12_mobile_pages.png'
pdf.drawImage(str(screen), L, H-187-A*830/1152, A, A*830/1152)
for i, (title, body) in enumerate([
    ('Конвертер', 'Введите 100, выберите метры и сантиметры. Получится 10 000 см.'),
    ('Каталог', 'Выберите «Длина» и найдите «метр». В списке будет семь совпадений.'),
    ('Карточка', 'Откройте «Метр». Здесь указаны обозначения и соотношения с другими единицами длины.')
]):
    x = L + 5 + i*166.4
    text(x, 584, title, 13.5, 'Bold', BLUE)
    para(x, 605, 151, body, 11.4, 16.3, bottom=690)
note(701, 'Можно начать с любого экрана', 'В карточке есть ссылка «Открыть в конвертере». Она подставит единицу за вас. На телефоне список единиц открывается в панели с поиском.', 74)

# 4. Источники и поведение двух версий.
page('Страницы выглядят почти одинаково. Чтобы различить версии, спросите, где лежат данные и кто отбирает строки для каталога.')
label(L, 199, 'А   /   Статическая версия')
flow(216, [('Файлы сайта', 'HTML, CSS, JS'), ('Данные', 'units-data.js'), ('Браузер', 'строит страницу', MINT, TEAL)])
para(L, 305, A, 'Браузер получает страницу и готовый список единиц. JavaScript строит таблицу и скрывает неподходящие строки при изменении фильтра.', bottom=365)
text(L, 383, 'Открыть сайт на GitHub Pages  →', 11.5, 'Bold', BLUE, dest=SITE)
line(L, 406, R, 406)
label(L, 438, 'Б   /   Серверная версия', TEAL)
flow(455, [('PostgreSQL', 'хранит записи', MINT, TEAL), ('PHP', 'собирает HTML'), ('Браузер', 'показывает ответ')])
para(L, 546, A, 'Вы отправляете форму поиска. PHP запрашивает подходящие записи в PostgreSQL и возвращает страницу с результатами. При следующем запросе сайт покажет изменения в базе.', bottom=611)
text(L, 625, 'Открыть серверную версию после запуска Docker  →', 11.5, 'Bold', BLUE, dest=LOCAL)
note(661, 'Общее у двух версий', 'В обеих версиях работают одни и те же стили и сценарий app.js. Когда единицы уже загружены, смена числа в конвертере обычно обрабатывается прямо в браузере.', 101)

# 5. Общая схема передачи запроса и ответа.
page('У каждой части серверной версии своя работа. Слева показан путь запроса за данными, справа по тому же маршруту возвращается ответ.')
actors = [
    ('Браузер', 'Показывает форму и реагирует на действия.', BLUE, ICE),
    ('NGINX', 'Принимает запрос и выбирает обработчик.', NAVY, TINT),
    ('PHP', 'Решает, что запросить и как оформить страницу.', BLUE, ICE),
    ('PostgreSQL', 'Хранит записи и находит подходящие строки.', TEAL, MINT)
]
label(L+5, 194, 'Запрос')
label(R-70, 194, 'Ответ', TEAL)
for i, (name, body, col, bg) in enumerate(actors):
    y = 215+101*i
    box(L+3, y, A-6, 55, bg, 6)
    text(L+19, y+33, name, 13.5, 'Bold', col)
    text(L+136, y+32, body, 11.6, 'Book', INK, limit=A-146)
    if i < 3:
        arrow(L+28, y+60, L+28, y+96)
        arrow(R-28, y+96, R-28, y+60, TEAL)
        text(L+42, y+82, ['Адрес страницы', 'Задание для PHP-FPM', 'Запрос на языке SQL'][i], 11.4, 'Book', BLUE)
        text(R-42, y+82, ['Готовая страница', 'Разметка HTML', 'Найденные строки'][i], 11.4, 'Book', TEAL, 'right')
columns(609,
        ('Почему два сервера?', 'NGINX принимает обращения из браузера. Сервер базы данных отвечает на вопросы приложения. Браузер обращается только к NGINX.'),
        ('Когда путь короче?', 'Стили, значки и файлы JavaScript NGINX отдаёт сам. Для них не требуется выполнение PHP или запрос к базе.'), 727)
filelink(L, 756, 'docker/nginx/default.conf')
filelink(C+12, 756, 'app/src/Database.php')

# 6. Взаимодействие разметки, стилей и обработчиков.
page('Клиентская часть сайта работает в браузере. На примере поля ввода видно, как HTML, CSS и JavaScript дополняют друг друга.')
label(L, 194, 'Поле значения на главной странице')
flow(211, [('HTML', 'поле для числа'), ('CSS', 'размер и цвет'), ('JavaScript', 'реакция на ввод', MINT, TEAL)])
columns(302, ('Как сценарий находит поле', 'У формы есть метка data-converter. По ней сценарий находит конвертер, а по имени value — поле с числом. В каталоге этой формы нет, и этот блок пропускается.'),
        ('Как страница меняет вид', 'Стили задают расположение элементов. На телефоне поля идут друг под другом. Строки каталога выглядят как карточки, но содержат те же сведения.'), 440)
label(L, 460, 'Какие функции подключаются при открытии страницы')
for i, (name, role) in enumerate([
    ('initMenu()', 'Открывает меню и закрывает его по Escape.'),
    ('initConverter()', 'Связывает ввод и выбор единиц с пересчётом.'),
    ('initCategoryGrid()', 'Строит список категорий в статической версии.'),
    ('initUnitSheet()', 'Даёт искать и выбирать единицы на телефоне.'),
    ('initCatalog()', 'Подключает поиск и фильтр в каталоге.'),
    ('initUnitPage()', 'Заполняет карточку в статической версии.')
]):
    y = 491+i*29
    line(L, y-18, R, y-18)
    code_link(L, y+2, 'site/js/app.js', 'function '+name.split('(')[0]+'(', name)
    text(205, y+2, role, 11.6, 'Book', INK, limit=R-205)
para(L, 675, A, 'Начните с конца app.js. Там перечислены функции запуска. Панель выбора initUnitSheet() подключается внутри конвертера. Её используют оба поля единиц.', 11.9, 17.4, bottom=730)
filelink(L, 753, 'site/index.html')
filelink(L+163, 753, 'site/css/style.css')
filelink(R-113, 753, 'site/js/app.js')

# 7. Карта кода с короткими ссылками.
page('Каждая страница начинается со своего файла. Общие модули помогают всем трём страницам одинаково обращаться к базе и оформлять ответы.')
label(L, 198, 'Три входа в папке app/public')
for i, (f, name) in enumerate([('index.php', 'Конвертер'), ('catalog.php', 'Каталог'), ('unit.php', 'Карточка')]):
    x = L + i*173
    node(x, 214, 161, name, f, ICE, BLUE)
    link(x, 214, 161, 62, REPO+'/blob/main/app/public/'+f)
    line(x+80.5, 276, x+80.5, 293, BLUE)
line(L+80.5, 293, L+426.5, 293, BLUE)
arrow(C, 293, C, 313)
node(L, 319, A, 'Общее начало запроса', 'bootstrap.php подключает функции, классы и настройки', TINT, NAVY, 55)
link(L, 319, A, 55, REPO+'/blob/main/app/src/bootstrap.php')
for i, (file, title, body) in enumerate([
    ('app/src/Database.php', 'Соединение', 'Подключает PHP к PostgreSQL через PDO. Это общий интерфейс PHP для работы с базами данных.'),
    ('app/src/UnitRepository.php', 'Доступ к данным', 'На языке SQL задаёт, какие записи выбрать. Ищет одну единицу, фильтрует список и считает строки.'),
    ('app/src/helpers.php', 'Общие операции', 'Разбирает и форматирует числа, переводит единицы, подготавливает текст для HTML.'),
    ('app/templates/', 'Оформление', 'Общие шапка, подвал и сообщение о сбое базы. Основное содержимое выводит файл страницы.')
]):
    y = 403 + i*70
    text(L, y+8, title, 12.6, 'Bold', NAVY)
    filelink(L, y+28, file, size=10.4)
    para(221, y+7, R-221, body, 11.4, 16, bottom=y+46)
    line(L, y+54, R, y+54)
note(687, 'С чего начать чтение кода', 'Для поиска откройте catalog.php. Найдите вызов search() и перейдите к нему в UnitRepository.php. Затем вернитесь к циклу foreach, который выводит строки.', 82)

# 8. Модель данных.
page('Категория отвечает на вопрос «Что измеряем?». Единица уточняет, в чём выражено значение. У одной категории может быть много единиц.')
label(L, 197, 'Пример связи в PostgreSQL')
for x, w, heading, records, bg, color in [
    (L, 199, 'categories', [('Код', 'length'), ('Название', 'Длина'), ('Размерность', 'L')], ICE, BLUE),
    (C+32, R-C-32, 'units', [('Код', 'centimetre'), ('Название', 'Сантиметр'), ('Коэффициент', '0,01')], MINT, TEAL)
]:
    box(x, 214, w, 157, WHITE, 7, LINE)
    box(x, 214, w, 42, bg, 6)
    text(x+13, 241, heading, 14.5, 'Code', color)
    for k, (a, b) in enumerate(records):
        text(x+12, 282+32*k, a, 11.4, 'Book', SLATE)
        text(x+w-12, 282+32*k, b, 11.6, 'Bold', INK, 'right')
line(243, 293, C+32, 293, NAVY, 1.4)
line(253, 284, 253, 302, NAVY, 1.4)
for dy in [-9, 9]:
    line(C+18, 293, C+32, 293+dy, NAVY, 1.4)
text(284, 279, '1  :  N', 11.8, 'Code', NAVY, 'center')
text(C, 403, 'categories.id   ←   units.category_id', 13.6, 'Code', BLUE, 'center')
para(L, 435, A, 'В каждой строке units есть номер её категории. Он указывает на поле id в таблице categories. Так у метра, сантиметра и километра находится общее название «Длина».', bottom=485)
label(L, 512, 'Три строки одной категории')
for x, title in zip([L, 217, 352], ['Единица', 'Коэффициент', 'В метрах']):
    text(x, 538, title, 11, 'Bold', SLATE)
for i, parts in enumerate([('Километр', '1 000', '1 км = 1 000 м'), ('Метр', '1', '1 м = 1 м'), ('Сантиметр', '0,01', '1 см = 0,01 м')]):
    y = 554+33*i
    line(L, y-5, R, y-5)
    for x, val in zip([L, 217, 352], parts):
        text(x, y+15, val, 12.1, 'Bold' if i == 1 else 'Book', TEAL if i == 1 else INK)
para(L, 684, A, 'В категории длины за основу принят метр. В таблице units у него стоит признак is_base. Поле factor показывает, на что умножить длину, чтобы получить метры.', 11.9, 17.4, bottom=736)
filelink(L, 760, 'database/schema.sql')
filelink(C, 760, 'data/units.json')

# 9. Два разобранных примера.
page('У каждой категории есть базовая единица. Сначала выражаем величину в ней, затем в нужной единице. Так одна формула подходит для разных пар.')
label(L, 199, 'Пример 1   /   Из километров в сантиметры')
flow(222, [('2,5 км', 'исходная длина'), ('2 500 м', 'базовая единица', TINT, NAVY), ('250 000 см', 'результат', MINT, TEAL)])
columns(305, ('Умножаем на 1 000', 'Один километр содержит 1 000 метров. Получаем 2,5 × 1 000 = 2 500 м.'),
        ('Делим на 0,01', 'Один сантиметр равен 0,01 метра. В 2 500 метрах их будет 250 000.'), 410)
label(L, 438, 'Пример 2   /   Из градусов Цельсия в градусы Фаренгейта', TEAL)
flow(459, [('100 °C', 'исходная шкала'), ('373,15 К', 'общая шкала', TINT, NAVY), ('212 °F', 'результат', MINT, TEAL)])
para(L, 550, A, 'У температурных шкал разные точки отсчёта. Чтобы перейти к кельвинам, к 100 прибавляем 273,15. Для пары °C и °F весь пересчёт можно сократить до одной формулы.', bottom=606)
text(C, 640, '100 × 1,8 + 32 = 212 °F', 21, 'Bold', NAVY, 'center')
note(672, 'Проверьте себя', 'Что получится при 0 °C? Множитель даст ноль, но сдвиг останется. Ответ равен 32 °F. А при −459,67 °F получим 0 К. Температуру ниже этой границы сайт отклонит.', 95)

# 10. Последовательность. Стрелки вправо — вызов, влево — результат.
page('Вы открыли ссылку на перевод 100 °C в градусы Фаренгейта. Затем в том же поле заменили 100 на 0. На экране изменилось число, а путь вычисления стал короче.')
bar(184, '/?value=100&from=celsius&to=fahrenheit', LOCAL+'?value=100&from=celsius&to=fahrenheit')
actors = [('Браузер', L+35), ('NGINX', L+174), ('PHP', L+319), ('PostgreSQL', R-44)]
for a, (name, x) in enumerate(actors):
    text(x, 261, name, 12, 'Bold', NAVY, 'center')
    line(x, 275, x, 500, LINE, 1, True)
for k, (src, dst, title) in enumerate([
    (0, 1, 'Адрес с параметрами'), (1, 2, 'Запуск index.php'), (2, 3, 'Запрос единиц'),
    (3, 2, 'Коэффициенты'), (2, 1, 'Форма и ответ'), (1, 0, 'Страница')
]):
    y = 302 + 37*k
    x1, x2 = actors[src][1], actors[dst][1]
    col = BLUE if src < dst else TEAL
    arrow(x1, y, x2, y, col)
    dot(x1, y, 2.8, col)
    text((x1+x2)/2, y-8, title, 10.1, 'Book', col, 'center', abs(x2-x1)-6)
label(L, 531, 'Дальше работает браузер')
flow(548, [('Ввод', '0 °C'), ('JavaScript', 'читает коэффициенты'), ('Обновление', '32 °F', MINT, TEAL)])
para(L, 641, A, 'При загрузке PHP записал коэффициенты в варианты выбора единиц. Теперь функция calculate() читает их из формы и меняет текст результата. Новый запрос к базе не нужен.', bottom=697)
para(L, 716, A, 'Если JavaScript выключен, нажмите «Конвертировать». Браузер отправит форму, и результат снова рассчитает PHP.', 11.6, 16.7, SLATE, bottom=743)
filelink(L, 765, 'site/js/app.js', 'site/js/app.js  ·  initConverter()')
filelink(C+9, 765, 'app/public/index.php')

# 11. Один и тот же фильтр в двух версиях.
page('В каталоге выберите категорию «Длина» и введите «метр». Чтобы строка осталась в списке, она должна пройти оба условия.')
for i, (n, tag, col, bg) in enumerate([
    (len(DATA['units']), 'весь каталог', BLUE, ICE), (len(LENGTH), 'только длина', BLUE, ICE),
    (len(MATCHES), 'содержат «метр»', TEAL, MINT)
]):
    x = L+174*i
    box(x, 190, 158, 95, bg, 8)
    text(x+79, 235, str(n), 29, 'Bold', col, 'center')
    text(x+79, 263, tag, 11.5, 'Book', INK, 'center')
    if i:
        arrow(x-12, 237, x-3, 237, SLATE)
para(L, 316, A, ', '.join(MATCHES).lower().capitalize()+'.', 12.2, 17.8, NAVY, 'Bold', bottom=350)
bar(365, '/catalog.php?category=length&q=метр', LOCAL+'catalog.php?category=length&q=%D0%BC%D0%B5%D1%82%D1%80')
columns(436,
        ('В серверной версии', 'Нажмите «Найти». В адресе появятся два параметра. Файл catalog.php прочитает их и вызовет search(). База вернёт совпадения. PHP для каждой строки создаст ссылку на карточку.'),
        ('В статической версии', 'Введите запрос. Функция initCatalog() уже создала таблицу из данных файла. При вводе сценарий скрывает неподходящие строки и обновляет счётчик. Страница остаётся открытой.'), 610)
filelink(L, 613, 'app/public/catalog.php')
filelink(C+12, 613, 'site/js/app.js', 'site/js/app.js  ·  initCatalog()')
note(651, 'Почему «километр» тоже подходит?', 'Ищется фрагмент названия или обозначения. В слове «километр» есть «метр». Поиск учитывает русские и английские поля. Если снять ограничение по категории, область поиска расширится.', 109)

# 12. Конкретный переход в карточку.
page('Из семи совпадений выберем «Сантиметр». Браузер передаст в адресе короткий код единицы. В базе у неё есть ещё и внутренний числовой номер.')
bar(181, '/unit.php?id=centimetre', LOCAL+'unit.php?id=centimetre')
detail(258, 1, 'Найти одну запись', 'Файл unit.php получает код centimetre и передаёт его в findUnit(). Из ответа он узнаёт название, коэффициент и категорию «Длина».')
detail(347, 2, 'Подобрать единицы для сравнения', 'Метод search() загружает все 20 единиц длины. Страница исключает сам сантиметр. Остаётся 19 соотношений, а базовой единицей служит метр.')
detail(436, 3, 'Сформировать ссылку', 'Кнопка «Открыть в конвертере» задаёт три параметра. Значение равно 1, исходная единица — сантиметр, целевая — метр.')
bar(507, '/?value=1&from=centimetre&to=metre', LOCAL+'?value=1&from=centimetre&to=metre')
text(C, 598, '1 см = 0,01 м', 25.8, 'Bold', TEAL, 'center')
para(L, 638, A, 'Попробуйте открыть карточку самого метра. Для базовой единицы сайт выбирает первую другую единицу в списке категории. Целевую единицу можно сменить в форме.', bottom=689)
line(L, 712, R, 712)
filelink(L, 741, 'app/public/unit.php')
filelink(C+6, 741, 'app/src/UnitRepository.php')
text(L, 762, 'Выбор записи и построение ссылки', 10.3, 'Book', SLATE)
text(C+6, 762, 'Поиск по коду и по категории', 10.3, 'Book', SLATE)

# 13. Сводная таблица участников.
page('Прочитайте одну строку слева направо. По ней можно восстановить путь действия от нажатия кнопки до ответа на экране.')
label(L, 187, 'Серверная версия с включённым JavaScript')
edges = [L, 177, 307, 421, R]
box(L, 207, A, 37, NAVY, 5)
for x, name in zip(edges, ['Действие', 'Браузер', 'PHP', 'PostgreSQL']):
    text(x+9, 231, name, 11.2, 'Bold', WHITE)
rows = [
    ('Открыть главную', 'Запрашивает страницу', 'Готовит списки и ответ', 'Возвращает единицы и группы'),
    ('Ввести новое число', 'Считает и меняет ответ', 'Не вызывается', 'Нет запроса'),
    ('Сменить единицу «Из»', 'Ограничивает список «В»', 'Не вызывается', 'Нет запроса'),
    ('Нажать «Найти»', 'Отправляет фильтры', 'Строит таблицу', 'Отбирает совпадения'),
    ('Открыть карточку', 'Передаёт код единицы', 'Строит формулы', 'Возвращает запись и её группу'),
    ('Открыть status.php', 'Показывает отчёт', 'Проверяет связь', 'Считает единицы по категориям')
]
for i, row in enumerate(rows):
    y = 244+i*66
    box(L, y, A, 66, [WHITE, TINT][i % 2])
    if i in (1, 2):
        box(edges[2], y, R-edges[2], 66, MINT)
    for k, item in enumerate(row):
        col = TEAL if i in (1, 2) and k >= 2 else INK
        para(edges[k]+9, y+20, edges[k+1]-edges[k]-15, item, 11.2, 15.1, col, 'Bold' if k == 0 else 'Book', y+56)
    line(L, y+66, R, y+66)
for x in edges[1:-1]:
    line(x, 244, x, 640, LINE, .7)
note(672, 'Как проверить это в браузере', 'Откройте вкладку «Сеть» в инструментах разработчика и очистите список. Измените число, затем выполните поиск в каталоге. В первом случае нового запроса не будет, во втором появится запрос к catalog.php.', 100)

# 14. Дерево решений по наблюдаемому результату.
page('Откройте вкладку «Сеть» в инструментах разработчика. В строке запроса есть код HTTP. По нему можно отличить пустую выборку от ошибки.')
label(L, 193, 'Если открыта PHP-версия')
line(L+6, 220, L+6, 508, LINE, 1.6)
for i, (code, title, body, col, bg, suffix) in enumerate([
    ('200', 'Совпадений нет', 'Введите «гигаметр». Запрос выполнен, но подходящих строк нет. Сбросьте фильтры, чтобы вернуть весь список.', TEAL, MINT, 'catalog.php?q='+quote('гигаметр')),
    ('404', 'Единица не найдена', 'Откройте unit.php?id=gigametre. Такой записи в справочнике нет. Перейдите в каталог и выберите существующую единицу.', BLUE, ICE, 'unit.php?id=gigametre'),
    ('503', 'База недоступна', 'Приложение не смогло получить данные. Проверьте состояние PostgreSQL. После восстановления связи повторите запрос.', RUST, SAND, None)
]):
    y = 231+i*118
    dot(L+6, y+9, 4, col)
    line(L+10, y+9, L+26, y+9, col)
    box(L+26, y-12, 66, 45, bg, 6)
    text(L+59, y+17, code, 16.8, 'Bold', col, 'center')
    text(L+109, y+4, title, 14, 'Bold', col)
    para(L+109, y+26, A-109, body, 11.9, 17.5, bottom=y+88)
    if suffix:
        link(L+26, y-12, 66, 45, LOCAL+suffix)
line(L, 577, R, 577)
text(L, 607, 'А если введено «abc»?', 14.6, 'Bold', NAVY)
para(L, 634, A, 'Конвертер скроет прежний ответ и попросит ввести число. В уже открытой форме эту проверку делает JavaScript. Соединение с базой здесь проверять не нужно.', bottom=688)
para(L, 713, A, 'В статической версии сообщение о неизвестной единице показывает сам браузер. Файл unit.html может прийти с кодом 200, даже если такого id нет в данных.', 11.7, 17.4, SLATE, bottom=760)

# 15. Подготовка данных не входит в обработку каждого запроса.
page('У проекта один исходный справочник. Из него заранее получают файл для браузера и набор команд для заполнения базы. На работающем сайте эти копии живут отдельно.')
node(L+105, 186, A-210, 'data/units.json', 'Категории, единицы и коэффициенты', TINT, NAVY, 62, 'Code')
link(L+105, 186, A-210, 62, REPO+'/blob/main/data/units.json')
arrow(C, 252, C, 274)
bar(279, 'node scripts/build_data.js', REPO+'/blob/main/scripts/build_data.js')
line(C, 318, C, 339, BLUE)
line(L+118, 339, R-118, 339, BLUE)
for i, (file, title, action, col, bg) in enumerate([
    ('site/js/units-data.js', 'Статическая версия', 'Браузер читает файл', BLUE, ICE),
    ('database/seed.sql', 'Серверная версия', 'PostgreSQL получает записи', TEAL, MINT)
]):
    x = L if not i else R-236
    arrow(x+118, 339, x+118, 362, BLUE)
    node(x, 367, 236, file, title, bg, col, 59, 'Code')
    link(x, 367, 236, 59, REPO+'/blob/main/'+file)
    arrow(x+118, 430, x+118, 451, col)
    text(x+118, 474, action, 12.2, 'Bold', col, 'center')
columns(506, ('Если исправили JSON', 'После запуска генератора обновятся два файла. Для публикации статической версии нужно отправить обновлённый файл данных на GitHub.'),
        ('Если изменили запись в базе', 'Следующий запрос PHP увидит правку. Содержимое статического сайта от этого не изменится. Синхронизации в обратную сторону нет.'), 647)
note(659, 'Важно для действующей базы', 'При первом запуске с пустым томом контейнер PostgreSQL выполняет schema.sql и seed.sql. Повторный запуск этих файлов вручную заменит данные. Для точечной правки существующей базы используйте отдельное обновление.', 103, SAND, RUST)

# 16. Устройство окружения и запуск.
page('Docker Compose запускает три службы в одной внутренней сети. Браузеру достаточно знать адрес NGINX. Остальные службы находят друг друга по именам.')
label(L, 190, 'На компьютере')
text(R, 190, 'http://mera.localhost:8080/', 11.6, 'Code', BLUE, 'right', dest=LOCAL)
arrow(L+72, 203, L+72, 242)
text(L+86, 222, 'порт 8080', 10.6, 'Code', SLATE)
box(L, 247, A, 130, TINT, 8)
for i, (label1, label2, col, bg) in enumerate([
    ('NGINX', 'nginx:80', BLUE, WHITE), ('PHP-FPM', 'php:9000', BLUE, WHITE), ('PostgreSQL', 'db:5432', TEAL, MINT)
]):
    x = L+12+i*175
    node(x, 264, 133, label1, label2, bg, col, 61)
    if i:
        arrow(x-37, 294, x-6, 294, BLUE)
    text(x+66.5, 351, ['Принимает запрос', 'Выполняет PHP', 'Хранит данные'][i], 10.5, 'Book', SLATE, 'center')
para(L, 408, A, 'NGINX передаёт задания по протоколу FastCGI. PHP-FPM запускает процессы, которые выполняют PHP-код. База хранится в томе pgdata и сохраняется между запусками.', 11.9, 17.4, bottom=458)
label(L, 486, 'Запуск из папки с compose.yaml')
bar(502, 'docker compose up -d --build --wait')
text(L, 571, '1. Откройте главную страницу', 12.7, 'Bold', NAVY)
text(L, 593, LOCAL, 11.2, 'Code', BLUE, dest=LOCAL)
text(L, 634, '2. Проверьте подключение к базе', 12.7, 'Bold', NAVY)
text(L, 656, LOCAL+'status.php', 11.2, 'Code', BLUE, dest=LOCAL+'status.php')
para(L, 684, A, 'На странице состояния найдите fpm-fcgi, отметку «установлено» и таблицу из 12 категорий. В строке «Длина» должно быть 20 единиц.', 11.9, 17.6, bottom=724)
filelink(L, 754, 'compose.yaml')
filelink(L+136, 754, 'docker/nginx/default.conf')
filelink(R-130, 754, 'docker/php/zz-mera.conf', size=9.9)

# 17. Навигатор по коду. Каждая ссылка указывает на строку исходника.
page('Выберите вопрос и нажмите на имя файла. В GitHub откроется нужная строка. Если читаете код локально, найдите указанную функцию или название блока.')
for i, (title, path, key, hint) in enumerate([
    ('Где появляются данные главной страницы?', 'app/public/index.php', '$bySlug =', 'Массивы $bySlug и $byCategory дают два способа найти одну и ту же запись.'),
    ('Почему число сразу пересчитывается?', 'site/js/app.js', 'function calculate()', 'Функция calculate() проверяет ввод и обновляет ответ при изменении числа.'),
    ('Где выполняется та же формула на сервере?', 'app/src/helpers.php', 'function convert_value(', 'В convert_value() разделены масштаб и сдвиг температурной шкалы.'),
    ('Где искать условия поиска?', 'app/src/UnitRepository.php', 'public function search(', 'В search() сопоставьте категорию и текст в адресе с двумя условиями WHERE.'),
    ('Кто подставляет вторую единицу в ссылку?', 'app/public/unit.php', '$target =', 'Переменная $target определяет, в какую единицу перевести значение.'),
    ('Как таблица превращается в карточки?', 'site/css/style.css', '@media (max-width: 600px) {', 'В правилах для ширины до 600 px найдите стили .unit-table.'),
    ('Зачем тест добавляет запись в базу?', 'scripts/check_database.php', '$insert =', 'После INSERT тест запрашивает карточку по HTTP. Блок finally удаляет запись.')
]):
    y = 187+80*i
    line(L, y, R, y)
    text(L, y+22, title, 12.35, 'Bold', NAVY, limit=A)
    code_link(L, y+41, path, key)
    text(L, y+60, hint, 11.15, 'Book', SLATE, limit=A)
line(L, 747, R, 747)
text(L, 766, 'Проверить своё объяснение  →', 10.6, 'Bold', BLUE, dest=18)

# 18. Контрольные задания и обратные ссылки.
page('Начните с результата на экране. Затем объясните, откуда взялись данные и какой модуль выполнил действие. Ниже приведён пример короткого ответа.')
box(L, 182, A, 161, NAVY, 9)
label(L+17, 209, 'Пример рассказа', AQUA)
para(L+17, 238, A-36, '«Мера» переводит величины и помогает найти единицу по названию. В серверной версии NGINX принимает запрос, PHP получает данные из PostgreSQL и собирает страницу. При вводе числа браузер уже знает коэффициенты и сразу показывает результат. Поиск устроен иначе. Я отправляю запрос, а база выбирает подходящие записи.', 12.55, 18.4, WHITE, bottom=326)
label(L, 377, 'Попробуйте объяснить сами')
for i, (question, prompt, answer, pg) in enumerate([
    ('Что меняется при вводе 0 °C?', 'Сначала получите 212 °F, затем замените 100 на 0.', 'Браузер покажет 32 °F по уже загруженным коэффициентам.', 10),
    ('Почему в каталоге осталось семь строк?', 'Примените фильтр «Длина» и поищите «метр».', 'Остались единицы длины, в названии которых есть этот фрагмент.', 11),
    ('Откуда конвертер знает, что выбран сантиметр?', 'Откройте «Сантиметр» и перейдите к пересчёту.', 'Код centimetre передан в ссылке вместе с числом и целевой единицей.', 12),
    ('Как доказать, что страница получает данные из БД?', 'Покажите status.php, затем результат проверки базы.', 'Тест добавляет запись, открывает её по HTTP и удаляет после проверки.', 16)
]):
    y = 411+i*77
    text(L, y, question, 12.15, 'Bold', NAVY, limit=A-55)
    text(R, y, f'с. {pg}', 10.6, 'Bold', BLUE, 'right', dest=pg)
    text(L, y+19, prompt, 11.1, 'Book', SLATE, limit=A)
    text(L, y+37, answer, 11.1, 'Book', TEAL, limit=A)
    line(L, y+53, R, y+53)
bar(706, 'docker compose exec -T php php /var/www/scripts/check_database.php', REPO+'/blob/main/scripts/check_database.php')
text(L, 768, 'Код проекта на GitHub  →', 10.5, 'Bold', BLUE, dest=REPO)
text(R, 768, 'Открыть указатель кода  →', 10.5, 'Bold', BLUE, 'right', dest=17)
assert page_no == len(headers)
pdf.save()
print(f'{OUT} — {page_no} страниц')
