// Проверка запущенного проекта. Требуется Playwright и его браузер Firefox.
// Запуск: node scripts/check_site.cjs; JSON-протокол — .local/review/checks.json.
const { firefox, chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const output = path.resolve(process.env.MERA_CHECK_DIR || '.local/review');
fs.mkdirSync(output, { recursive: true });
const checks = [];
// Запоминаем результат каждого шага. Даже при ошибке продолжаем прогон,
// чтобы в checks.json попали все неудачные сценарии.
async function check(name, fn) {
  try { const detail = await fn(); checks.push({ name, ok: true, detail }); }
  catch (error) { checks.push({ name, ok: false, error: error.message }); }
}

// Одни и те же примеры для статической страницы и PHP с JavaScript и без него.
async function checkConverter(page, url, label) {
  for (const [value, from, to, expected] of [
    ['100', 'celsius', 'fahrenheit', '212 °F'],
    ['-40', 'fahrenheit', 'celsius', '-40 °C'],
    ['0', 'kelvin', 'celsius', '-273,15 °C'],
    ['32', 'fahrenheit', 'celsius', '0 °C'],
    ['-459.67', 'fahrenheit', 'kelvin', '0 К'],
    ['1e-14', 'celsius', 'celsius', '1 × 10⁻¹⁴ °C'],
    ['1', 'mile', 'kilometre', '1,609344 км'],
    ['2,5', 'hour', 'minute', '150 мин'],
    ['1', 'atomic-mass-unit', 'kilogram', '1,660539 × 10⁻²⁷ кг'],
  ]) await check(`${label} ${value} ${from} → ${to}`, async () => {
    await page.goto(url + '?' + new URLSearchParams({value, from, to}));
    assert.ok(await page.locator('[data-result]').isVisible());
    const text = await page.locator('[data-result-value]').innerText();
    assert.equal(text.split(' = ')[1].replace('−', '-'), expected);
    return text;
  });

  for (const [value, from, to, reason] of [
    ['abc', 'celsius', 'fahrenheit', 'конечное число'],
    ['', 'celsius', 'fahrenheit', 'Введите значение'],
    ['-300', 'celsius', 'fahrenheit', 'абсолютного нуля'],
    ['-459.68', 'fahrenheit', 'kelvin', 'абсолютного нуля'],
    ['-1e-14', 'kelvin', 'celsius', 'абсолютного нуля'],
    ['1e999', 'celsius', 'fahrenheit', 'конечное число'],
    ['1e308', 'celsius', 'fahrenheit', 'слишком велик'],
    ['1', 'metre', 'second', 'одной категории'],
    ['1', 'unknown', 'metre', 'неизвестная единица'],
  ]) await check(`${label} invalid ${value || 'empty'} ${from} → ${to}`, async () => {
    await page.goto(url + '?' + new URLSearchParams({value, from, to}));
    const error = page.locator('[data-error]');
    assert.ok(await error.isVisible());
    assert.ok((await error.innerText()).includes(reason));
    assert.ok(await page.locator('[data-result]').isHidden());
    return error.innerText();
  });
}

(async () => {
  for (const [name, engine, options] of [
    ['Firefox', firefox, {}],
    ...(process.env.MERA_CHROMIUM ? [['Chromium', chromium, {executablePath: process.env.MERA_CHROMIUM}]] : [])
  ]) {
    const browser = await engine.launch({ headless: true, ...options });
    try {
      console.log(name, browser.version());
      const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
      const page = await context.newPage();
      page.setDefaultTimeout(5000);
      if (name === 'Firefox' && process.env.MERA_CAPTURE_STATUS) {
        const status = await page.goto('http://mera.localhost:8080/status.php');
        assert.equal(status.status(), 200);
        await page.getByText('fpm-fcgi', {exact:true}).waitFor();
        await page.getByText('установлено', {exact:true}).waitFor();
        const totals = await page.locator('tbody tr td:nth-child(2)').allTextContents();
        assert.equal(totals.length, 12);
        assert.equal(totals.reduce((sum, n) => sum + Number(n), 0), 140);
        await page.screenshot({path:path.join(output, 'status.png'), fullPage:true});
        await page.locator('section.detail-card section').last().screenshot({path:path.join(output, 'query.png')});
      }
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      // Меняются адрес и расширение страниц. Проверки одинаковые для обеих версий.
      for (const server of ['static', 'php']) {
        const base = server === 'static' ? 'http://static.mera.localhost:8080/' : 'http://mera.localhost:8080/';
        const home = server === 'static' ? 'index.html' : '';
        const catalog = server === 'static' ? 'catalog.html' : 'catalog.php';
        const unit = server === 'static' ? 'unit.html' : 'unit.php';
        await page.setViewportSize({width: 1440, height: 1000});
        await checkConverter(page, base + home, `${name} ${server}`);
        await check(`${name} ${server} live conversion and link`, async () => {
          await page.goto(base + home + '?value=100&from=celsius&to=fahrenheit');
          const input = page.locator('input[name=value]');
          await input.fill('42');
          const result = page.locator('[data-result-value]');
          assert.equal(await result.innerText(), '42 °C = 107,6 °F');
          await input.fill('abc');
          assert.ok(await page.locator('[data-result]').isHidden());
          await input.fill('0');
          await page.selectOption('select[name=to]', 'kelvin');
          assert.equal(await result.innerText(), '0 °C = 273,15 К');
          await page.reload();
          assert.equal(await result.innerText(), '0 °C = 273,15 К');
          await page.selectOption('select[name=from]', 'hour');
          assert.equal(await page.locator('select[name=to]').inputValue(), 'second');
          assert.equal(await result.innerText(), '0 ч = 0 с');
        });
        for (const [q, category, count] of [['метр','length',7], ['FT','',5], ['км','',6], ['метр metre','',0], ['','unknown',140], ['гигаметр','',0], ['%','',0]]) {
          await check(`${name} ${server} search ${q}`, async () => {
            await page.goto(base + catalog + '?' + new URLSearchParams({ q, category }));
            const actual = await page.locator('.unit-table tbody tr:visible').count();
            assert.equal(actual, count);
            return {count:actual};
          });
        }
        await check(`${name} ${server} missing unit`, async () => {
          const response = await page.goto(base + unit + '?id=gigametre');
          assert.ok((await page.locator('main').innerText()).includes('Единица не найдена'));
          if (server === 'php') assert.equal(response.status(),404);
        });
        for (const width of [1440,768,320,360]) for (const route of [home, catalog+'?q=метр&category=length',unit+'?id=fahrenheit']) {
          await check(`${name} ${server} width ${width} ${route || 'home'}`, async () => {
            await page.setViewportSize({width,height:1000});
            // При повторном открытии Firefox может получить 304 и показать страницу из кэша.
            const response = await page.goto(base + route);
            assert.ok([200, 304].includes(response.status()), `${response.status()} ${response.url()}`);
            const dimensions = await page.evaluate(() => ({viewport:innerWidth,body:document.documentElement.scrollWidth}));
            assert.ok(dimensions.body <= dimensions.viewport, JSON.stringify(dimensions));
            assert.equal(await page.locator('h1:visible').count(),1);
            return dimensions;
          });
        }
        await check(`${name} ${server} long query on mobile`, async () => {
          await page.goto(base + catalog + '?q=' + 'Я'.repeat(100));
          assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
          assert.ok(await page.locator('.empty-state').isVisible());
        });
        await check(`${name} ${server} mobile picker and menu`,async () => {
          await page.goto(base+home);
          const menu = page.locator('.menu-button');
          await menu.click(); assert.equal(await menu.getAttribute('aria-expanded'),'true');
          await menu.press('Escape');
          assert.equal(await menu.getAttribute('aria-expanded'),'false');
          const trigger = page.locator('.unit-trigger').first();
          await trigger.click();
          assert.ok(await page.locator('dialog[open]').isVisible());
          await page.locator('dialog input[type=search]').fill('километр');
          await page.locator('dialog .unit-sheet__option').first().click();
          assert.equal(await page.locator('select[name=from]').inputValue(),'kilometre');
          await page.locator('dialog[open]').waitFor({state:'detached'});
          assert.ok(await trigger.evaluate(el => el === document.activeElement));
          assert.equal(await trigger.locator('.unit-trigger__name').innerText(), 'Километр');
          await trigger.click();
          await page.locator('dialog input').fill('нетсовпадений');
          await page.keyboard.press('Escape');
          await page.locator('dialog[open]').waitFor({state:'detached'});
          assert.equal(await page.locator('select[name=from]').inputValue(), 'kilometre');
        });
      }
      await check(`${name} JavaScript errors`,async () => assert.deepEqual(errors,[]));
      await context.close();
      // Без JavaScript проверяем именно результат PHP, который браузер обычно пересчитывает при загрузке.
      const nojs = await browser.newContext({javaScriptEnabled:false});
      const fallback = await nojs.newPage();
      await checkConverter(fallback, 'http://mera.localhost:8080/', `${name} PHP without JavaScript`);
      await nojs.close();
    } finally { await browser.close(); }
  }
  fs.writeFileSync(path.join(output,'checks.json'), JSON.stringify(checks,null,2));
  console.log(JSON.stringify({passed:checks.filter(x=>x.ok).length,failed:checks.filter(x=>!x.ok)},null,2));
  if(checks.some(x=>!x.ok)) process.exitCode=1;
})().catch(error => {console.error(error);process.exitCode=1;});
