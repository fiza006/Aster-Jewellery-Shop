'use strict';
const order = document.querySelector('#new-order');
if (order) {
  const lines = order.querySelector('#order-lines');
  const add = order.querySelector('#add-line');
  const prototype = order.querySelector('#line-template');
  const total = order.querySelector('#preview-total');
  function update() {
    const current = [...lines.querySelectorAll('.order-line')];
    total.textContent = 'Estimated total: PKR ' + current.reduce((sum, line) => {
      const item = line.querySelector('select').selectedOptions[0];
      const q = Number(line.querySelector('input').value);
      return sum + (Number(item?.dataset.price) || 0) * (q > 0 ? q : 0);
    }, 0).toLocaleString('en-PK', {minimumFractionDigits: 2, maximumFractionDigits: 2});
    add.disabled = current.length >= 50;
    current.forEach(line => line.querySelector('.remove-line').disabled = current.length === 1);
  }
  add.addEventListener('click', () => {
    if (lines.children.length >= 50) return;
    lines.append(prototype.content.cloneNode(true));
    lines.lastElementChild.querySelector('select').focus();
    update();
  });
  lines.addEventListener('click', event => {
    const remove = event.target.closest('.remove-line');
    if (remove && lines.children.length > 1) {
      remove.closest('.order-line').remove();
      add.focus();
      update();
    }
  });
  lines.addEventListener('input', update);
  lines.addEventListener('change', update);
  update();
}
document.querySelectorAll('form[data-confirm]').forEach(form => {
  form.addEventListener('submit', event => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
});
