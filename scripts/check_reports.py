"""Проверка иллюстраций после экспорта отчётов в PDF из LibreOffice."""
import re
from pathlib import Path

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
# LibreOffice задаёт размер полного изображения матрицей cm перед оператором Do.
# При обрезке в Word видимая область и число пикселей уменьшаются пропорционально.
IMAGE = re.compile(
    rb'([\d.]+)\s+0\s+0\s+([\d.]+)\s+[-\d.]+\s+[-\d.]+\s+cm\s+(/Im\d+)\s+Do\b'
)


def check_report(path):
    reader = PdfReader(path)
    densities = []
    for n, page in enumerate(reader.pages, 1):
        text = page.extract_text()
        captions = re.findall(r'Рисунок (\d+) –', text)
        images = IMAGE.findall(page.get_contents().get_data())
        if len(images) != len(captions):
            raise ValueError(f'{path.name}, с. {n}: {len(images)} изображений, {len(captions)} подписей')
        for caption, (width, height, key) in zip(captions, images):
            label = f'{path.name}, с. {n}, рисунок {caption}'
            if int(caption) != len(densities) + 1:
                raise ValueError(f'{label}: нарушена нумерация')
            before = text.partition(f'Рисунок {caption} –')[0]
            if not re.search(rf'рисунок\s+{caption}\)', before):
                raise ValueError(f'{label}: нет ссылки перед иллюстрацией')
            image = page['/Resources']['/XObject'][key.decode()]
            density = min(image['/Width'] * 72 / float(width), image['/Height'] * 72 / float(height))
            densities.append(round(density))
            if image.get('/Filter') != '/FlateDecode' or round(density) < 250:
                raise ValueError(f'{label}: {density:.1f} ppi, сжатие {image.get("/Filter")}')
    count = len(reader.pages)
    if not densities or f'Отчёт {count} с., {len(densities)} рис.' not in reader.pages[2].extract_text():
        raise ValueError(f'{path.name}: проверьте число страниц и рисунков в реферате')
    print(f'{path.name}: {count} с., {len(densities)} рис., минимум {min(densities)} ppi')


if __name__ == '__main__':
    files = sorted((ROOT / 'Отчёты').glob('*.pdf'))
    if [f.name[:3] for f in files] != [f'ЛР{i}' for i in range(1, 6)]:
        raise ValueError('В папке «Отчёты» ожидается по одному PDF каждой из пяти работ.')
    for file in files:
        check_report(file)
