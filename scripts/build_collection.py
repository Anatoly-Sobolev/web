"""Общий отчёт из пяти проверенных DOCX. Запуск после build_reports.py."""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import shutil

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.table import Table
from docx.text.paragraph import Paragraph
from pypdf import PdfReader

from build_reports import pdf_pages
from department_report import DepartmentReport
from report_content import REPORTS, THEMES

ROOT = Path(__file__).resolve().parents[1]
NAME = 'Соболев_ПИН-252т_Основы_web-технологий_ЛР1-5'
WIDTH = Cm(16.5)


def toc_line(doc, label, key, fields, indent=0):
    p = doc.add_paragraph()
    fmt = p.paragraph_format
    fmt.left_indent = Cm(indent)
    fmt.tab_stops.add_tab_stop(WIDTH, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    link = OxmlElement('w:hyperlink')
    link.set(qn('w:anchor'), key)
    link.append(p.add_run(label)._r)
    p._p.append(link)
    p.add_run('\t')
    run = p.add_run()
    DepartmentReport._field(run, f' PAGEREF {key} ')
    fields.append((key, run._r.find(qn('w:t'))))
    return p


def bookmark(p, key, index):
    start, end = OxmlElement('w:bookmarkStart'), OxmlElement('w:bookmarkEnd')
    start.set(qn('w:name'), key)
    for tag in (start, end):
        tag.set(qn('w:id'), str(index))
    p.runs[0]._r.addprevious(start)
    p._p.append(end)


def front():
    report = DepartmentReport('1–5', 'Справочник единиц измерения')
    doc = report.doc = Document(ROOT / 'scripts/collection.docx')
    report._setup()
    doc.sections[0].left_margin = Cm(3)
    title = doc.paragraphs
    title[4].runs[0].text = 'ПО ЛАБОРАТОРНЫМ РАБОТАМ № 1–5'
    title[6].runs[0].text = 'Тема № 12 «Справочник единиц измерения»'
    report.title_page()
    title[3].paragraph_format.space_before = Pt(72)
    title[-1].paragraph_format.space_before = Pt(100)
    for cell in doc.tables[0].rows[0].cells:
        cell.paragraphs[0].paragraph_format.space_before = Pt(90)
    doc.core_properties.author = 'А. С. Соболев'
    doc.core_properties.title = 'Основы web-технологий. Лабораторные работы № 1–5'
    doc.core_properties.subject = 'Справочник единиц измерения «Мера»'
    doc.core_properties.comments = ''
    report.h1('Содержание')
    fields = []
    for n, theme in THEMES.items():
        p = toc_line(doc, f'Лабораторная работа № {n}', f'Lab{n}', fields)
        p.paragraph_format.space_before = Pt(14)
        report.p(theme, align='left', indent=False)
    section = doc.add_section()
    section.different_first_page_header_footer = False
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1
    run = p.add_run()
    run.font.name, run.font.size = 'Times New Roman', Pt(14)
    report._field(run, 'PAGE')
    return doc, fields


def import_block(doc, source, element, n):
    # Переносим исходные PNG и ссылки, сохраняя обрезку снимков в Word.
    block = deepcopy(element)
    for node in block.xpath('.//w:bookmarkStart|.//w:bookmarkEnd'):
        node.getparent().remove(node)
    for link in block.xpath('.//w:hyperlink[@r:id]'):
        rid = link.get(qn('r:id'))
        rel = source.part.rels[rid]
        link.set(qn('r:id'), doc.part.relate_to(rel.target_ref, rel.reltype, is_external=True))
    for image in block.xpath('.//a:blip'):
        part = source.part.related_parts[image.get(qn('r:embed'))]
        rid, _ = doc.part.get_or_add_image(BytesIO(part.blob))
        image.set(qn('r:embed'), rid)
    for tag in block.xpath('.//wp:docPr'):
        tag.set('id', str(n * 1000 + int(tag.get('id'))))
    for ext in block.xpath('.//wp:extent|.//a:xfrm/a:ext'):
        width = int(ext.get('cx'))
        if width > WIDTH:
            ext.set('cy', str(round(int(ext.get('cy')) * WIDTH / width)))
            ext.set('cx', str(WIDTH))
    doc.element.body.insert(-1, block)
    if block.tag == qn('w:tbl'):
        table = Table(block, doc)
        for col in table.columns:
            col.width = round(col.width * 16.5 / 17.5)
            for cell in col.cells:
                cell.width = col.width
    else:
        return Paragraph(block, doc)


def append_lab(doc, fields, n, source):
    title = doc.add_paragraph(f'ЛАБОРАТОРНАЯ РАБОТА № {n}', style='Heading 1')
    title.paragraph_format.page_break_before = n > 1
    title.paragraph_format.space_after = Pt(4)
    bookmark(title, f'Lab{n}', n + 1)
    theme = doc.add_paragraph(THEMES[n])
    theme.alignment = WD_ALIGN_PARAGRAPH.CENTER
    theme.runs[0].bold = True
    theme.paragraph_format.space_after = Pt(12)
    heads = [(p.text, p.style.name) for p in source.paragraphs if p.style.name.startswith('Heading')]
    keys = {label: f'Lab{n}_S{i}' for i, (label, _) in enumerate(heads)}
    body = list(source.element.body)
    first = next(p for p in source.paragraphs if p.text == 'ЗАДАНИЕ')
    toc = source.tables[1]._tbl
    stats, headings = None, []
    for i, el in enumerate(body[body.index(first._p):-1]):
        # Номер и тема уже вынесены в заголовок, колонтитул у сборника общий.
        if el.xpath('./w:pPr/w:sectPr') or (el.tag == qn('w:p') and
                Paragraph(el, source).text == f'Лабораторная работа № {n} «{THEMES[n]}».'):
            continue
        if el is toc:
            for label, style in heads:
                if label != 'СОДЕРЖАНИЕ':
                    toc_line(doc, label.capitalize() if label.isupper() else label,
                             keys[label], fields, 0.5 if style == 'Heading 2' else 0)
            continue
        p = import_block(doc, source, el, n)
        if p is None:
            continue
        if p.text.startswith('Отчёт ') and ' рис.' in p.text:
            stats = p.runs[-1]
        if p.text not in keys:
            continue
        label = p.text
        if label == 'ЗАДАНИЕ':
            p.paragraph_format.page_break_before = False
        elif label == 'СОДЕРЖАНИЕ':
            p.runs[0].text = f'СОДЕРЖАНИЕ ЛАБОРАТОРНОЙ РАБОТЫ № {n}'
        elif p.style.name == 'Heading 1':
            p.paragraph_format.page_break_before = True
        bookmark(p, keys[label], n * 1000 + i)
        headings.append((keys[label], ' '.join(p.text.split())))
    if stats is None:
        raise ValueError(f'В ЛР № {n} не найден реферат')
    return stats, headings


def verify_links(pdf, lines):
    reader = PdfReader(pdf)
    pages = {p.indirect_reference.idnum: i for i, p in enumerate(reader.pages, 1)}
    for i, page in enumerate(reader.pages, 1):
        if i > 2 and not lines[i-1].startswith(f'{i} '):
            raise ValueError(f'Проверьте колонтитул на странице {i}')
        if 'СОДЕРЖАНИЕ' not in lines[i-1]:
            continue
        expected = [int(x) for x in re.findall(r'\.{3,}\s*(\d+)', lines[i-1])]
        # LibreOffice создаёт отдельные ссылки на заголовок и поле номера страницы.
        links = set()
        for ref in page.annotations or []:
            a = ref.get_object()
            if '/Dest' in a:
                links.add((round(float(a['/Rect'][1])), pages[a['/Dest'][0].idnum]))
        if not expected or [n for _, n in sorted(links, reverse=True)] != expected:
            raise ValueError(f'Проверьте переходы в содержании на странице {i}')


def build():
    doc, fields = front()
    labs = [append_lab(doc, fields, int(n), Document(ROOT / filename))
            for n, (_, filename) in REPORTS.items()]
    with TemporaryDirectory() as work:
        path = Path(work) / (NAME + '.docx')
        for _ in range(3):
            doc.save(path)
            pdf, pages = pdf_pages(str(path), work)
            lines = [' '.join(page.split()) for page in pages]
            starts = [next(i for i, s in enumerate(lines, 1)
                           if f'ЛАБОРАТОРНАЯ РАБОТА № {n}' in s) for n in THEMES]
            if starts[0] != 3:
                raise ValueError('Проверьте титул и общее содержание')
            numbers = {}
            changed = False
            for n, start, end, (run, headings) in zip(THEMES, starts, starts[1:] + [len(lines)+1], labs):
                numbers[f'Lab{n}'] = start
                updated = re.sub(r'Отчёт \d+ с\.', f'Отчёт {end-start} с.', run.text)
                changed |= updated != run.text
                run.text = updated
                cursor = start
                for key, label in headings:
                    cursor = next(i for i in range(cursor, end) if label in lines[i-1])
                    numbers[key] = cursor
            for key, tag in fields:
                changed |= tag.text != str(numbers[key])
                tag.text = str(numbers[key])
            if not changed:
                break
        else:
            raise RuntimeError('Пагинация не стабилизировалась')
        verify_links(pdf, lines)
        print(f'{len(lines)} с., начало работ {starts}, проверено переходов {len(fields)}')
        for file in (path, Path(pdf)):
            shutil.copyfile(file, ROOT / 'docs' / file.name)


if __name__ == '__main__':
    build()
