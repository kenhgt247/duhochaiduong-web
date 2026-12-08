{
  // Bộ lọc trường: gõ tên hoặc chọn quốc gia
  const q = document.getElementById('q');
  const list = document.getElementById('list');
  if (q && list) {
    const items = [...list.children];
    const count = document.getElementById('count');
    const none = document.getElementById('none');
    const tabs = [...document.querySelectorAll('.tabs button')];
    let market = '';
    const fold = (s) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/g, 'd');
    const raw = items.map((el) => (el.dataset.q || el.textContent).toLowerCase());
    const keys = raw.map(fold);
    const run = () => {
      const v = q.value.trim().toLowerCase();
      // gõ có dấu thì so khớp có dấu ("Đài Bắc" không ra "Bách"), gõ không dấu thì so không dấu
      const exact = fold(v) !== v;
      const words = (exact ? v : fold(v)).split(/\s+/).filter(Boolean);
      let n = 0;
      items.forEach((el, i) => {
        const hay = exact ? raw[i] : keys[i];
        const ok = (!market || el.dataset.m === market) && words.every((w) => hay.includes(w));
        el.hidden = !ok;
        if (ok) n++;
      });
      count.textContent = n + ' trường';
      none.hidden = n > 0;
    };
    q.addEventListener('input', run);
    try { const v = new URLSearchParams(location.search).get('q'); if (v) { q.value = v; run(); } } catch (e) {}
    tabs.forEach((b) => b.addEventListener('click', () => {
      market = b.dataset.f;
      tabs.forEach((t) => t.setAttribute('aria-pressed', String(t === b)));
      run();
    }));
  }
  // Bảng xếp dọc trên điện thoại: gắn nhãn cột cho từng ô
  for (const t of document.querySelectorAll('table.stack')) {
    const heads = [...t.querySelectorAll('thead th')].map((th) => th.textContent);
    for (const tr of t.querySelectorAll('tbody tr')) [...tr.cells].forEach((td, i) => { td.dataset.l = heads[i] || ''; });
  }
  // Đóng menu khi bấm ra ngoài
  const menu = document.querySelector('.menu');
  if (menu) document.addEventListener('click', (e) => { if (menu.open && !menu.contains(e.target)) menu.open = false; });
}
{
  // Thư viện: chuyển Hàn Quốc / Đài Loan và nút xem thêm
  const tabs = [...document.querySelectorAll('.seg button')];
  const show = (id) => {
    tabs.forEach((t) => t.setAttribute('aria-selected', String(t.dataset.p === id)));
    document.querySelectorAll('.panel').forEach((p) => { p.hidden = p.id !== 'p-' + id; });
  };
  tabs.forEach((t) => t.addEventListener('click', () => { show(t.dataset.p); try { history.replaceState(null, '', '#' + t.dataset.p); } catch (e) {} }));
  if (tabs.length && (location.hash === '#dai-loan' || location.hash === '#han-quoc')) show(location.hash.slice(1));
  document.querySelectorAll('[data-more]').forEach((el) => { el.hidden = true; });
  document.querySelectorAll('.showmore').forEach((b) => b.addEventListener('click', () => {
    b.closest('.panel').querySelectorAll('[data-more]').forEach((el) => { el.hidden = false; });
    b.remove();
  }));
}
{
  // Ảnh bìa: tự chuyển banner mỗi 5 giây, chấm tròn theo ảnh đang xem
  for (const box of document.querySelectorAll('.cov.photo')) {
    const track = box.querySelector('.slides');
    const dots = [...box.querySelectorAll('.dots i')];
    if (!track || dots.length < 2) continue;
    const n = dots.length;
    const cur = () => Math.round(track.scrollLeft / track.clientWidth);
    track.addEventListener('scroll', () => dots.forEach((d, i) => d.classList.toggle('on', i === cur())), { passive: true });
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setInterval(() => { if (!document.hidden) track.scrollTo({ left: ((cur() + 1) % n) * track.clientWidth, behavior: 'smooth' }); }, 5000);
    }
  }
}
{
  // Video YouTube: chỉ tải khi người xem bấm phát (trang nhẹ hơn)
  document.querySelectorAll('a.yt[data-yt]').forEach((a) => a.addEventListener('click', (e) => {
    e.preventDefault();
    const f = document.createElement('iframe');
    f.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(a.dataset.yt) + '?autoplay=1&rel=0';
    f.title = 'Video giới thiệu Du học Hải Dương';
    f.allow = 'autoplay; encrypted-media; picture-in-picture';
    f.allowFullscreen = true;
    a.replaceWith(f);
  }));
}
{
  // Trang Tìm kiếm chung: trường học + bài cẩm nang
  const box = document.getElementById('sres');
  const input = document.getElementById('sq');
  if (box && input) {
    const count = document.getElementById('scount');
    const outT = document.getElementById('sr-truong');
    const outB = document.getElementById('sr-bai');
    const btns = [...document.querySelectorAll('.tabs button[data-k]')];
    const hint = document.querySelector('section.hint');
    const fold = (s) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/g, 'd');
    const MK = { korea: 'Hàn Quốc', taiwan: 'Đài Loan' };
    let data = [];
    let kind = '';
    const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; };
    const head = (text, n) => { const h = el('h2', 'sec', text + ' (' + n + ')'); h.style.margin = '4px 4px 10px'; return h; };
    const schoolRow = (r) => {
      const a = el('a', 'sch'); a.href = r.u;
      const top = el('div', 'shead');
      const ic = el('i', 'av ' + (r.m === 'korea' ? 'kr' : 'tw')); ic.innerHTML = '<svg><use href="#i-school"/></svg>';
      const sp = el('span'); sp.append(el('b', '', r.t), el('small', '', MK[r.m] || ''));
      top.append(ic, sp, el('em', '', '›')); a.append(top);
      if (r.d) a.append(el('p', 'sintro', r.d));
      return a;
    };
    const postRow = (r) => {
      const art = el('article', 'item'); const a = el('a'); a.href = r.u;
      const tx = el('div', 'itext'); const tg = el('p', 'tags');
      tg.append(el('span', 'k', 'cẩm nang'), el('span', r.m === 'korea' ? 'kr' : 'tw', MK[r.m] || ''));
      tx.append(el('h3', '', r.t), tg); if (r.d) tx.append(el('p', '', r.d));
      a.append(tx); art.append(a); return art;
    };
    const run = () => {
      const v = input.value.trim().toLowerCase();
      outT.replaceChildren(); outB.replaceChildren();
      if (hint) hint.hidden = !!v;
      if (!v) { count.textContent = 'Gõ từ khóa để tìm trường và bài viết.'; return; }
      const exact = fold(v) !== v;
      const words = (exact ? v : fold(v)).split(/\s+/).filter(Boolean);
      const hits = data.filter((r) => (!kind || r.k === kind) && words.every((w) => (exact ? r.h : r.f).includes(w)));
      // tiêu đề khớp xếp trước
      hits.sort((a, b) => Number(words.every((w) => (exact ? b.t.toLowerCase() : fold(b.t)).includes(w))) - Number(words.every((w) => (exact ? a.t.toLowerCase() : fold(a.t)).includes(w))));
      const T = hits.filter((r) => r.k === 'truong');
      const B = hits.filter((r) => r.k === 'bai');
      count.textContent = hits.length ? (T.length + ' trường · ' + B.length + ' bài viết') : 'Không thấy kết quả. Thử từ khóa khác, hoặc gọi 0912.434.666 để được tư vấn.';
      if (T.length) { outT.append(head('Trường học', T.length)); T.slice(0, 40).forEach((r) => outT.append(schoolRow(r))); }
      if (B.length) { outB.append(head('Cẩm nang và bài viết', B.length)); B.slice(0, 40).forEach((r) => outB.append(postRow(r))); }
    };
    btns.forEach((b) => b.addEventListener('click', () => { kind = b.dataset.k; btns.forEach((x) => x.setAttribute('aria-pressed', String(x === b))); run(); }));
    input.addEventListener('input', run);
    fetch(box.dataset.src).then((r) => r.json()).then((rows) => {
      data = rows.map((r) => { const h = (r.t + ' ' + r.x + ' ' + r.d).toLowerCase(); return Object.assign(r, { h, f: fold(h) }); });
      try { const q = new URLSearchParams(location.search).get('q'); if (q) input.value = q; } catch (e) {}
      run();
    }).catch(() => { count.textContent = 'Chưa tải được dữ liệu tìm kiếm, vui lòng tải lại trang.'; });
  }
}
