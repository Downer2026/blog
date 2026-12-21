(function () {
  const toast = document.getElementById('toast');
  let timer;
  function showToast(msg) {
    toast.textContent = msg; toast.classList.add('show');
    clearTimeout(timer); timer = setTimeout(() => toast.classList.remove('show'), 1800);
  }
  async function copy(text, msg) {
    try { await navigator.clipboard.writeText(text); showToast(msg || '已复制'); }
    catch (e) {
      const ta = document.createElement('textarea'); ta.value = text; document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); showToast(msg || '已复制'); } catch (_) { showToast('请手动复制'); }
      ta.remove();
    }
  }
  document.querySelectorAll('[data-copy]').forEach((btn) => {
    btn.addEventListener('click', () => copy(btn.dataset.copy, '邮箱已复制'));
  });
  const pick = document.getElementById('pick');
  document.querySelectorAll('[data-pick]').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (pick) pick.value = btn.dataset.pick;
      document.getElementById('contact').scrollIntoView({ behavior: 'smooth' });
      showToast('已选择：' + btn.dataset.pick);
    });
  });
  const form = document.getElementById('contact-form');
  const result = document.getElementById('contact-result');
  const textEl = document.getElementById('contact-text');
  const mail = document.getElementById('mail-contact');
  let text = '';
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    if (!form.reportValidity()) return;
    const v = (id) => document.getElementById(id).value.trim();
    text = [
      '【Dtar Studio · 预约页咨询】',
      '称呼：' + v('name'),
      '生意：' + v('business'),
      '联系方式：' + v('contact-way'),
      '想了解：' + v('pick'),
      '客户常问/需求：' + (v('need') || '还没想好'),
    ].join('\n');
    textEl.textContent = text;
    mail.href = 'mailto:dtar@dtribe.cn?subject=' + encodeURIComponent('预约页咨询：' + v('business')) + '&body=' + encodeURIComponent(text);
    form.hidden = true; result.hidden = false;
    result.scrollIntoView({ behavior: 'smooth', block: 'center' });
  });
  document.getElementById('copy-contact').addEventListener('click', () => copy(text, '咨询文案已复制'));
  document.getElementById('edit-contact').addEventListener('click', () => {
    result.hidden = true; form.hidden = false;
    document.getElementById('contact').scrollIntoView({ behavior: 'smooth', block: 'start' });
  });
})();
