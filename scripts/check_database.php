<?php
// Проверка учебной БД без сброса: тестовая запись удаляется в finally.
// Запуск с php.ini проекта и расширениями pdo_pgsql, mbstring.
declare(strict_types=1);
if (PHP_SAPI !== 'cli') { exit(1); }
require dirname(__DIR__) . '/app/src/bootstrap.php';
$pdo = Database::connect($config['db']);
$repository = new UnitRepository($pdo);
$checks = [];
$check = static function (string $name, bool $condition) use (&$checks): void {
    $checks[] = ['name' => $name, 'ok' => $condition];
    if (!$condition) {
        throw new RuntimeException($name);
    }
};
$check('12 categories', count($repository->categoriesWithCounts()) === 12);
$check('140 initial units', count($repository->search()) === 140);
$check('20 length units', count($repository->search(categorySlug: 'length')) === 20);
$check('atomic mass precision', $repository->findUnit('atomic-mass-unit')['factor'] === 1.66053906892e-27);
$check('literal wildcard search', $repository->search('%') === []);
$check('parameterized search', $repository->search("' OR 1=1 --") === []);
$check('Cyrillic case-insensitive search', count($repository->search('МЕТР', 'length')) === 7);

// Эта запись должна быть видна отдельному HTTP-запросу. Создаём её вне транзакции
// с уникальным кодом, а после проверки убираем в finally, даже если тест упал.
$slug = 'review-' . bin2hex(random_bytes(6));
$insert = $pdo->prepare('INSERT INTO units
        (category_id, slug, name, name_en, symbol, symbol_intl, factor)
        SELECT category_id, :slug, :name, :name_en, :symbol, :symbol_intl, 2
        FROM units WHERE slug = :source');
$insert->execute(['slug' => $slug, 'name' => 'Проверочная единица', 'name_en' => 'Review unit',
    'symbol' => 'пров.', 'symbol_intl' => 'test', 'source' => 'metre']);
try {
    $origin = getenv('MERA_TEST_URL') ?: 'http://127.0.0.1:8080';
    $page = file_get_contents($origin . '/unit.php?id=' . $slug);
    $check('committed SQL insert appears in HTTP page', str_contains($page, 'Проверочная единица'));
    $check('new unit is returned by repository', $repository->findUnit($slug) !== null);
} finally {
    $delete = $pdo->prepare('DELETE FROM units WHERE slug = :slug');
    $delete->execute(['slug' => $slug]);
}
$check('test record removed', $repository->findUnit($slug) === null);
$check('initial count restored', count($repository->search()) === 140);
// Пустая база проверяется внутри транзакции; изменения не видны другим подключениям.
$pdo->beginTransaction();
try {
    $pdo->exec('DELETE FROM units');
    $check('empty unit collection', $repository->search() === []);
    $counts = array_column($repository->categoriesWithCounts(), 'unit_count');
    $check('categories remain visible with zero units', count($counts) === 12 && array_sum($counts) === 0);
    $pdo->exec('DELETE FROM categories');
    $check('empty categories', $repository->categoriesWithCounts() === []);
} finally {
    $pdo->rollBack();
}
echo json_encode($checks, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT), PHP_EOL;
