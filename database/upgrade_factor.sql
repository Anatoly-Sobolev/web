-- Для существующего тома: сохраняем исходную точность атомной единицы массы.
BEGIN;
ALTER TABLE units ALTER COLUMN factor TYPE NUMERIC(70,42);
UPDATE units SET factor = 1.66053906892e-27
WHERE slug = 'atomic-mass-unit' AND factor = 1.66054e-27;
COMMIT;
