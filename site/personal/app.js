(function () {
  const filters = document.querySelectorAll('.filter');
  const cards = document.querySelectorAll('.work-card');
  filters.forEach((btn) => {
    btn.addEventListener('click', () => {
      filters.forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      const f = btn.dataset.filter;
      cards.forEach((card) => {
        card.hidden = f !== 'all' && card.dataset.category !== f;
      });
    });
  });

  const toast = document.getElementById('toast');
  let toastTimer;
  function showToast(msg) {
    toast.textContent = msg;
    toast.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove('show'), 1800);
  }
  async function copy(text, okMsg) {
    try {
      await navigator.clipboard.writeText(text);
      showToast(okMsg || '已复制');
    } catch (e) {
      const ta = document.createElement('textarea');
      ta.value = text; document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); showToast(okMsg || '已复制'); }
      catch (err) { showToast('请手动复制'); }
      ta.remove();
    }
  }
  document.querySelectorAll('[data-copy]').forEach((btn) => {
    btn.addEventListener('click', () => copy(btn.dataset.copy, '微信号已复制'));
  });

  const form = document.getElementById('booking-form');
  const result = document.getElementById('booking-result');
  const textEl = document.getElementById('booking-text');
  const packageSelect = document.getElementById('package');
  document.querySelectorAll('.package-pick').forEach((btn) => {
    btn.addEventListener('click', () => {
      packageSelect.value = btn.dataset.package;
      document.getElementById('booking').scrollIntoView({ behavior: 'smooth' });
      showToast('已选择套餐：' + btn.dataset.package);
    });
  });

  let bookingText = '';
  function stamp() {
    const d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0') + ' ' + String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
  }
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    if (!form.reportValidity()) return;
    const data = new FormData(form);
    const lines = [
      '【屿见旅拍 · 预约意向】',
      '拍摄日期：' + (data.get('date') || '待定'),
      '套餐：' + (data.get('package') || '待定'),
      '人数：' + (data.get('people') || '待定'),
      '称呼：' + (data.get('name') || ''),
      '联系方式：' + (data.get('contact') || ''),
      '想拍什么 / 想去哪里：' + (data.get('notes') || '还没想好'),
      '生成时间：' + stamp(),
    ];
    bookingText = lines.join('\n');
    textEl.textContent = bookingText;
    form.hidden = true;
    result.hidden = false;
    result.scrollIntoView({ behavior: 'smooth', block: 'center' });
  });
  document.getElementById('copy-booking').addEventListener('click', () => copy(bookingText, '预约信息已复制'));
  document.getElementById('edit-booking').addEventListener('click', () => {
    result.hidden = true; form.hidden = false;
    document.getElementById('booking').scrollIntoView({ behavior: 'smooth', block: 'start' });
  });
})();
