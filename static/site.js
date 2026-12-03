'use strict';
// The visitor key is a private receipt. Only its hash is stored with the question.
async function restoreVisitor() {
  const { visitor, user, csrf } = document.body.dataset;
  try {
    const key = 'askbox.visitor.v1';
    if (user) { localStorage.removeItem(key); return; }
    if (!visitor) return;
    const saved = localStorage.getItem(key);
    if (saved && /^[a-f0-9]{64}$/.test(saved) && saved !== visitor) {
      const response = await fetch('/visitor/restore', { method: 'POST', body: new URLSearchParams({visitor:saved, csrf}) });
      if (response.ok) location.replace(location.href);
    } else { localStorage.setItem(key, visitor); }
  } catch { /* The signed browser session remains usable when storage is disabled. */ }
}
restoreVisitor();
const sheet = document.querySelector('#sheet');
if (sheet) {
  document.querySelector('#open').onclick = () => sheet.showModal();
  document.querySelector('#close').onclick = () => sheet.close();
  sheet.onclick = event => { if (event.target === sheet && event.clientY < sheet.getBoundingClientRect().top) sheet.close(); };
}
for (const form of document.querySelectorAll('.compose')) {
  const field = form.querySelector('textarea');
  const output = form.querySelector('output');
  if (output) field.oninput = () => { output.textContent = `${field.value.length} / 500`; };
}
const copy = document.querySelector('#copy');
if (copy) copy.onclick = async () => {
  const address = document.querySelector('#address');
  const result = document.querySelector('#copy-result');
  try {
    if (navigator.clipboard) await navigator.clipboard.writeText(address.value);
    else { address.select(); if (!document.execCommand('copy')) throw Error(); }
    result.textContent = '已复制，可以发给朋友了。';
  } catch { address.select(); result.textContent = '已选中链接，请长按或使用复制快捷键。'; }
};
