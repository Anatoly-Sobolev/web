// Проверка запущенного проекта. Требуется Playwright и его браузер Firefox.
// Запуск: node scripts/check_site.cjs; JSON-протокол — .local/review/checks.json.
const { firefox, chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const output = path.resolve(process.env.MERA_CHECK_DIR || '.local/review');
fs.mkdirSync(output, { recursive: true });
const checks = [];
async function check(name, fn) {
  try { const detail = await fn(); checks.push({ name, ok: true, detail }); }
  catch (error) { checks.push({ name, ok: false, error: error.message }); }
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
      for (const server of ['static', 'php']) {
        const base = server === 'static' ? 'http://static.mera.localhost:8080/' : 'http://mera.localhost:8080/';
        const home = server === 'static' ? 'index.html' : '';
        const catalog = server === 'static' ? 'catalog.html' : 'catalog.php';
        const unit = server === 'static' ? 'unit.html' : 'unit.php';
        for (const [value, from, to, expected] of [
          ['100','celsius','fahrenheit','212'], ['-40','fahrenheit','celsius','−40'],
          ['0','kelvin','celsius','273,15'], ['1','mile','kilometre','1,609344'],
          ['2,5','hour','minute','150']
        ]) await check(`${name} ${server} ${value} ${from} → ${to}`, async () => {
          await page.goto(base + home + '?' + new URLSearchParams({value,from,to}));
          const text = await page.locator('[data-result-value]').innerText();
          assert.ok(text.replaceAll('-', '−').includes(expected), text);
          assert.ok(await page.locator('[data-result]').isVisible());
          return text;
        });
        for (const value of ['abc', '', '-300', '1e999', '1e308']) await check(`${name} ${server} invalid ${value || 'empty'}`, async () => {
          await page.goto(base + home + '?' + new URLSearchParams({value,from:'celsius',to:'fahrenheit'}));
          await page.locator('[data-converter] button[type=submit]').click();
          assert.ok(await page.locator('[data-error]').isVisible());
          assert.ok(!(await page.locator('[data-result]').isVisible()));
          return page.locator('[data-error]').innerText();
        });
        for (const [q, category, count] of [['метр','length',7], ['FT','',5], ['гигаметр','',0], ['%','',0]]) {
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
        for (const width of [1440,768,360]) for (const route of [home, catalog+'?q=метр&category=length',unit+'?id=fahrenheit']) {
          await check(`${name} ${server} width ${width} ${route || 'home'}`, async () => {
            await page.setViewportSize({width,height:1000});
            assert.equal((await page.goto(base+route)).status(),200);
            const dimensions = await page.evaluate(() => ({viewport:innerWidth,body:document.documentElement.scrollWidth}));
            assert.ok(dimensions.body <= dimensions.viewport, JSON.stringify(dimensions));
            assert.equal(await page.locator('h1:visible').count(),1);
            return dimensions;
          });
        }
        await check(`${name} ${server} mobile picker and menu`,async () => {
          await page.goto(base+home);
          const menu = page.locator('.menu-button');
          await menu.click(); assert.equal(await menu.getAttribute('aria-expanded'),'true');
          await menu.click(); assert.equal(await menu.getAttribute('aria-expanded'),'false');
          const trigger = page.locator('.unit-trigger').first();
          await trigger.click();
          assert.ok(await page.locator('dialog[open]').isVisible());
          await page.locator('dialog input[type=search]').fill('километр');
          await page.locator('dialog .unit-sheet__option').first().click();
          assert.equal(await page.locator('select[name=from]').inputValue(),'kilometre');
          await page.locator('dialog[open]').waitFor({state:'detached'});
        });
      }
      await check(`${name} JavaScript errors`,async () => assert.deepEqual(errors,[]));
      await context.close();
      const nojs = await browser.newContext({javaScriptEnabled:false});
      const fallback = await nojs.newPage();
      await check(`${name} PHP without JavaScript`, async () => {
        await fallback.goto('http://mera.localhost:8080/?value=100&from=celsius&to=fahrenheit');
        assert.ok((await fallback.locator('[data-result-value]').innerText()).includes('212'));
        await fallback.goto('http://mera.localhost:8080/?value=1e999&from=celsius&to=fahrenheit');
        assert.ok(await fallback.locator('[data-error]').isVisible());
      });
      await nojs.close();
    } finally { await browser.close(); }
  }
  fs.writeFileSync(path.join(output,'checks.json'), JSON.stringify(checks,null,2));
  console.log(JSON.stringify({passed:checks.filter(x=>x.ok).length,failed:checks.filter(x=>!x.ok)},null,2));
  if(checks.some(x=>!x.ok)) process.exitCode=1;
})().catch(error => {console.error(error);process.exitCode=1;});
