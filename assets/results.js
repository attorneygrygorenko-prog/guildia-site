// «Результати»: що сталося з кожним запитом гільдії (data/results.json, оновлює бот).
(function () {
  const list = document.querySelector('[data-rs-list]');
  if (!list) return;
  const esc = s => String(s || '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const d = s => (s || '').split('-').reverse().join('.');
  let all = [], f = 'all';
  const render = () => {
    const xs = all.filter(x => f === 'all' || x.tone === f);
    list.innerHTML = xs.map(x => `
      <article class="dk-card rs-${x.tone}" id="ppzg-${x.id}">
        <div class="dk-head"><span class="dk-num">ППЗГ-${x.id}</span><span class="dk-kind">${esc(x.kind)}</span><span class="dk-date">надіслано ${d(x.sent)} · строк ${d(x.deadline)}</span></div>
        <h3>${esc(x.subject)}</h3>
        <div class="dk-auth">${esc(x.authority)}</div>
        <span class="rs-badge">${esc(x.status)}</span>
        ${x.result ? `<p>${esc(x.result)}</p>` : ''}
        ${(x.follow || []).length ? `<p class="rs-follow">Наші дії: ${x.follow.map(y => esc(y.kind) + ' — ' + esc(y.state)).join('; ')}</p>` : ''}
        ${x.docs ? `<a class="btn btn-outline dk-file" href="dokumenty.html#ppzg-${x.id}">📄 Документи відповіді</a>` : ''}
      </article>`).join('') || '<p class="news-empty">Немає записів.</p>';
  };
  fetch('data/results.json?t=' + Date.now()).then(r => r.ok ? r.json() : null).catch(() => null).then(data => {
    if (!data) { list.innerHTML = '<p class="news-empty">Дані тимчасово недоступні.</p>'; return; }
    all = data.items || [];
    const c = data.count || {};
    const box = document.querySelector('[data-rs-count]');
    if (box) box.innerHTML = [['sent', 'запитів і звернень надіслано'], ['answered', 'відповідей отримано'],
      ['violations', 'відповідей з порушеннями'], ['silent', 'змовчали після строку'], ['followups', 'скарг і повторних запитів у роботі']]
      .map(([k, t]) => `<div><b>${c[k] || 0}</b><span>${t}</span></div>`).join('');
    document.querySelectorAll('[data-rs-tabs] button').forEach(b => b.addEventListener('click', () => {
      document.querySelectorAll('[data-rs-tabs] button').forEach(x => x.classList.remove('active'));
      b.classList.add('active'); f = b.dataset.f; render();
    }));
    render();
  });
})();
