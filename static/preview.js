'use strict';

const select = selector => document.querySelector(selector);
const sample = [
  ['如果只能给最近的生活留下一张照片，你会拍什么？','松针','今天 09:12','会拍傍晚厨房的窗台。葱在一个缺了口的杯子里长出新叶，背后刚好有一点落日。都是很小的事，但我想记住。'],
  ['一个人去山里走走，你最喜欢哪一段路？','溪石','11 月 28 日','快到山脚的那段。能听见水声，步子也慢下来了。有一次遇到一位阿姨扛着一大把桂花枝，香了半条路。'],
  ['哪本书是你搬家也一定会带着的？','纸船','11 月 24 日','那本夹满旧车票的散文集。每次翻到一张票，我都还记得当时坐在车窗的哪一边。']
];
const empty = new URLSearchParams(location.search).has('empty');
const entries = empty ? [] : sample;
for (const [question, author, date, answer] of entries) {
  const node = select('#entry').content.cloneNode(true);
  node.querySelector('h3').textContent = question;
  node.querySelector('.author').textContent = author;
  node.querySelector('.date').textContent = date;
  node.querySelector('.new').hidden = !date.startsWith('今天');
  node.querySelector('.reply p').textContent = answer;
  select('#letters').append(node);
}
select('#count').textContent = entries.length;
select('#empty-preview').hidden = !empty;
select('#feed').hidden = empty;
select('#open').hidden = empty;
const storageKey = `question-box:preview:account:${document.body.dataset.account}`;
let records = [];
try {
  const saved = JSON.parse(localStorage.getItem(storageKey));
  if (Array.isArray(saved)) records = saved.filter(item => typeof item === 'string');
} catch { /* Storage can be unavailable in private browsing. */ }
const sheet = select('#sheet');
let noticeTimer;
function showNotice(message) {
  clearTimeout(noticeTimer);
  select('#notice').textContent = message;
  select('#notice').hidden = false;
  noticeTimer = setTimeout(() => select('#notice').hidden = true, 3500);
}
function switchPage() {
  const mine = location.hash === '#mine';
  select('#box').hidden = mine;
  select('#mine').hidden = !mine;
  select('#nav').href = mine ? '#box' : '#mine';
  select('#nav').textContent = mine ? '返回提问箱' : '我的提问';
  select('#records').replaceChildren();
  if (!records.length) select('#records').textContent = '你还没有提过问题。';
  for (const question of records) {
    const row = document.createElement('article');
    const body = document.createElement('p');
    const meta = document.createElement('p');
    body.textContent = question;
    meta.className = 'status';
    meta.textContent = `待回答 · ${document.body.dataset.name}`;
    row.append(body, meta);
    select('#records').append(row);
  }
  window.scrollTo(0, 0);
}
for (const form of document.querySelectorAll('[data-compose]')) {
  form.append(select('#editor').content.cloneNode(true));
  const field = form.elements.question;
  field.addEventListener('input', () => {
    field.setCustomValidity('');
    form.querySelector('output').textContent = `${field.value.length} / 500`;
  });
  form.addEventListener('submit', event => {
    event.preventDefault();
    const text = field.value.trim();
    if (!text) { field.setCustomValidity('先写下你的问题吧。'); field.reportValidity(); return; }
    records.unshift(text);
    let message = '已提问，可在「我的提问」查看';
    try {
      localStorage.setItem(storageKey, JSON.stringify(records));
    } catch {
      message = '已提问，当前浏览器仅能临时保存';
    }
    form.reset();
    form.querySelector('output').textContent = '0 / 500';
    if (sheet.open) sheet.close();
    showNotice(message);
  });
}
if (sheet) select('#open').addEventListener('click', () => sheet.showModal());
if (sheet) select('#close').addEventListener('click', () => sheet.close());
if (sheet) sheet.addEventListener('click', event => {
  if (event.target === sheet && event.clientY < sheet.getBoundingClientRect().top) sheet.close();
});
window.addEventListener('hashchange', switchPage);
switchPage();
