"""Оформление отчёта о лабораторной работе по инструкции АСОИУ, ред. 8.3."""

from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.text.run import Run
from docx.text.paragraph import Paragraph
from PIL import ImageFont

from build_reports import Report


ASSIGNMENTS = {
    1: (
        'Разработать структурные макеты всех страниц сайта до начала визуального дизайна и программной реализации.',
        ['определить состав страниц и состояния интерфейса по описанию темы 12',
         'разместить на каждой странице навигацию, формы и основные блоки',
         'подготовить варианты для телефона, планшета и компьютера',
         'показать переходы между страницами и сохранить прототипы в draw.io'],
        'Редактируемый файл с картой сайта, тремя вариантами каждой страницы и схемой состояний интерфейса.'
    ),
    2: (
        'На основании утверждённых прототипов разработать полноценный визуальный дизайн веб-сайта.',
        ['перенести структуру прототипов в Figma',
         'определить цвета и типографику, оформить кнопки, формы, карточки и меню',
         'подготовить макеты каждой страницы для трёх размеров экрана',
         'собрать повторяющиеся элементы в компоненты',
         'связать страницы интерактивными переходами в режиме Prototype'],
        'Макеты в Figma с общими стилями, компонентами и рабочими переходами между страницами.'
    ),
    3: (
        'Реализовать клиентскую часть сайта в соответствии с разработанным макетом Figma.',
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
        'Реализовать взаимодействие веб-приложения с базой данных и динамический вывод данных.',
        ['создать структуру базы данных для справочника', 'заполнить базу тестовыми данными',
         'подключить PHP-приложение к MySQL или PostgreSQL', 'получить данные посредством SQL-запросов',
         'передать результаты запросов в представление веб-страницы', 'отобразить данные согласно разработанному дизайну',
         'обработать отсутствие данных и ошибки подключения'],
        'Содержимое страниц формируется из базы данных и отражает внесённые в неё изменения. Приложение обрабатывает основные ошибки работы с базой.'
    ),
}

ABBREVIATIONS = {
    4: [('БД', 'база данных'), ('СУБД', 'система управления базами данных'),
        ('FastCGI', 'протокол передачи запросов веб-сервера обработчику'),
        ('HTTP', 'протокол обмена сообщениями между браузером и сервером'),
        ('PDO', 'интерфейс PHP для работы с базами данных'),
        ('PHP-FPM', 'диспетчер процессов PHP для обработки запросов FastCGI'),
        ('SAPI', 'интерфейс между PHP и средой исполнения'),
        ('SQL', 'язык запросов к реляционным базам данных')],
    5: [('БД', 'база данных'), ('СИ', 'Международная система единиц'),
        ('HTML', 'язык разметки веб-страниц'), ('HTTP', 'протокол передачи гипертекста'),
        ('PDO', 'интерфейс PHP для работы с базами данных'),
        ('SQL', 'язык запросов к реляционным базам данных')],
}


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
        # Шапка и подписи остаются частью шаблона, включая пустое поле для подписи.
        values = {
            'номер': str(self.number), 'дисциплина': 'Основы web-технологий',
            'тема': self.theme, 'ФИО в родительном падеже': 'Соболева Анатолия Сергеевича',
            'группа': 'ПИН-252т', 'код зачётки': 'ПИН-47-25', 'год': '2026',
            'код и направление': '09.03.04 Программная инженерия',
            'Должность и степень': 'Доцент, канд. техн. наук',
            'Преподаватель': 'Е. О. Викулов', 'Студент': 'А. С. Соболев',
        }
        signatures = self.doc.tables[0]
        paragraphs = self.doc.paragraphs
        for row in signatures.rows:
            for cell in row.cells:
                paragraphs.extend(cell.paragraphs)
        for p in paragraphs:
            for run in p.runs:
                run.text = run.text.replace('. Вариант {вариант}', '').format_map(values)
            p.paragraph_format.line_spacing = 1.3
        self.doc.paragraphs[3].paragraph_format.space_before = Pt(92)
        self.doc.paragraphs[-1].paragraph_format.space_before = Pt(125)
        for cell in signatures.rows[0].cells:
            cell.paragraphs[0].paragraph_format.space_before = Pt(109)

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
        p = self._heading(text, 1)
        p.paragraph_format.page_break_before = new_page
        return p

    def h2(self, text, new_page=False):
        p = self._heading(text, 2)
        p.paragraph_format.page_break_before = new_page
        if new_page:
            p.paragraph_format.space_before = Pt(0)
        return p

    def abstract(self, keywords, summary):
        self.h1('Задание')
        purpose, tasks, result = ASSIGNMENTS[self.number]
        self.p(f'Лабораторная работа № {self.number} «{self.theme}».')
        self.p('Цель работы – ' + purpose[0].lower() + purpose[1:])
        self.p('Задание по теме № 12 «Справочник единиц измерения»', keep=True)
        self.bullets([task[0].upper() + task[1:] + '.' for task in tasks])
        self.p('Ожидаемый результат – ' + result[0].lower() + result[1:])
        self.h1('Реферат')
        self._abstract_stats = self.p('')
        self._abstract_stats.paragraph_format.space_after = Pt(10)
        self.p(keywords.upper(), align='left', indent=False, after=10)
        for paragraph in summary:
            self.p(paragraph)

    def toc_placeholder(self):
        self.h1('Содержание')
        self._toc_anchor = self.doc.add_paragraph()
        # Вводные листы входят в счёт, но печатная нумерация начинается после содержания.
        section = self.doc.add_section(WD_SECTION.NEW_PAGE)
        section.different_first_page_header_footer = False
        section.footer.is_linked_to_previous = False
        footer = section.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        footer.paragraph_format.line_spacing = 1
        run = footer.add_run()
        run.font.name, run.font.size = 'Times New Roman', Pt(14)
        self._field(run, 'PAGE')
        if self.number in ABBREVIATIONS:
            self.h1('Перечень сокращений и обозначений', new_page=False)
            self.p('В настоящем отчёте применяют следующие сокращения и обозначения.')
            for term, meaning in ABBREVIATIONS[self.number]:
                self.p(f'{term} – {meaning}', align='left', indent=False)
        self.h1('Введение', new_page=self.number in ABBREVIATIONS)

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
            + (f'{self.table_no} табл., ' if self.table_no else '') + f'{self.source_count} ист.'
        )
        for table in self.doc.tables[1:]:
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
            is_table = bool(para.xpath('ancestor::w:tbl[preceding-sibling::w:tbl]'))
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
