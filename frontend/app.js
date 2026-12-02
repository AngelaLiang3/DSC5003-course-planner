'use strict';

const $ = id => document.getElementById(id);
const days = ['一', '二', '三', '四', '五', '六', '日'];
const categories = {core: '核心课', elective: '选修课', other: '其他'};
const state = {terms: [], courses: [], ids: new Set(), selected: [], summary: null,
  plans: [], planId: null, notes: '', user: '', dirty: false, saving: false,
  version: 0, catalogVersion: 0, compareVersion: 0, comparison: null,
  weekPinned: false, fallbackWeek: ''};

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}
function option(value, label) {
  const node = el('option', label);
  node.value = value;
  return node;
}
function button(label, run) {
  const node = el('button', label);
  node.type = 'button';
  node.addEventListener('click', () => attempt(run));
  return node;
}
async function api(path, method = 'GET', data) {
  const options = {method};
  if (data !== undefined) {
    options.headers = {'Content-Type': 'application/json'};
    options.body = JSON.stringify(data);
  }
  const response = await fetch(path, options);
  const body = await response.json();
  if (!response.ok) throw Object.assign(new Error(body.error), {status: response.status});
  return body;
}
function status(message = '', error = false) {
  $('status').textContent = message;
  $('status').hidden = !message;
  $('status').classList.toggle('error', error);
}
async function attempt(run) {
  try { await run(); }
  catch (error) { status(error.message || '操作失败', true); }
}
function identity() {
  $('identity').textContent = state.user ? state.user + ' · 退出' : '登录演示账号';
}
function sectionInfo(section) {
  const info = el('div');
  const description = [section.crn && 'CRN ' + section.crn,
    section.section_credits !== null && section.section_credits + ' 班次学分',
    section.instructor, section.access_status === 'approval_required' ? '需院系批准' : '可选',
    section.status === 'cancelled' && '已取消'].filter(Boolean);
  info.append(el('p', description.join(' · ')));
  if (section.access_note) info.append(el('p', section.access_note));
  if (!section.time_slots.length) info.append(el('p', '暂无固定上课时间'));
  for (const slot of section.time_slots) {
    const rooms = [...new Set(slot.locations.map(item => item.location).filter(Boolean))];
    const dates = slot.start_date && slot.end_date ? '（' + slot.start_date + ' 至 ' + slot.end_date + '）' : '';
    info.append(el('p', '周' + days[slot.day_of_week - 1] + ' ' + slot.start_time + '–' + slot.end_time +
      (rooms.length ? ' · ' + rooms.join(' / ') : '') + dates));
  }
  return info;
}

function renderCatalog() {
  const holder = $('courses');
  const opened = new Set([...holder.querySelectorAll('details[open]')].map(item => item.dataset.course));
  const search = $('search').value.trim().toLowerCase();
  const day = $('day').value;
  const category = $('category').value;
  const credits = $('credits').value;
  let count = 0;
  holder.replaceChildren();
  for (const course of state.courses) {
    if (category && course.category !== category) continue;
    if (credits && String(course.catalogue_credits) !== credits) continue;
    if (!(course.course_code + ' ' + course.course_title).toLowerCase().includes(search)) continue;
    const sections = course.sections.filter(section => !day ||
      section.time_slots.some(slot => String(slot.day_of_week) === day));
    if (!sections.length) continue;
    count++;
    const item = el('details', undefined, 'course');
    item.dataset.course = course.course_code;
    item.open = opened.has(course.course_code);
    const title = el('summary');
    title.append(el('strong', course.course_code), document.createTextNode(' ' + course.course_title),
      el('small', categories[course.category] + ' · ' + course.catalogue_credits + ' 目录学分 · ' + sections.length + ' 个班次'));
    item.append(title);
    for (const section of sections) {
      const row = el('div', undefined, 'section');
      const head = el('div', undefined, 'section-head');
      const id = section.section_id;
      const pick = button(state.ids.has(id) ? '移除' : '加入', () => toggle(id, true));
      pick.dataset.section = id;
      pick.setAttribute('aria-label', pick.textContent + ' ' + course.course_code + ' ' + section.section_code);
      pick.disabled = state.saving || section.status === 'cancelled';
      head.append(el('strong', section.section_code), pick);
      row.append(head, sectionInfo(section));
      item.append(row);
    }
    holder.append(item);
  }
  $('course-count').textContent = count + ' 门课程';
  if (!count) holder.append(el('p', '当前筛选没有匹配课程。', 'muted'));
}

function buttons() {
  $('save').disabled = state.saving || !state.summary;
  $('copy').disabled = !state.planId || state.saving || !state.summary;
  $('export').hidden = !state.planId || state.dirty || !state.selected.some(section =>
    section.time_slots.some(slot => slot.start_date && slot.end_date));
  if (state.planId) $('export').href = '/api/plans/' + state.planId + '/calendar.ics';
  for (const id of ['name', 'new-plan', 'program', 'term', 'saved', 'identity']) $(id).disabled = state.saving;
}

function isoDate(date) { return date.toISOString().slice(0, 10); }
function defaultWeek() {
  const dates = state.selected.flatMap(section => section.time_slots.flatMap(slot => {
    if (!slot.start_date) return [];
    const day = new Date(slot.start_date + 'T00:00:00Z');
    day.setUTCDate(day.getUTCDate() + (slot.day_of_week - (day.getUTCDay() || 7) + 7) % 7);
    const first = isoDate(day);
    return !slot.end_date || first <= slot.end_date ? [first] : [];
  })).sort();
  $('week').value = dates[0] || state.fallbackWeek;
}

function showWeek(date) {
  state.weekPinned = Boolean(date);
  $('week').value = date;
  if (!date) defaultWeek();
  renderWeek();
}

function shiftWeek(days) {
  const current = new Date($('week').value + 'T00:00:00Z');
  if (!Number.isFinite(current.getTime())) return;
  current.setUTCDate(current.getUTCDate() + days);
  if (current.getUTCFullYear() >= 1 && current.getUTCFullYear() <= 9999) showWeek(isoDate(current));
}

function renderWeek() {
  const schedule = $('schedule');
  schedule.replaceChildren();
  $('extra-notice').hidden = true;
  const unscheduled = state.selected.filter(section => !section.time_slots.length);
  $('unscheduled-wrap').hidden = !unscheduled.length;
  $('unscheduled').replaceChildren(...unscheduled.map(section => {
    const item = el('li');
    item.append(el('strong', section.course_code + ' ' + section.section_code),
      document.createTextNode(' ' + section.course_title));
    return item;
  }));
  const date = $('week').value;
  $('prev-week').disabled = $('next-week').disabled = !date;
  if (!date) {
    $('week-range').textContent = '所选学期暂无可定位日期。';
    return;
  }
  const monday = new Date(date + 'T00:00:00Z');
  monday.setUTCDate(monday.getUTCDate() - (monday.getUTCDay() + 6) % 7);
  let dateString = isoDate(monday);
  for (const [index, day] of days.entries()) {
    const current = new Date(monday);
    current.setUTCDate(current.getUTCDate() + index);
    dateString = isoDate(current);
    const column = el('section', undefined, 'day-col');
    column.append(el('h4', '周' + day + ' ' + dateString.slice(5)));
    const events = state.selected.flatMap(section => section.time_slots.filter(slot =>
      slot.day_of_week === index + 1 && (!slot.start_date || slot.start_date <= dateString) &&
      (!slot.end_date || slot.end_date >= dateString)).map(slot => ({section, slot})));
    events.sort((a, b) => a.slot.start_time.localeCompare(b.slot.start_time));
    for (const {section, slot} of events) {
      const conflict = events.some(other => other.section.section_id !== section.section_id &&
        slot.start_time < other.slot.end_time && other.slot.start_time < slot.end_time);
      const event = el('div', undefined, conflict ? 'event conflict' : 'event');
      event.append(el('strong', section.course_code + ' ' + section.section_code),
        el('span', slot.start_time + '–' + slot.end_time + (conflict ? ' · 冲突' : '')));
      column.append(event);
    }
    schedule.append(column);
  }
  $('week-range').textContent = isoDate(monday) + ' 至 ' + dateString + ' · 香港时间';
  // 方案内所有 AIMS extra（调课/补课）记录常驻提示，不随查看周变化。
  const extras = state.selected.flatMap(section => section.time_slots
    .filter(slot => slot.meeting_type === 'AIMS extra')
    .map(slot => ({section, slot})));
  if (extras.length) {
    const notice = $('extra-notice');
    notice.replaceChildren(...extras.map(({section, slot}) => {
      const rooms = (slot.locations ?? []).map(item => item.location).filter(Boolean);
      const occurrences = extraOccurrences(slot).map(item => item.slice(5)).join('、');
      const when = occurrences ? `于 ${occurrences}` : `于 ${(slot.start_date ?? '').slice(5)} 至 ${(slot.end_date ?? '').slice(5)}`;
      return el('span', `调课/补课：${section.course_code} ${section.section_code} `
        + `${when}（周${days[slot.day_of_week - 1]}）`
        + ` ${slot.start_time}–${slot.end_time}${rooms.length ? ' · ' + rooms.join(' / ') : ''}`
        + '。该时段为 AIMS extra 记录，请与院系通知核对，必要时手动调整对应周的原有课程。');
    }));
    notice.hidden = false;
  }
}

// AIMS extra 时段在日期范围内的全部实际上课日（每周一次）。
function extraOccurrences(slot) {
  const dates = [];
  if (!slot.start_date || !slot.end_date) return dates;
  const end = new Date(slot.end_date + 'T00:00:00Z');
  const current = new Date(slot.start_date + 'T00:00:00Z');
  const targetDay = slot.day_of_week % 7; // day_of_week 1=周一 … 7=周日，对齐 JS getUTCDay()
  current.setUTCDate(current.getUTCDate() + (targetDay - current.getUTCDay() + 7) % 7);
  while (current <= end) {
    dates.push(isoDate(current));
    current.setUTCDate(current.getUTCDate() + 7);
  }
  return dates;
}

function selectionChanges(current, reference) {
  const sectionIds = sections => new Set(sections.map(section => section.section_id));
  const currentIds = sectionIds(current), referenceIds = sectionIds(reference);
  const groups = new Map();
  const record = (sections, existing, side) => {
    for (const section of sections) {
      if (existing.has(section.section_id)) continue;
      const code = section.course_code;
      if (!groups.has(code)) groups.set(code, {added: [], removed: []});
      groups.get(code)[side].push(section.section_code + (section.crn ? '（CRN ' + section.crn + '）' : ''));
    }
  };
  record(current, referenceIds, 'added');
  record(reference, currentIds, 'removed');
  const panel = el('section', undefined, 'selection-changes');
  panel.append(el('h3', '班次变化（对照方案 → 当前方案）'));
  if (!groups.size) {
    panel.append(el('p', '两份方案的班次相同。', 'muted'));
    return panel;
  }
  const list = el('ul');
  for (const [code, {added, removed}] of [...groups.entries()].sort()) {
    const changes = [removed.length && '移除 ' + removed.join('、'), added.length && '新增 ' + added.join('、')];
    list.append(el('li', code + (added.length && removed.length ? ' · 更换 · ' : ' · ') + changes.filter(Boolean).join(' → ')));
  }
  panel.append(list);
  return panel;
}

function renderComparison() {
  const target = $('comparison');
  target.replaceChildren();
  const a = state.summary, other = state.comparison;
  if (!a || !other) {
    target.append(el('p', '选择另一份已保存方案，与当前方案比较。', 'muted'));
    return;
  }
  const b = other.summary;
  const wrap = el('div', undefined, 'comparison-wrap');
  const table = el('table');
  const row = el('tr');
  row.append(...['指标', $('name').value.trim() || '当前方案', other.plan_name, '差值（当前 − 对照）']
    .map(label => el('th', label)));
  const head = el('thead');
  head.append(row);
  const body = el('tbody');
  const add = (label, left, right) => {
    const row = el('tr');
    const title = el('th', label);
    title.scope = 'row';
    const delta = Number((left - right).toFixed(4));
    row.append(title, ...[left, right, delta > 0 ? '+' + delta : delta].map(value => el('td', value)));
    body.append(row);
  };
  add('方案学分', a.credits, b.credits);
  for (const [category, name] of Object.entries(categories)) {
    add(name + '学分', a.credits_by_category[category] ?? 0, b.credits_by_category[category] ?? 0);
  }
  add('有课天数¹', a.scheduled_days, b.scheduled_days);
  add('时间冲突', a.conflict_count, b.conflict_count);
  for (const [index, day] of days.entries()) {
    add('周' + day + '（分钟）', a.daily_minutes[index + 1] ?? 0, b.daily_minutes[index + 1] ?? 0);
  }
  table.append(head, body);
  wrap.append(table);
  const term = state.terms.find(term => String(term.term_id) === $('term').value);
  target.append(el('p', '当前 ' + term.academic_year + ' ' + term.term_name + ' · 对照 ' +
    other.academic_year + ' ' + other.term_name, 'muted'), selectionChanges(state.selected, other.sections),
    comparisonCharts(a, b), wrap);
}

function renderIssue(issue) {
  const item = el('li', issue.message, ['overlap', 'duplicate', 'exclusion'].includes(issue.kind) ? 'critical' : '');
  if (!issue.overlap) return item;
  const {start_date: start, end_date: end} = issue.overlap;
  const dates = start && end ? (start === end ? start : start + ' 至 ' + end + '（每周）') : '日期待确认';
  item.append(el('div', '受影响日期 ' + dates));
  const actions = el('div', undefined, 'issue-actions');
  if (start) actions.append(button('查看冲突周', () => {
    showWeek(start);
    $('schedule').focus();
  }));
  for (const id of issue.section_ids) {
    const section = state.selected.find(section => section.section_id === id);
    actions.append(button('定位 ' + section.course_code + ' ' + section.section_code, () => {
      $('plan-section-' + id).focus();
    }));
  }
  item.append(actions);
  return item;
}

function renderPlan() {
  const summary = state.summary ?? {};
  $('metrics').replaceChildren();
  for (const [label, value] of Object.entries({'已选课程': summary.course_count, '方案学分': summary.credits,
    '有课天数¹': summary.scheduled_days, '时间冲突': summary.conflict_count})) {
    const metric = el('div', undefined, 'metric');
    metric.append(el('strong', value ?? '—'), el('small', label));
    $('metrics').append(metric);
  }
  $('issues').replaceChildren(...(summary.issues ?? []).map(renderIssue));
  $('selection').replaceChildren();
  if (!state.selected.length) $('selection').append(el('p', '从课程列表加入班次。', 'muted'));
  for (const section of state.selected) {
    const row = el('div', undefined, 'selected');
    row.id = 'plan-section-' + section.section_id;
    row.tabIndex = -1;
    const head = el('div', undefined, 'selected-head');
    const remove = button('移除', () => toggle(section.section_id));
    remove.disabled = state.saving;
    head.append(el('strong', section.course_code + ' ' + section.section_code + ' · ' + section.course_title), remove);
    row.append(head, sectionInfo(section));
    $('selection').append(row);
  }
  if (!state.weekPinned) defaultWeek();
  renderWeek();
  buttons();
  renderComparison();
}

function payload() {
  return {program_code: $('program').value, term_id: Number($('term').value), section_ids: [...state.ids]};
}
async function validate() {
  const version = ++state.version;
  state.summary = null;
  buttons();
  const result = await api('/api/plans/validate', 'POST', payload());
  if (version !== state.version) return;
  state.summary = result.summary;
  state.selected = result.sections;
  renderPlan();
}
async function toggle(id, restoreFocus = false) {
  if (state.saving) return;
  if (state.ids.has(id)) state.ids.delete(id);
  else state.ids.add(id);
  state.dirty = true;
  renderCatalog();
  if (restoreFocus) $('courses').querySelector('button[data-section="' + id + '"]')?.focus();
  await validate();
}

function refreshSelectors() {
  const previous = $('compare').value;
  $('saved').replaceChildren(option('', '当前草稿'), ...state.plans.map(plan => option(plan.plan_id, plan.plan_name)));
  $('saved').value = state.planId ?? '';
  const others = state.plans.filter(plan => plan.plan_id !== state.planId);
  $('compare').replaceChildren(option('', '选择已保存方案'), ...others.map(plan => option(plan.plan_id, plan.plan_name)));
  if (others.some(plan => String(plan.plan_id) === previous)) $('compare').value = previous;
  else {
    state.compareVersion++;
    state.comparison = null;
  }
}
async function fetchPlans() {
  state.plans = state.user ? (await api('/api/plans')).plans : [];
  refreshSelectors();
  renderComparison();
}
function resetPlan() {
  state.version++;
  state.ids.clear();
  state.selected = [];
  state.summary = null;
  state.notes = '';
  state.planId = null;
  state.dirty = false;
  state.weekPinned = false;
  $('name').value = '我的选课方案';
  refreshSelectors();
  renderPlan();
}
async function loadCatalog() {
  const version = ++state.catalogVersion;
  const term = state.terms.find(item => String(item.term_id) === $('term').value);
  const query = new URLSearchParams({academic_year: term.academic_year, term: term.term_name,
    program_code: $('program').value});
  const {courses} = await api('/api/catalog?' + query);
  if (version !== state.catalogVersion) return;
  state.courses = courses;
  const oldCredit = $('credits').value;
  const credits = [...new Set(courses.map(course => course.catalogue_credits))].sort((a, b) => a - b);
  $('credits').replaceChildren(option('', '全部'), ...credits.map(value => option(value, value)));
  if (oldCredit && credits.includes(Number(oldCredit))) $('credits').value = oldCredit;
  const dates = courses.flatMap(course => course.sections.flatMap(section =>
    section.time_slots.map(slot => slot.start_date).filter(Boolean))).sort();
  state.fallbackWeek = dates[0] || '';
  if (!state.weekPinned) defaultWeek();
  renderCatalog();
  renderWeek();
  queueAnalytics();
}
async function openPlan(id) {
  if (!id) {
    resetPlan();
    renderCatalog();
    await validate();
    return;
  }
  const version = ++state.version;
  const plan = await api('/api/plans/' + id);
  if (version !== state.version) return;
  $('program').value = plan.program_code;
  $('term').value = plan.term_id;
  $('name').value = plan.plan_name;
  state.ids = new Set(plan.sections.map(section => section.section_id));
  state.planId = plan.plan_id;
  state.notes = plan.notes ?? '';
  state.selected = plan.sections;
  state.summary = plan.summary;
  state.dirty = false;
  state.weekPinned = false;
  state.fallbackWeek = '';
  state.courses = [];
  refreshSelectors();
  renderCatalog();
  renderPlan();
  const termKnown = state.terms.some(term => String(term.term_id) === String(plan.term_id));
  if (termKnown) await loadCatalog();
  else status('方案「' + plan.plan_name + '」为跨学期测试场景（无固定学期），课程目录未加载。', true);
}
function openLogin() {
  $('login-error').textContent = '';
  $('sign-in').showModal();
}
async function savePlan(copy = false) {
  if (!state.user) return openLogin();
  if (state.saving) return;
  state.saving = true;
  renderCatalog();
  renderPlan();
  try {
    const update = state.planId && !copy;
    const original = $('name').value.trim();
    const name = copy ? original.slice(0, 115) + ' · 副本' : original;
    const plan = await api('/api/plans' + (update ? '/' + state.planId : ''), update ? 'PUT' : 'POST',
      {...payload(), plan_name: name, notes: state.notes});
    state.planId = plan.plan_id;
    state.dirty = false;
    $('name').value = plan.plan_name;
    await fetchPlans();
    status('已保存「' + plan.plan_name + '」');
  } finally {
    state.saving = false;
    renderCatalog();
    renderPlan();
  }
}
async function changeScope() {
  status();
  state.fallbackWeek = '';
  resetPlan();
  state.courses = [];
  renderCatalog();
  await Promise.all([loadCatalog(), validate()]);
}
function discard() {
  return !state.dirty || window.confirm('当前草稿尚未保存。要切换吗？');
}

$('identity').addEventListener('click', () => attempt(async () => {
  if (!state.user) return openLogin();
  if (!discard()) return;
  await api('/api/session', 'DELETE');
  state.user = '';
  identity();
  await fetchPlans();
  await openPlan('');
}));
$('cancel-login').addEventListener('click', () => $('sign-in').close());
$('login-form').addEventListener('submit', async event => {
  event.preventDefault();
  const submit = event.currentTarget.querySelector('button[type=submit]');
  submit.disabled = true;
  try {
    const result = await api('/api/session', 'POST', {username: $('username').value, password: $('password').value});
    state.user = result.username;
    event.target.reset();
    $('sign-in').close();
    identity();
    await fetchPlans();
    status('已登录。可以保存当前方案。');
  } catch (error) {
    if ($('sign-in').open) $('login-error').textContent = error.message;
    else status(error.message, true);
  } finally { submit.disabled = false; }
});
$('save').addEventListener('click', () => attempt(savePlan));
$('copy').addEventListener('click', () => attempt(() => savePlan(true)));
$('new-plan').addEventListener('click', () => attempt(() => discard() && openPlan('')));
$('saved').addEventListener('change', () => attempt(() => {
  if (discard()) return openPlan($('saved').value);
  $('saved').value = state.planId ?? '';
}));
$('compare').addEventListener('change', () => attempt(async () => {
  const version = ++state.compareVersion;
  state.comparison = null;
  renderComparison();
  if (!$('compare').value) return;
  const result = await api('/api/plans/' + $('compare').value);
  if (version !== state.compareVersion) return;
  state.comparison = result;
  renderComparison();
}));
$('name').addEventListener('input', () => {
  state.dirty = true;
  buttons();
  renderComparison();
});
$('week').addEventListener('change', () => showWeek($('week').value));
$('prev-week').addEventListener('click', () => shiftWeek(-7));
$('next-week').addEventListener('click', () => shiftWeek(7));
for (const id of ['search', 'category', 'credits', 'day']) {
  $(id).addEventListener('input', () => { renderCatalog(); queueAnalytics(); });
}
for (const id of ['program', 'term']) {
  $(id).addEventListener('focus', () => { $(id).dataset.previous = $(id).value; });
  $(id).addEventListener('change', () => attempt(() => {
    if (!discard()) {
      $(id).value = $(id).dataset.previous;
      return;
    }
    $(id).dataset.previous = $(id).value;
    return changeScope();
  }));
}

attempt(async () => {
  buttons();
  const meta = await api('/api/meta');
  state.terms = meta.terms;
  $('program').append(...meta.programs.map(program => option(program.program_code, program.program_code)));
  $('term').append(...meta.terms.map(term => option(term.term_id, term.academic_year + ' ' + term.term_name)));
  for (const [index, day] of days.entries()) $('day').append(option(index + 1, '星期' + day));
  for (const source of meta.sources) {
    const item = el('li');
    const link = el('a', source.source_name);
    if (/^https?:\/\//.test(source.source_url ?? '')) link.href = source.source_url;
    const isAims = /banweb\.cityu\.edu\.hk/.test(source.source_url ?? '');
    const note = source.notes + (isAims ? '（AIMS 为登录态系统，深链可能失效，需校园网登录后访问）' : '');
    item.append(link, document.createTextNode(' · ' + source.accessed_on + ' · ' + note));
    $('sources').append(item);
  }
  try {
    state.user = (await api('/api/session')).username;
  } catch (error) {
    if (error.status !== 401) throw error;
  }
  identity();
  await Promise.all([fetchPlans(), changeScope()]);
});
function barRow(label, count, scale, reference = false) {
  const row = el('div', undefined, 'bar-line');
  const track = el('div', undefined, 'bar-track');
  const fill = el('div', undefined, reference ? 'bar-value reference' : 'bar-value');
  fill.style.width = (count * 100 / scale) + '%';
  track.setAttribute('aria-hidden', 'true');
  track.append(fill);
  row.append(el('span', label), track, el('span', count));
  return row;
}
function bars(entries, scale) {
  const chart = el('div', undefined, 'bars');
  for (const [label, count] of entries) chart.append(barRow(label, count, scale));
  if (!entries.length) chart.append(el('p', '暂无数据。', 'muted'));
  return chart;
}
function comparisonCharts(a, b) {
  const charts = el('div', undefined, 'charts');
  const category = el('section');
  const daily = el('section');
  category.append(el('h3', '类别学分对比'));
  daily.append(el('h3', '每日时间负担对比（分钟）'));
  const groups = [
    [category, Object.entries(categories).map(([key, title]) => [title, a.credits_by_category[key] ?? 0, b.credits_by_category[key] ?? 0])],
    [daily, days.map((day, index) => ['周' + day, a.daily_minutes[index + 1] ?? 0, b.daily_minutes[index + 1] ?? 0])],
  ];
  for (const [container, entries] of groups) {
    const scale = Math.max(1, ...entries.flatMap(entry => entry.slice(1)));
    for (const [title, left, right] of entries) {
      const pair = el('div', undefined, 'bar-pair');
      pair.append(el('strong', title), barRow('当前方案', left, scale), barRow('对照方案', right, scale, true));
      container.append(pair);
    }
  }
  charts.append(category, daily);
  return charts;
}
function renderAnalytics(data, scope) {
  $('analysis-scope').textContent = scope + ' · ' + data.course_count + ' 门课程 · ' + data.section_count + ' 个班次';
  const categoriesData = data.course_count ?
    Object.entries(categories).map(([key, label]) => [label, data.by_category[key] ?? 0]) : [];
  const creditsData = Object.entries(data.by_catalogue_credits).map(([key, count]) => [key + ' 学分', count]);
  $('category-chart').replaceChildren(bars(categoriesData, Math.max(1, ...categoriesData.map(row => row[1]))));
  $('credits-chart').replaceChildren(bars(creditsData, Math.max(1, ...creditsData.map(row => row[1]))));

  const table = el('table', undefined, 'heat');
  table.setAttribute('aria-label', '各星期和小时的班次密度');
  const head = el('thead');
  const headings = el('tr');
  const occupiedHours = data.weekday_hour_sections.flatMap(row =>
    row.flatMap((count, hour) => count ? [hour] : []));
  const first = Math.min(8, ...occupiedHours);
  const last = Math.max(22, ...occupiedHours);
  const hours = Array.from({length: last - first + 1}, (_, index) => first + index);
  const label = hour => String(hour).padStart(2, '0');
  for (const title of ['星期', ...hours.map(label)]) {
    const header = el('th', title);
    header.scope = 'col';
    headings.append(header);
  }
  head.append(headings);
  const body = el('tbody');
  const maximum = Math.max(1, ...data.weekday_hour_sections.flat());
  for (const [index, day] of days.entries()) {
    const row = el('tr');
    const header = el('th', '周' + day);
    header.scope = 'row';
    row.append(header);
    for (const hour of hours) {
      const value = data.weekday_hour_sections[index][hour];
      const cell = el('td', value);
      cell.title = '周' + day + ' ' + label(hour) + ':00 · ' + value + ' 个班次';
      cell.style.background = 'rgba(29, 118, 83,' + (.03 + value * .33 / maximum) + ')';
      row.append(cell);
    }
    body.append(row);
  }
  table.append(head, body);
  $('heatmap').replaceChildren(table);
}
const echartInstances = {};
function getChart(id) {
  if (typeof window.echarts === 'undefined') return null;
  const dom = $(id);
  if (!dom) return null;
  if (!echartInstances[id] || echartInstances[id].isDisposed()) {
    echartInstances[id] = window.echarts.init(dom);
  }
  return echartInstances[id];
}
function clearChart(id) {
  if (echartInstances[id] && !echartInstances[id].isDisposed()) {
    echartInstances[id].dispose();
  }
  delete echartInstances[id];
  const dom = $(id);
  if (dom) dom.replaceChildren();
}
window.addEventListener('resize', () => {
  for (const chart of Object.values(echartInstances)) {
    if (chart && !chart.isDisposed()) chart.resize();
  }
});

function renderTermComparison(data) {
  const container = $('term-comparison-chart');
  const empty = $('term-comparison-empty');
  const summary = $('term-comparison-summary');
  const terms = Array.isArray(data?.terms) ? data.terms : [];
  if (!terms.length) {
    clearChart('term-comparison-chart');
    container.hidden = true;
    empty.hidden = false;
    summary.textContent = (data?.academic_year || '') + ' · 0 个学期';
    return;
  }
  container.hidden = false;
  empty.hidden = true;
  const totalCourses = terms.reduce((sum, t) => sum + (t.course_count || 0), 0);
  const totalSections = terms.reduce((sum, t) => sum + (t.section_count || 0), 0);
  summary.textContent = (data.academic_year || '') + ' · 合计 ' + totalCourses + ' 门次 · ' + totalSections + ' 个班次';

  const chart = getChart('term-comparison-chart');
  if (!chart) {
    // 离线兜底：未加载 ECharts 时用原生柱状条展示
    const entries = terms.map(t => [t.term_name, t.section_count || 0]);
    container.replaceChildren(bars(entries, Math.max(1, ...entries.map(r => r[1]))));
    return;
  }
  const labels = terms.map(t => t.term_name);
  chart.setOption({
    color: ['#145d46', '#2c8a6b', '#6ab298', '#c98a4b', '#805735'],
    tooltip: {trigger: 'axis', axisPointer: {type: 'shadow'}},
    legend: {bottom: 0, textStyle: {color: '#162a25', fontSize: 12}},
    grid: {left: 40, right: 16, top: 20, bottom: 56},
    xAxis: {type: 'category', data: labels, axisLabel: {color: '#162a25'}},
    yAxis: {type: 'value', minInterval: 1, axisLabel: {color: '#50665d'}, splitLine: {lineStyle: {color: '#e6eee9'}}},
    series: [
      {name: '课程数', type: 'bar', data: terms.map(t => t.course_count ?? 0)},
      {name: '班次数', type: 'bar', data: terms.map(t => t.section_count ?? 0)},
      {name: '固定时间班次', type: 'bar', data: terms.map(t => t.scheduled_section_count ?? 0)},
      {name: '无固定时间班次', type: 'bar', data: terms.map(t => t.unscheduled_section_count ?? 0)},
      {name: '多班次课程', type: 'bar', data: terms.map(t => t.multi_section_course_count ?? 0)},
    ],
  }, true);
  chart.resize();
}

function renderCapacity(data, scope) {
  const container = $('capacity-chart');
  const empty = $('capacity-empty');
  const summary = $('capacity-summary');
  const courses = Array.isArray(data?.courses) ? data.courses : [];
  summary.textContent = scope + ' · ' + (data?.course_count ?? 0) + ' 门课程 · ' +
    (data?.section_count ?? 0) + ' 个班次 · 总座位数 ' + (data?.total_capacity ?? 0);
  if (!courses.length) {
    clearChart('capacity-chart');
    container.hidden = true;
    empty.hidden = false;
    return;
  }
  container.hidden = false;
  empty.hidden = true;

  const sorted = [...courses].sort((a, b) => (b.total_capacity || 0) - (a.total_capacity || 0));
  const chart = getChart('capacity-chart');
  if (!chart) {
    const entries = sorted.map(c => [c.course_code, c.total_capacity || 0]);
    container.replaceChildren(bars(entries, Math.max(1, ...entries.map(r => r[1]))));
    return;
  }
  const codes = sorted.map(c => c.course_code);
  const needZoom = sorted.length > 10;
  chart.setOption({
    color: ['#145d46', '#805735'],
    tooltip: {
      trigger: 'axis',
      axisPointer: {type: 'shadow'},
      formatter: params => {
        const idx = params[0]?.dataIndex ?? 0;
        const c = sorted[idx];
        if (!c) return '';
        const cat = categories[c.category] || c.category || '其他';
        return [
          '<strong>' + c.course_code + '</strong> ' + (c.course_title || ''),
          '类别：' + cat + ' · 目录学分：' + (c.catalogue_credits ?? '-'),
          '开班数：' + (c.section_count ?? 0) + ' 个',
          '总座位数：' + (c.total_capacity ?? 0) + ' 座',
          '班均座位数：' + (c.average_capacity ?? 0) + ' 座 · 单班最大座位数：' + (c.maximum_capacity ?? 0) + ' 座',
        ].join('<br>');
      },
    },
    legend: {bottom: needZoom ? 28 : 0, textStyle: {color: '#162a25', fontSize: 12}},
    grid: {left: 46, right: 44, top: 36, bottom: needZoom ? 88 : 62},
    dataZoom: needZoom ? [{type: 'slider', bottom: 4, height: 16, start: 0, end: Math.min(100, Math.round(1000 / sorted.length))}] : [],
    xAxis: {
      type: 'category',
      data: codes,
      axisLabel: {color: '#162a25', rotate: sorted.length > 6 ? 30 : 0, interval: 0, fontSize: 11},
    },
    yAxis: [
      {type: 'value', name: '座位数', nameTextStyle: {color: '#50665d'}, axisLabel: {color: '#50665d'}, splitLine: {lineStyle: {color: '#e6eee9'}}},
      {type: 'value', name: '开班数', minInterval: 1, nameTextStyle: {color: '#805735'}, axisLabel: {color: '#805735'}, splitLine: {show: false}},
    ],
    series: [
      {name: '总座位数', type: 'bar', barMaxWidth: 36, yAxisIndex: 0, data: sorted.map(c => c.total_capacity ?? 0)},
      {name: '开班数', type: 'line', yAxisIndex: 1, smooth: false, symbolSize: 7, data: sorted.map(c => c.section_count ?? 0)},
    ],
  }, true);
  chart.resize();
}

let analyticsVersion = 0;
let analyticsTimer;
function queueAnalytics() {
  const version = ++analyticsVersion;
  clearTimeout(analyticsTimer);
  analyticsTimer = setTimeout(() => attempt(async () => {
    const term = state.terms.find(term => String(term.term_id) === $('term').value);
    if (!term) return;
    const programCode = $('program').value;
    const scopeLabel = term.academic_year + ' ' + term.term_name;

    const overviewQuery = new URLSearchParams({
      academic_year: term.academic_year,
      term: term.term_name,
      program_code: programCode,
    });
    for (const filter of ['search', 'category', 'credits', 'day']) {
      if ($(filter).value.trim()) overviewQuery.set(filter, $(filter).value.trim());
    }

    const termCompQuery = new URLSearchParams({
      academic_year: term.academic_year,
      program_code: programCode,
    });

    const capacityQuery = new URLSearchParams({
      academic_year: term.academic_year,
      term: term.term_name,
      program_code: programCode,
    });
    const searchText = $('search').value.trim().slice(0, 100);
    if (searchText) capacityQuery.set('search', searchText);
    if ($('category').value.trim()) capacityQuery.set('category', $('category').value.trim());

    const [overviewRes, termCompRes, capacityRes] = await Promise.allSettled([
      api('/api/analytics/overview?' + overviewQuery),
      api('/api/analytics/term-comparison?' + termCompQuery),
      api('/api/analytics/capacity?' + capacityQuery),
    ]);
    if (version !== analyticsVersion) return;

    if (overviewRes.status === 'fulfilled') {
      renderAnalytics(overviewRes.value, scopeLabel);
    }
    if (termCompRes.status === 'fulfilled') {
      renderTermComparison(termCompRes.value);
    }
    if (capacityRes.status === 'fulfilled') {
      renderCapacity(capacityRes.value, scopeLabel);
    }
    const firstErr = [overviewRes, termCompRes, capacityRes].find(r => r.status === 'rejected');
    if (firstErr) throw firstErr.reason;
  }), 140);
}
