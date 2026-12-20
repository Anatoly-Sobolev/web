/* Мера — клиентская логика.
   Статическая версия (site/) получает данные из js/units-data.js (window.MERA_DATA).
   PHP-версия (app/) выводит разметку из БД, а этот файл добавляет меню и мгновенный
   пересчёт по коэффициентам из data-атрибутов <option>. */
(function () {
  'use strict';

  // Начните чтение с вызовов init… в конце файла. Каждый ищет свой блок на странице.
  // Главная использует initConverter, каталог — initCatalog, карточка — initUnitPage.
  // Статический справочник загружается перед этим файлом.
  const data = window.MERA_DATA;

  // Числа: русский формат вывода и проверка ввода.

  function formatNumber(value) {
    if (!Number.isFinite(value)) return '—';
    const abs = Math.abs(value);
    if (abs !== 0 && (abs < 1e-6 || abs >= 1e15)) {
      const [mantissa, exponent] = value.toExponential(6).split('e');
      const formatted = Number(mantissa).toLocaleString('ru-RU', { maximumFractionDigits: 6 });
      return formatted + ' × 10' + toSuperscript(Number(exponent));
    }
    return Number(value.toPrecision(12)).toLocaleString('ru-RU', { maximumFractionDigits: 10 });
  }

  function toSuperscript(number) {
    const digits = { '-': '⁻', 0: '⁰', 1: '¹', 2: '²', 3: '³', 4: '⁴', 5: '⁵', 6: '⁶', 7: '⁷', 8: '⁸', 9: '⁹' };
    return Array.from(String(number), digit => digits[digit]).join('');
  }

  function parseNumber(text) {
    const normalized = text.replace(/\s/g, '').replace(',', '.').replace('−', '-');
    if (!/^[-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?$/i.test(normalized)) return NaN;
    return parseFloat(normalized);
  }

  // Подписи к спискам: «1 единица», «2 единицы», «5 единиц».
  function unitCount(count) {
    const lastDigit = count % 10;
    const lastTwo = count % 100;
    if (lastDigit === 1 && lastTwo !== 11) return count + ' единица';
    if (lastDigit >= 2 && lastDigit <= 4 && (lastTwo < 12 || lastTwo > 14)) return count + ' единицы';
    return count + ' единиц';
  }

  function normalizeText(text) {
    return text.toLowerCase().replace(/ё/g, 'е').trim();
  }

  // Пересчёт через базовую единицу: для температур учитываем сдвиг шкалы.
  function convert(value, from, to) {
    const scaled = value * (from.factor / to.factor);
    const shift = (from.offset - to.offset) / to.factor;
    const result = scaled + shift;
    // Учитываем погрешность вычитания при 32 °F и −459,67 °F.
    const tolerance = 4 * Number.EPSILON * Math.abs(shift);
    return Math.abs(result) <= tolerance ? 0 : result;
  }

  // Формула пересчёта для конвертера и карточки единицы.
  function relationText(from, to) {
    const k = from.factor / to.factor;
    const b = (from.offset - to.offset) / to.factor;
    if (Math.abs(b) < 1e-12) {
      return '1 ' + from.symbol + ' = ' + formatNumber(k) + ' ' + to.symbol;
    }
    let text = 'T(' + to.symbol + ') = T(' + from.symbol + ')';
    if (Math.abs(k - 1) > 1e-12) text += ' × ' + formatNumber(k);
    text += (b < 0 ? ' − ' : ' + ') + formatNumber(Math.abs(b));
    return text;
  }

  // Создание элементов для карточек, таблицы и мобильного выбора.
  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function icon(name, className) {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('class', 'icon' + (className ? ' ' + className : ''));
    svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS(ns, 'use');
    use.setAttribute('href', 'img/icons.svg#' + name);
    svg.appendChild(use);
    return svg;
  }

  // Поиск в справочнике по внутреннему имени.
  function findCategory(slug) {
    return data.categories.find(category => category.slug === slug);
  }

  function findUnit(slug) {
    return data.units.find(unit => unit.slug === slug);
  }

  function unitsOf(categorySlug) {
    return data.units.filter(unit => unit.category === categorySlug);
  }

  // Чтение и сохранение параметров ссылки без перезагрузки страницы.
  function params() {
    return new URLSearchParams(window.location.search);
  }

  function saveParams(values) {
    const url = new URL(window.location.href);
    for (const [key, value] of Object.entries(values)) {
      if (value === null) url.searchParams.delete(key);
      else url.searchParams.set(key, value);
    }
    // Обновляем ссылку без запроса к серверу. После перезагрузки параметры вернут выбранные значения.
    window.history.replaceState(null, '', url);
  }

  // Мобильное меню: кнопка открывает список ссылок и меняет свою подпись.
  function initMenu() {
    const button = document.querySelector('.menu-button');
    const nav = document.getElementById('main-nav');
    if (!button || !nav) return;
    function setOpen(open) {
      button.setAttribute('aria-expanded', String(open));
      button.setAttribute('aria-label', open ? 'Закрыть меню' : 'Открыть меню');
      nav.classList.toggle('is-open', open);
    }
    button.addEventListener('click', () => setOpen(button.getAttribute('aria-expanded') !== 'true'));
    button.closest('header').addEventListener('keydown', event => {
      if (event.key === 'Escape' && button.getAttribute('aria-expanded') === 'true') {
        setOpen(false);
        button.focus();
      }
    });
    nav.addEventListener('click', event => {
      if (event.target.tagName === 'A') setOpen(false);
    });
  }

  // Заполняем оба списка конвертера. В PHP-версии варианты уже есть в HTML.
  function fillUnitSelects(from, to) {
    if (!data) return;
    for (const category of data.categories) {
      const group = el('optgroup');
      group.label = category.name;
      group.dataset.category = category.slug;
      for (const unit of unitsOf(category.slug)) {
        const option = el('option', '', unit.name + ' (' + unit.symbol + ')');
        option.value = unit.slug;
        const { factor, offset, symbol, name } = unit;
        Object.assign(option.dataset, {
          factor, offset, symbol, name, category: unit.category,
          search: unit.name_en + ' ' + unit.symbol_intl
        });
        group.append(option);
      }
      from.append(group);
      to.append(group.cloneNode(true));
    }
  }

  // Читаем коэффициенты из выбранного варианта формы.
  // У обеих версий одинаковые data-атрибуты. После заполнения списков расчёту
  // уже не важно, взяты коэффициенты из файла или из базы.
  function optionUnit(option) {
    return {
      factor: parseFloat(option.dataset.factor),
      offset: parseFloat(option.dataset.offset),
      symbol: option.dataset.symbol,
      category: option.dataset.category
    };
  }

  // Конвертер: ввод, выбор единиц, результат и сообщения об ошибках.
  function initConverter() {
    const form = document.querySelector('[data-converter]');
    if (!form) return;
    const { value: input, from, to } = form.elements;
    const result = document.querySelector('[data-result]');
    const resultValue = document.querySelector('[data-result-value]');
    const resultFormula = document.querySelector('[data-result-formula]');
    const error = document.querySelector('[data-error]');

    fillUnitSelects(from, to);
    if (!from.options.length || !to.options.length) return;

    // Неизвестный код из ссылки оставляет список без выбора.
    const query = params();
    input.value = query.get('value') ?? input.value;
    from.value = query.get('from') ?? 'metre';
    to.value = query.get('to') ?? 'centimetre';

    // В списке «В» оставляем только категорию выбранной единицы «Из».
    // При ручной смене «Из» подбираем допустимый вариант «В». При открытии ссылки
    // оставляем исходную пару, чтобы calculate() мог сообщить об ошибке в адресе.
    function syncTargetOptions(selectDefault) {
      const category = from.selectedOptions[0]?.dataset.category;
      for (const group of to.querySelectorAll('optgroup')) {
        group.hidden = !!category && group.dataset.category !== category;
        for (const option of group.children) {
          option.disabled = group.hidden;
        }
      }
      if (selectDefault && (!to.value || to.selectedOptions[0].disabled)) {
        const other = Array.from(to.options).find(option => !option.disabled && option.value !== from.value);
        to.value = other?.value ?? from.value;
      }
    }

    function showError(message, field = input) {
      field.setAttribute('aria-invalid', 'true');
      error.textContent = message;
      error.hidden = false;
      result.hidden = true;
    }

    // Проверяем ввод, считаем и записываем результат в HTML.
    function calculate() {
      for (const field of [input, from, to]) field.removeAttribute('aria-invalid');
      if (!from.value || !to.value) {
        return showError('Выбрана неизвестная единица измерения.', from.value ? to : from);
      }
      const value = parseNumber(input.value);
      if (input.value.trim() === '') return showError('Введите значение для конвертации.');
      if (!Number.isFinite(value)) return showError('Введите конечное число, например 12,5 или -40.');
      const source = optionUnit(from.selectedOptions[0]);
      const target = optionUnit(to.selectedOptions[0]);
      if (source.category !== target.category) return showError('Единицы должны относиться к одной категории.', to);
      if (source.category === 'temperature' && convert(value, source, { factor: 1, offset: 0 }) < 0) {
        return showError('Температура не может быть ниже абсолютного нуля (0 К).');
      }
      const converted = convert(value, source, target);
      if (!Number.isFinite(converted)) return showError('Результат слишком велик. Уменьшите исходное значение.');
      error.hidden = true;
      resultValue.textContent = formatNumber(value) + ' ' + source.symbol + ' = ' +
        formatNumber(converted) + ' ' + target.symbol;
      resultFormula.textContent = 'Формула: ' + relationText(source, target);
      result.hidden = false;
    }

    function update() {
      calculate();
      saveParams({ value: input.value, from: from.value, to: to.value });
    }

    // При вводе цифры меняется только ответ. Когда выбор подтверждён,
    // обновляем ещё и адрес. preventDefault оставляет форму на той же странице.
    input.addEventListener('input', calculate);
    form.addEventListener('change', event => {
      if (event.target === from) syncTargetOptions(true);
      update();
    });
    form.addEventListener('submit', event => {
      event.preventDefault();
      update();
    });

    syncTargetOptions(false);
    calculate();
    initUnitSheet(from, to);
  }

  // Мобильный выбор: панель показывает варианты из обычных полей select.

  function optionName(option) {
    return option.dataset.name || option.textContent.replace(/\s*\([^()]*\)\s*$/, '');
  }

  function initUnitSheet(from, to) {
    const dialog = el('dialog', 'unit-sheet');
    if (!window.matchMedia || typeof dialog.showModal !== 'function') return;
    const mobile = window.matchMedia('(max-width: 600px), (hover: none) and (pointer: coarse)');
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

    // Разметка панели: заголовок, поиск, список и сообщение без результатов.
    dialog.setAttribute('aria-labelledby', 'unit-sheet-title');
    dialog.innerHTML = `
      <div class="unit-sheet__backdrop"></div>
      <div class="unit-sheet__panel">
        <div class="unit-sheet__header">
          <h2 class="unit-sheet__title" id="unit-sheet-title"></h2>
          <button class="unit-sheet__close" type="button" aria-label="Закрыть"></button>
        </div>
        <label class="search unit-sheet__search">
          <span class="visually-hidden">Поиск единицы</span>
          <input class="field__control" type="search" placeholder="Название или обозначение"
                 autocomplete="off" spellcheck="false" enterkeyhint="search" aria-controls="unit-sheet-list">
        </label>
        <p class="visually-hidden" role="status"></p>
        <div class="unit-sheet__list" id="unit-sheet-list">
          <div class="empty-state unit-sheet__empty" hidden>
            <p class="empty-state__title">Ничего не найдено</p>
            <p class="unit-sheet__empty-text"></p>
            <button class="button button--secondary" type="button">Очистить поиск</button>
          </div>
        </div>
      </div>`;
    const backdrop = dialog.querySelector('.unit-sheet__backdrop');
    const title = dialog.querySelector('h2');
    const closeButton = dialog.querySelector('.unit-sheet__close');
    const search = dialog.querySelector('input');
    const status = dialog.querySelector('[role="status"]');
    const list = dialog.querySelector('.unit-sheet__list');
    const empty = list.querySelector('.unit-sheet__empty');
    const emptyText = empty.querySelector('.unit-sheet__empty-text');
    const clearButton = empty.querySelector('button');
    closeButton.append(icon('close'));
    search.before(icon('search', 'search__icon'));
    document.body.append(dialog);

    // Панель одна на два поля. В active храним поле, которое открыло её,
    // чтобы обновить именно его и вернуть фокус на нужную кнопку.
    let active = null;
    let closeTimer = null;
    let pageScroll = 0;

    // На телефоне вместо выпадающего списка показываем кнопку с выбранной единицей.
    const fields = [from, to].map(select => {
      const label = select.closest('.field').querySelector('.field__label');
      label.id = 'unit-' + select.name + '-label';
      const trigger = el('button', 'field__control unit-trigger');
      trigger.type = 'button';
      trigger.id = 'unit-' + select.name + '-trigger';
      trigger.setAttribute('aria-haspopup', 'dialog');
      trigger.setAttribute('aria-expanded', 'false');
      trigger.setAttribute('aria-labelledby', label.id + ' ' + trigger.id);
      const name = el('span', 'unit-trigger__name');
      const symbol = el('span', 'symbol unit-trigger__symbol');
      trigger.append(name, symbol, icon('chevron-down', 'unit-trigger__chevron'));
      const field = { select, trigger, name, symbol };
      trigger.addEventListener('click', () => open(field));
      return field;
    });

    function updateTriggers() {
      for (const field of fields) {
        const option = field.select.selectedOptions[0];
        field.name.textContent = option ? optionName(option) : 'Выберите единицу';
        field.symbol.textContent = option ? option.dataset.symbol : '';
      }
    }

    // При смене ширины переключаемся между кнопками и обычными списками.
    function applyMode() {
      if (!mobile.matches && active) finish();
      for (const field of fields) {
        if (mobile.matches) {
          field.select.before(field.trigger);
          field.select.hidden = true;
        } else {
          field.trigger.remove();
          field.select.hidden = false;
        }
      }
      updateTriggers();
    }

    // Ищем по названию, обозначению и категории единицы.
    function matches(option, query) {
      const text = [optionName(option), option.dataset.symbol, option.dataset.search, option.textContent, option.parentNode.label];
      return normalizeText(text.join(' ')).includes(query);
    }

    function optionRow(option, meta) {
      const item = el('li');
      const button = el('button', 'unit-sheet__option');
      button.type = 'button';
      button.dataset.value = option.value;
      const text = el('span', 'unit-sheet__option-text');
      text.appendChild(el('span', 'unit-sheet__option-name', optionName(option)));
      if (meta) text.appendChild(el('span', 'unit-sheet__option-meta', meta));
      button.append(text, el('span', 'symbol', option.dataset.symbol), icon('check', 'unit-sheet__check'));
      if (option.value === active.select.value) button.setAttribute('aria-current', 'true');
      item.appendChild(button);
      return item;
    }

    // Без запроса выводим группы. При поиске собираем совпадения в один список.
    function render() {
      const query = normalizeText(search.value);
      const results = [];
      const flat = el('ul', 'unit-sheet__options');
      let count = 0;
      for (const group of active.select.querySelectorAll('optgroup')) {
        if (group.hidden) continue;
        const options = Array.from(group.children).filter(option => !query || matches(option, query));
        if (!options.length) continue;
        count += options.length;
        if (query) {
          for (const option of options) flat.append(optionRow(option, group.label));
          continue;
        }
        const section = el('section', 'unit-sheet__group');
        const heading = el('h3', 'unit-sheet__group-title', group.label);
        heading.id = 'unit-sheet-group-' + group.dataset.category;
        section.setAttribute('aria-labelledby', heading.id);
        const ul = el('ul', 'unit-sheet__options');
        for (const option of options) ul.append(optionRow(option));
        section.append(heading, ul);
        results.push(section);
      }
      if (query && count) results.push(flat);
      list.replaceChildren(...results, empty);
      empty.hidden = count !== 0;
      emptyText.textContent = 'По запросу «' + search.value.trim() + '» единиц нет. Попробуйте другое название или обозначение.';
      status.textContent = query ? 'Найдено: ' + unitCount(count) : '';
    }

    function rows() {
      return Array.from(list.querySelectorAll('.unit-sheet__option'));
    }

    // Подстраиваем панель под экранную клавиатуру и блокируем прокрутку фона.
    function fitViewport() {
      const viewport = window.visualViewport;
      if (!viewport) return;
      dialog.style.top = viewport.offsetTop + 'px';
      dialog.style.height = viewport.height + 'px';
      dialog.classList.toggle('unit-sheet--compact', viewport.height < 520);
    }

    function lockPage() {
      pageScroll = window.pageYOffset;
      document.body.style.top = -pageScroll + 'px';
      document.documentElement.classList.add('is-sheet-open');
    }

    function unlockPage() {
      document.documentElement.classList.remove('is-sheet-open');
      document.body.style.top = '';
      window.scrollTo(0, pageScroll);
    }

    // Открываем панель и переводим фокус на текущую единицу.
    function open(field) {
      if (active) return;
      active = field;
      title.textContent = field.select === from ? 'Из какой единицы' : 'В какую единицу';
      search.value = '';
      render();
      lockPage();
      fitViewport();
      if (window.visualViewport) {
        window.visualViewport.addEventListener('resize', fitViewport);
        window.visualViewport.addEventListener('scroll', fitViewport);
      }
      dialog.showModal();
      field.trigger.setAttribute('aria-expanded', 'true');

      const current = list.querySelector('[aria-current="true"]') || rows()[0];
      if (current) {
        current.focus({ preventScroll: true });
        list.scrollTop = current.offsetTop - (list.clientHeight - current.offsetHeight) / 2;
      }
      window.requestAnimationFrame(() => {
        window.requestAnimationFrame(() => {
          if (active === field && closeTimer === null) dialog.classList.add('is-open');
        });
      });
    }

    // При выборе обновляем select. После анимации возвращаем фокус и прокрутку.
    function close(value) {
      if (!active || closeTimer) return;
      if (value !== null && value !== active.select.value) {
        active.select.value = value;
        // Оповещаем форму так же, как при выборе в обычном списке. Расчёт у них общий.
        active.select.dispatchEvent(new Event('change', { bubbles: true }));
      }
      dialog.classList.remove('is-open');
      closeTimer = window.setTimeout(finish, reducedMotion.matches ? 0 : 220);
    }

    function finish() {
      window.clearTimeout(closeTimer);
      closeTimer = null;
      if (!active) return;
      const trigger = active.trigger;
      active = null;
      dialog.classList.remove('is-open');
      if (dialog.open) dialog.close();
      if (window.visualViewport) {
        window.visualViewport.removeEventListener('resize', fitViewport);
        window.visualViewport.removeEventListener('scroll', fitViewport);
      }
      unlockPage();
      trigger.setAttribute('aria-expanded', 'false');
      if (trigger.isConnected) trigger.focus({ preventScroll: true });
    }

    // Действия в панели: выбрать, отменить, найти или очистить поиск.
    list.addEventListener('click', event => {
      const row = event.target.closest('.unit-sheet__option');
      if (row) close(row.dataset.value);
    });
    closeButton.addEventListener('click', () => close(null));
    backdrop.addEventListener('click', () => close(null));
    dialog.addEventListener('cancel', event => {
      event.preventDefault();
      close(null);
    });
    /* Браузер может закрыть диалог сам (повторный Escape) — приводим состояние в порядок. */
    dialog.addEventListener('close', finish);
    search.addEventListener('input', () => {
      render();
      list.scrollTop = 0;
    });
    clearButton.addEventListener('click', () => {
      search.value = '';
      render();
      search.focus();
    });

    // Клавиатура: стрелки перемещают фокус по списку, Tab — по частям панели.
    dialog.addEventListener('keydown', event => {
      const items = rows();
      const index = items.indexOf(document.activeElement);
      let next = null;
      /* Escape закрывает сразу, даже из поля поиска (иначе браузер лишь очищает его). */
      if (event.key === 'Escape') {
        event.preventDefault();
        close(null);
        return;
      }
      if (event.key === 'ArrowDown') {
        next = index === -1 ? (document.activeElement === search ? items[0] : null) : items[index + 1];
      } else if (event.key === 'ArrowUp' && index !== -1) {
        next = index === 0 ? search : items[index - 1];
      } else if ((event.key === 'Home' || event.key === 'End') && index !== -1) {
        next = event.key === 'Home' ? items[0] : items[items.length - 1];
      } else if (event.key === 'Tab') {
        /* Цикл: закрыть → поиск → список (одна позиция, внутри — стрелки) → закрыть. */
        const listStop = index !== -1 ? items[index] : list.querySelector('[aria-current="true"]') || items[0];
        const cycle = [closeButton, search, empty.hidden ? listStop : clearButton];
        const position = index !== -1 ? 2 : cycle.indexOf(document.activeElement);
        next = cycle[(position + (event.shiftKey ? cycle.length - 1 : 1)) % cycle.length];
      }
      if (next) {
        event.preventDefault();
        next.focus();
      }
    });

    if (mobile.addEventListener) mobile.addEventListener('change', applyMode);
    else if (mobile.addListener) mobile.addListener(applyMode);
    window.addEventListener('pageshow', updateTriggers);
    from.form.addEventListener('change', updateTriggers);
    applyMode();
  }

  // Главная: создаём ссылку в каталог для каждой категории.
  function initCategoryGrid() {
    const grid = document.querySelector('[data-category-grid]');
    if (!grid || !data) return;
    for (const category of data.categories) {
      const count = unitsOf(category.slug).length;
      const card = el('a', 'category-card');
      card.href = 'catalog.html?category=' + category.slug;
      const iconBox = el('span', 'category-card__icon');
      iconBox.append(icon(category.icon));
      card.append(iconBox, el('span', 'category-card__name', category.name),
        el('span', 'category-card__count', unitCount(count)));
      grid.append(card);
    }
  }

  // Каталог: заполняем таблицу и обновляем её при изменении фильтров.
  function initCatalog() {
    const form = document.querySelector('[data-catalog-filters]');
    if (!form) return;
    const categorySelect = form.elements.category;

    /* PHP-версия: фильтрация выполняется SQL-запросом на сервере. */
    if (!data) {
      if (form.hasAttribute('data-autosubmit')) {
        categorySelect.addEventListener('change', () => form.submit());
      }
      return;
    }

    const rows = document.querySelector('[data-unit-rows]');
    const summary = document.querySelector('[data-catalog-summary]');
    const empty = document.querySelector('[data-empty-state]');
    const search = form.elements.q;

    // Один пункт на категорию и одна строка на единицу справочника.
    for (const category of data.categories) {
      const option = el('option', '', category.name);
      option.value = category.slug;
      categorySelect.append(option);
    }

    for (const unit of data.units) {
      const row = rows.insertRow();
      row.dataset.category = unit.category;
      // Перенос строки разделяет поля. Запрос не должен совпадать с концом одного поля и началом другого.
      row.dataset.search = normalizeText([unit.name, unit.name_en, unit.symbol, unit.symbol_intl].join('\n'));
      const link = el('a', '', unit.name);
      link.href = 'unit.html?id=' + unit.slug;
      row.insertCell().append(link);
      row.insertCell().append(el('span', 'symbol', unit.symbol));
      row.insertCell().textContent = findCategory(unit.category).name;
      row.append(el('td', 'unit-table__factor', formatNumber(unit.factor)));
    }

    const query = params();
    search.value = query.get('q') || '';
    const initialCategory = query.get('category');
    if (findCategory(initialCategory)) categorySelect.value = initialCategory;

    // Оставляем совпадения, обновляем счётчик и сохраняем фильтры в адресе.
    function apply() {
      const text = normalizeText(search.value);
      const category = categorySelect.value;
      let visible = 0;
      for (const row of rows.rows) {
        const match = (!category || row.dataset.category === category) && row.dataset.search.includes(text);
        row.hidden = !match;
        if (match) visible += 1;
      }
      summary.textContent = 'Найдено: ' + unitCount(visible) +
        (category ? ' в категории «' + findCategory(category).name + '»' : '');
      empty.hidden = visible !== 0;
      rows.parentElement.hidden = visible === 0;
      saveParams({ q: search.value.trim() || null, category: category || null });
    }

    search.addEventListener('input', apply);
    categorySelect.addEventListener('change', apply);
    form.addEventListener('submit', event => {
      event.preventDefault();
      apply();
    });
    document.querySelector('[data-reset-filters]').addEventListener('click', () => {
      search.value = '';
      categorySelect.value = '';
      apply();
      search.focus();
    });
    apply();
  }

  // Карточка единицы: читаем ID из ссылки и находим запись в справочнике.
  function initUnitPage() {
    const card = document.querySelector('[data-unit-detail]');
    if (!card || !data) return;
    const unit = findUnit(params().get('id'));
    if (!unit) {
      document.querySelector('[data-unit-missing]').hidden = false;
      document.title = 'Единица не найдена — Мера';
      return;
    }
    // Заполняем подготовленные поля HTML.
    const category = findCategory(unit.category);
    const base = findUnit(category.base);
    document.title = unit.name + ' — Мера';
    card.querySelector('[data-unit-name]').textContent = unit.name;
    card.querySelector('[data-unit-symbol]').textContent = 'Обозначение: ' + unit.symbol;
    const categoryLink = card.querySelector('[data-unit-category]');
    categoryLink.textContent = 'Категория: ' + category.name;
    categoryLink.href = 'catalog.html?category=' + category.slug;
    card.querySelector('[data-unit-description]').textContent = unit.description;
    card.querySelector('[data-unit-intl]').textContent = unit.symbol_intl + ' (' + unit.name_en + ')';
    card.querySelector('[data-unit-dimension]').textContent = category.dimension;
    card.querySelector('[data-unit-base-formula]').textContent =
      unit.slug === base.slug ? 'Базовая единица категории' : relationText(unit, base);

    // Добавляем формулы для соседних единиц и ссылку в конвертер.
    const list = card.querySelector('[data-unit-relations]');
    const otherUnits = unitsOf(category.slug).filter(other => other !== unit);
    for (const other of otherUnits) list.append(el('li', '', relationText(unit, other)));
    // Как и в unit.php, предлагаем перевод в базовую единицу. Для самой базовой
    // берём первую другую единицу в её категории.
    const target = unit === base ? otherUnits[0] || base : base;
    card.querySelector('[data-unit-convert]').href =
      'index.html?value=1&from=' + unit.slug + '&to=' + target.slug;
    card.hidden = false;
  }

  // Каждый блок запускается, если на открытой странице есть его разметка.
  initMenu();
  initCategoryGrid();
  initConverter();
  initCatalog();
  initUnitPage();
})();
