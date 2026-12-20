<?php

declare(strict_types=1);

require dirname(__DIR__) . '/src/bootstrap.php';

$repository = repository($config);
// Параметр id в ссылке — строковый код (metre), а числовой ключ таблицы остаётся внутри БД.
$slug = (string) ($_GET['id'] ?? '');

// Сначала ищем выбранную единицу. Если она есть, запрашиваем её категорию для списка формул.
try {
    $unit = $slug === '' ? null : $repository->findUnit($slug);
    $related = $unit ? $repository->search(categorySlug: $unit['category_slug']) : [];
} catch (PDOException $error) {
    render_database_error($error, $config);
}

// База ответила, но записи нет. Возвращаем 404 и завершаем страницу до вывода карточки.
if ($unit === null) {
    http_response_code(404);
    render('layout-start', ['title' => 'Единица не найдена', 'active' => 'catalog']);
    ?>
    <a class="back-link" href="/catalog.php">← Назад к каталогу</a>
    <div class="empty-state empty-state--page">
      <p class="empty-state__title">Единица не найдена</p>
      <p>Проверьте ссылку или выберите единицу в каталоге.</p>
      <a class="button button--secondary" href="/catalog.php">Перейти в каталог</a>
    </div>
    <?php
    render('layout-end');
    exit;
}

// Отбираем базовую единицу и соседей. Саму единицу в списке сравнений не повторяем.
$base = null;
$others = [];
foreach ($related as $item) {
    if ($item['is_base']) {
        $base = $item;
    }
    if ($item['slug'] !== $unit['slug']) {
        $others[] = $item;
    }
}
// Ссылка на конвертер ведёт к базовой единице. Для неё самой берём первого соседа,
// а если в категории всего одна запись, оставляем обе стороны одинаковыми.
$target = $base && !$unit['is_base'] ? $base : ($others[0] ?? $unit);

render('layout-start', ['title' => $unit['name'], 'active' => 'catalog']);
?>
    <a class="back-link" href="/catalog.php">← Назад к каталогу</a>

    <article class="detail-card">
      <div class="detail-card__title">
        <h1><?= e($unit['name']) ?></h1>
        <div class="badges">
          <span class="badge">Обозначение: <?= e($unit['symbol']) ?></span>
          <a class="badge badge--accent" href="/catalog.php?category=<?= e($unit['category_slug']) ?>">Категория: <?= e($unit['category_name']) ?></a>
        </div>
      </div>
      <section>
        <h2>Описание</h2>
        <p><?= e($unit['description'] !== '' ? $unit['description'] : 'Описание пока не добавлено.') ?></p>
      </section>
      <section>
        <h2>Характеристики</h2>
        <dl class="facts">
          <div><dt>Международное обозначение</dt><dd><?= e($unit['symbol_intl'] . ' (' . $unit['name_en'] . ')') ?></dd></div>
          <div><dt>Размерность</dt><dd><?= e($unit['dimension']) ?></dd></div>
          <div><dt>Пересчёт в базовую единицу СИ</dt><dd><?= e($base === null ? 'Базовая единица не задана' : ($base['slug'] === $unit['slug'] ? 'Базовая единица категории' : relation_text($unit, $base))) ?></dd></div>
        </dl>
      </section>
      <section class="relations">
        <h2 class="relations__title">Соотношение с другими единицами</h2>
        <?php if ($others): ?>
          <ul class="relations__list">
            <?php foreach ($others as $other): ?>
              <li><?= e(relation_text($unit, $other)) ?></li>
            <?php endforeach; ?>
          </ul>
        <?php else: ?>
          <p>В категории пока нет других единиц.</p>
        <?php endif; ?>
      </section>
      <a class="button button--secondary" href="/?value=1&amp;from=<?= e($unit['slug']) ?>&amp;to=<?= e($target['slug']) ?>">Открыть в конвертере</a>
    </article>
<?php render('layout-end'); ?>
