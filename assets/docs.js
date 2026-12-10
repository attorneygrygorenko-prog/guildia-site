// «Документи від влади»: відповіді органів на запити гільдії (data/documents.json, оновлює бот).
(function () {
  const list = document.querySelector('[data-dk-list]');
  if (!list) return;
  const esc = s => String(s || '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const d = s => (s || '').split('-').reverse().join('.');
  let all = [];
  const render = q => {
    q = (q || '').toLowerCase();
    const xs = all.filter(x => !q || JSON.stringify(x).toLowerCase().includes(q));
    list.innerHTML = xs.map(x => `
      <article class="dk-card" id="ppzg-${x.id}">
        <div class="dk-head"><span class="dk-num">ППЗГ-${x.id}</span><span class="dk-kind">${esc(x.kind)}</span><span class="dk-date">запит ${d(x.sent)}</span></div>
        <h3>${esc(x.subject)}</h3>
        <div class="dk-auth">${esc(x.authority)}</div>
        ${x.summary ? `<p>${esc(x.summary)}</p>` : ''}
        ${(x.findings || []).length ? `<ul class="dk-facts">${x.findings.map(f => `<li>${esc(f)}</li>`).join('')}</ul>` : ''}
        <div class="dk-files">${x.files.map(f => `<a class="btn btn-outline dk-file" href="${esc(f.url)}" target="_blank" rel="noopener">📄 ${esc(f.name)}</a>`).join('')}</div>
        ${x.request ? `<details><summary>Текст нашого запиту</summary><div class="dk-req">${esc(x.request).replace(/\n/g, '<br>')}</div></details>` : ''}
      </article>`).join('') || '<p class="news-empty">Документів поки немає — перші з’являться після погодження головою гільдії.</p>';
  };
  fetch('data/documents.json?t=' + Date.now()).then(r => r.ok ? r.json() : []).catch(() => []).then(xs => {
    all = xs || []; render('');
    const s = document.querySelector('[data-dk-search]');
    if (s) s.addEventListener('input', () => render(s.value));
  });
})();
