"""Оформление отчёта о лабораторной работе по инструкции АСОИУ, версия 8.2."""

from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.text.run import Run
from docx.text.paragraph import Paragraph
from PIL import ImageFont

from build_reports import Report


ASSIGNMENTS = {
    1: (
        'Разработать структурные макеты всех страниц сайта «Мера» до начала визуального дизайна и программирования.',
        ['определить состав страниц и состояния интерфейса по описанию темы 12',
         'разместить на каждой странице навигацию, формы и основные блоки',
         'подготовить варианты для телефона, планшета и компьютера',
         'показать переходы между страницами и сохранить прототипы в draw.io'],
        'Редактируемый файл с картой сайта, тремя вариантами каждой страницы и схемой состояний интерфейса.'
    ),
    2: (
        'Создать в Figma визуальный дизайн всех страниц сайта по утверждённым прототипам.',
        ['перенести структуру прототипов в Figma',
         'определить цвета и типографику, оформить кнопки, формы, карточки и меню',
         'подготовить макеты каждой страницы для трёх размеров экрана',
         'собрать повторяющиеся элементы в компоненты',
         'связать страницы интерактивными переходами в режиме Prototype'],
        'Макеты в Figma с общими стилями, компонентами и рабочими переходами между страницами.'
    ),
    3: (
        'Реализовать клиентскую часть сайта по разработанному макету Figma.',
        ['сверстать на HTML и CSS все страницы сайта',
         'обеспечить соответствие вёрстки дизайну Figma',
         'адаптировать страницы к экранам телефона, планшета и компьютера',
         'реализовать интерактивные элементы, предусмотренные дизайном',
         'организовать исходный код для повторного использования общих компонентов',
         'проверить страницы в современных браузерах'],
        'Работающая вёрстка всех страниц в трёх разрешениях без критических ошибок HTML и CSS и очевидных расхождений с макетом.'
    ),
    4: (
        'Развернуть локальное окружение для запуска веб-приложения и работы с базой данных.',
        ['настроить веб-сервер NGINX', 'настроить PHP и необходимую конфигурацию PHP-FPM',
         'установить и настроить MySQL или PostgreSQL', 'настроить виртуальный хост NGINX для проекта',
         'подключить PHP-приложение к базе данных', 'проверить запуск проекта через NGINX и выполнение PHP-кода',
         'продемонстрировать создание и выполнение запросов к базе данных'],
        'Сайт открывается через NGINX, сервер выполняет PHP-код, приложение подключается к базе данных и выполняет запросы.'
    ),
    5: (
        'Организовать взаимодействие веб-приложения с базой данных и динамический вывод данных на страницах.',
        ['создать структуру базы данных для справочника', 'заполнить базу тестовыми данными',
         'подключить PHP-приложение к MySQL или PostgreSQL', 'получить данные посредством SQL-запросов',
         'передать результаты запросов в представление веб-страницы', 'отобразить данные согласно разработанному дизайну',
         'обработать отсутствие данных и ошибки подключения'],
        'Содержимое страниц формируется из базы данных и отражает внесённые в неё изменения. Приложение обрабатывает основные ошибки работы с базой.'
    ),
}

TERMS = {
    1: [('Прототип', 'схема расположения блоков и элементов управления на странице'),
        ('Состояние интерфейса', 'вариант отображения страницы, зависящий от данных или действий пользователя')],
    2: [('Компонент', 'элемент макета, экземпляры которого связаны с общим образцом'),
        ('Фрейм', 'область в Figma, в которой размещаются элементы экрана'),
        ('Стиль', 'сохранённый набор свойств текста или цвета')],
    3: [('Адаптивная вёрстка', 'способ построения страницы, при котором расположение элементов меняется с размером окна'),
        ('Медиазапрос', 'условие применения стилей, зависящее от характеристик устройства или окна браузера')],
    4: [('Виртуальный хост', 'конфигурация веб-сервера, которая определяет обработку запросов для заданного имени узла'),
        ('Контейнер', 'изолированная среда для запуска процесса с его зависимостями')],
    5: [('Базовая единица', 'единица категории, через которую выполняется пересчёт значений'),
        ('Подготовленный запрос', 'SQL-запрос с параметрами, значения которых передаются отдельно от его текста')],
}


ABBREVIATIONS = {
    1: [('БД', 'база данных'), ('СИ', 'Международная система единиц'),
        ('СУБД', 'система управления базами данных'), ('px', 'пиксель')],
    2: [('CSS', 'Cascading Style Sheets, каскадные таблицы стилей'),
        ('px', 'пиксель'), ('мс', 'миллисекунда')],
    3: [
        ('БД', 'база данных'), ('CSS', 'Cascading Style Sheets, каскадные таблицы стилей'),
        ('DOM', 'Document Object Model, объектная модель документа'),
        ('HTML', 'HyperText Markup Language, язык гипертекстовой разметки'),
        ('URL', 'Uniform Resource Locator, адрес ресурса'),
    ],
    4: [
        ('БД', 'база данных'), ('ОС', 'операционная система'), ('СУБД', 'система управления базами данных'),
        ('FastCGI', 'Fast Common Gateway Interface, протокол связи веб-сервера с приложением'),
        ('HTTP', 'HyperText Transfer Protocol, протокол передачи гипертекста'),
        ('PDO', 'PHP Data Objects, интерфейс PHP для доступа к данным'),
        ('PHP-FPM', 'PHP FastCGI Process Manager, диспетчер процессов PHP'),
        ('SAPI', 'Server Application Programming Interface, интерфейс взаимодействия PHP со средой исполнения'),
        ('SQL', 'Structured Query Language, язык структурированных запросов'),
    ],
    5: [
        ('БД', 'база данных'), ('СИ', 'Международная система единиц'), ('СУБД', 'система управления базами данных'),
        ('FK', 'Foreign Key, внешний ключ'), ('HTML', 'HyperText Markup Language, язык гипертекстовой разметки'),
        ('HTTP', 'HyperText Transfer Protocol, протокол передачи гипертекста'),
        ('PDO', 'PHP Data Objects, интерфейс PHP для доступа к данным'), ('PK', 'Primary Key, первичный ключ'),
        ('SQL', 'Structured Query Language, язык структурированных запросов'),
    ],
}


# Report создаёт абзацы, таблицы и рисунки. Здесь задаём правила кафедры,
# порядок вводных страниц, нумерацию и ссылки в оглавлении.
class DepartmentReport(Report):
    def _setup(self):
        super()._setup()
        section = self.doc.sections[0]
        section.header_distance = section.footer_distance = Cm(1.25)
        styles = self.doc.styles
        for name in ('Normal', 'Heading 1', 'Heading 2', 'Caption', 'Listing Code'):
            style = styles[name]
            style.font.size = Pt(12 if name == 'Listing Code' else 14)
            style.font.color.rgb = RGBColor(0, 0, 0)
            style.font.bold = name.startswith('Heading')
            style.font.italic = False
            style.paragraph_format.line_spacing = 1 if name in ('Listing Code', 'Caption') else 1.3
        styles['Caption'].paragraph_format.space_before = Pt(3)

    def title_page(self):
        def center(text, before=0, bold=False, size=14):
            par = self.p(text, align='center', indent=False, bold=bold, size=size)
            par.paragraph_format.space_before = Pt(before)
            par.paragraph_format.line_spacing = 1.0

        center('ФГАОУ ВО «Омский государственный технический университет»', size=12)
        center('Кафедра «Автоматизированные системы обработки информации и управления»', size=12)
        center('ОТЧЁТ', before=156, bold=True)
        center(f'о лабораторной работе № {self.number} по дисциплине «Основы web-технологий»', before=18)
        center(f'«{self.theme}»')
        center('студента Соболева Анатолия Сергеевича группы ПИН-252т')
        center('Пояснительная записка', before=8)
        center('Шифр работы ЛР–02068999–ПИН-47-25 ПЗ', before=6)
        center('Направление подготовки 09.03.04 Программная инженерия')
        for who, name, space in [('Доцент, канд. техн. наук', 'Е. О. Викулов', 202),
                                 ('Студент', 'А. С. Соболев', 36)]:
            par = self.p(who + '\t' + name, align='left', indent=False)
            par.paragraph_format.tab_stops.add_tab_stop(Cm(17.5), WD_TAB_ALIGNMENT.RIGHT)
            par.paragraph_format.line_spacing = 1.0
            par.paragraph_format.space_before = Pt(space)
        center('Омск 2026', before=84)

    def _heading(self, text, level):
        par = self.doc.add_paragraph(style=f'Heading {level}')
        structural = not text[0].isdigit()
        text = text.upper() if structural else text
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER if structural else WD_ALIGN_PARAGRAPH.LEFT
        par.paragraph_format.first_line_indent = Cm(0 if structural else 1.25)
        par.paragraph_format.page_break_before = False
        par.paragraph_format.keep_with_next = True
        run = par.add_run(text)
        run.bold = True
        bookmark_id = str(len(self.headings) + 1)
        start = OxmlElement('w:bookmarkStart')
        start.set(qn('w:id'), bookmark_id)
        start.set(qn('w:name'), 'Section_' + bookmark_id)
        end = OxmlElement('w:bookmarkEnd')
        end.set(qn('w:id'), bookmark_id)
        run._r.addprevious(start)
        run._r.addnext(end)
        self.headings.append((level, text))
        return par

    def h1(self, text, new_page=True):
        if new_page:
            self.doc.paragraphs[-1].add_run().add_break(WD_BREAK.PAGE)
        return self._heading(text, 1)

    def h2(self, text):
        return self._heading(text, 2)

    def abstract(self, keywords, obj, goal, methods, results, scope):
        self.h1('Задание')
        purpose, tasks, result = ASSIGNMENTS[self.number]
        self.p(f'Лабораторная работа № {self.number} «{self.theme}».')
        self.p('Цель работы – ' + purpose[0].lower() + purpose[1:])
        self.p('Задачи работы', keep=True)
        self.bullets([task[0].upper() + task[1:] + '.' for task in tasks])
        self.p('Ожидаемый результат – ' + result[0].lower() + result[1:])
        self.h1('Реферат')
        self._abstract_stats = self.p('')
        self._abstract_stats.paragraph_format.space_after = Pt(10)
        self.p(keywords.upper(), align='left', indent=False, after=10)
        self.p('Объект разработки – ' + obj)
        self.p('Цель работы – ' + goal)
        self.p('Методы исследования – ' + methods)
        self.p('Результаты работы – ' + results)
        self.p('Область применения – ' + scope)

    def toc_placeholder(self):
        self.h1('Содержание')
        self._toc_anchor = self.doc.add_paragraph()
        # Вводные листы входят в счёт, но печатная нумерация начинается после содержания.
        section = self.doc.add_section(WD_SECTION.NEW_PAGE)
        section.footer.is_linked_to_previous = False
        footer = section.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        footer.paragraph_format.line_spacing = 1
        run = footer.add_run()
        run.font.name, run.font.size = 'Times New Roman', Pt(14)
        self._field(run, 'PAGE')
        self.h1('Определения, обозначения и сокращения', new_page=False)
        self.p('В настоящем отчёте применяют следующие термины с соответствующими определениями.')
        for term, meaning in TERMS[self.number]:
            self.p(f'{term} – {meaning}', align='left', indent=False)
        self.p('В настоящем отчёте применяют следующие сокращения и обозначения.')
        for term, meaning in ABBREVIATIONS[self.number]:
            self.p(f'{term} – {meaning}', align='left', indent=False)

    def fill_toc(self):
        anchor = self._toc_anchor
        section = self.doc.sections[0]
        width = section.page_width - section.left_margin - section.right_margin
        widths = (width - Cm(0.6), Cm(0.6))
        table = self.doc.add_table(rows=0, cols=2)
        table.autofit = False
        for col, size in zip(table.columns, widths):
            col.width = size
        margins = OxmlElement('w:tblCellMar')
        for side in ('top', 'bottom', 'left', 'right'):
            margin = OxmlElement('w:' + side)
            margin.set(qn('w:w'), '0')
            margin.set(qn('w:type'), 'dxa')
            margins.append(margin)
        table._tbl.tblPr.append(margins)
        anchor._p.addprevious(table._tbl)
        # Печатные точки видны и в просмотрщиках, которые игнорируют заполнители табуляции.
        try:
            font = ImageFont.truetype('times.ttf', 140)
        except OSError:
            font = ImageFont.truetype('LiberationSerif-Regular.ttf', 140)
        for index, (level, title) in enumerate(self.headings, 1):
            if title == 'СОДЕРЖАНИЕ':
                continue
            left, right = table.add_row().cells
            left.width, right.width = widths
            para, page = left.paragraphs[0], right.paragraphs[0]
            indent = Cm(0.5 * (level - 1))
            para.paragraph_format.left_indent = indent
            label = title.capitalize() if title.isupper() else title
            bookmark = f'Section_{index}'
            link = OxmlElement('w:hyperlink')
            link.set(qn('w:anchor'), bookmark)
            link.append(para.add_run(label)._r)
            para._p.append(link)
            line_width = (widths[0] - indent) / Pt(1)
            points = int((line_width * 10 - font.getlength(label) - 30) / font.getlength('.'))
            para.add_run('.' * max(0, points))
            page.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            # Результат поля остаётся обычным текстовым фрагментом для предпросмотра DOCX.
            begin = OxmlElement('w:fldChar')
            begin.set(qn('w:fldCharType'), 'begin')
            page.add_run()._r.append(begin)
            instruction = OxmlElement('w:instrText')
            instruction.set(qn('xml:space'), 'preserve')
            instruction.text = f' PAGEREF {bookmark} '
            page.add_run()._r.append(instruction)
            separate = OxmlElement('w:fldChar')
            separate.set(qn('w:fldCharType'), 'separate')
            page.add_run()._r.append(separate)
            page.add_run(str(self.toc_pages.get(title, 1)))
            end = OxmlElement('w:fldChar')
            end.set(qn('w:fldCharType'), 'end')
            page.add_run()._r.append(end)
        anchor._p.getparent().remove(anchor._p)

    def sources(self, items):
        self.source_count = len(items)
        cleaned = []
        for item in items:
            label = item[0] if isinstance(item, tuple) else item
            label = label.replace(' [Электронный ресурс]', '')
            label = label.split(' – Файл «материалы/')[0]
            if isinstance(item, tuple):
                cleaned.append((label, item[1]))
            else:
                cleaned.append(label)
        super().sources(cleaned)
        for par in self.doc.paragraphs[-len(items):]:
            par.paragraph_format.first_line_indent = Cm(1.25)
            par.alignment = WD_ALIGN_PARAGRAPH.LEFT
            if par._p.xpath('w:hyperlink') or 'дисциплине' in par.text or 'ОмГТУ, 2026' in par.text:
                par.add_run(' – Текст : электронный.')

    def save(self, path):
        self._abstract_stats.add_run(
            f'Отчёт {self.toc_pages.get("__pages__", 0)} с., {self.figure_no} рис., '
            f'{self.table_no} табл., {self.source_count} ист.'
        )
        for table in self.doc.tables:
            for index, row in enumerate(table.rows):
                for cell in row.cells:
                    for par in cell.paragraphs:
                        par.paragraph_format.keep_with_next = index < len(table.rows) - 1
                        par.alignment = WD_ALIGN_PARAGRAPH.CENTER if index == 0 else WD_ALIGN_PARAGRAPH.LEFT
        # Прямое форматирование исключает подстановку акцентного цвета и шрифта темой Word.
        for para in self.doc.element.body.xpath('.//w:p'):
            p = Paragraph(para, self.doc)
            heading = p.style.name.startswith('Heading')
            code = p.style.name == 'Listing Code'
            is_table = bool(para.xpath('ancestor::w:tbl'))
            for node in para.xpath('.//w:r'):
                run = Run(node, p)
                if not node.xpath('w:t'):
                    continue
                font = run.font
                font.name = 'Courier New' if code else 'Times New Roman'
                if code or is_table:
                    font.size = Pt(12)
                else:
                    font.size = Pt(max(12, font.size.pt if font.size else 14))
                font.color.rgb = RGBColor(0, 0, 0)
                run.italic = False
                run.bold = heading or run.text == 'ОТЧЁТ'
        self.fill_toc()
        props = self.doc.core_properties
        props.author = 'А. С. Соболев'
        props.title = f'Лабораторная работа № {self.number}. {self.theme}'
        props.subject = 'Основы web-технологий. Проект «Мера»'
        props.comments = ''
        self.doc.save(path)
