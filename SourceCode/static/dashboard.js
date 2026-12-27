// Renkler stil.css'teki değişkenlerden okunur; tema değişince grafikler yeniden çizilir.
let RENK, GRI, TON, BOS, KART, eksen, sonVeri;
const GUN = ['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Paz'];
const $ = id => document.getElementById(id), tr = n => n.toLocaleString('tr-TR'), cizilen = {};
Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
Chart.defaults.animation.duration = matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 400;
const duz = {grid: {display: false}};

function renkOku() {
  const c = getComputedStyle(document.documentElement), v = ad => c.getPropertyValue('--' + ad).trim();
  RENK = [1, 2, 3, 4, 5].map(i => v('g' + i)); TON = [1, 2, 3, 4, 5, 6, 7].map(i => v('t' + i));
  GRI = v('gri'); BOS = v('bos'); KART = v('kart'); Chart.defaults.color = v('soluk');
  eksen = {grid: {color: v('izgara')}, border: {display: false}, beginAtZero: true, ticks: {precision: 0}};
}
// Bir grafiğe tıklanınca o haberlerin listesi, açık olan filtrelerle birlikte açılır.
function listeyeGit(ek) {
  const p = new URLSearchParams([...new FormData($('filtre'))].filter(([, v]) => v));
  Object.entries(ek).forEach(([k, v]) => p.set(k, v)); location.href = '/haberler?' + p;
}
const tiklanir = (veri, filtre) => ({
  onClick: (e, secilen) => { const x = secilen[0] && veri[secilen[0].index]; const f = x && filtre(x); if (f) listeyeGit(f); },
  onHover: (e, secilen) => { const x = secilen[0] && veri[secilen[0].index]; e.native.target.style.cursor = x && filtre(x) ? 'pointer' : 'default'; }});
function ciz(id, ayar) { cizilen[id]?.destroy(); cizilen[id] = new Chart($(id), ayar); }
function cubuk(id, veri, yatay, filtre = () => null) {
  ciz(id, {type: 'bar', data: {labels: veri.map(v => v.ad), datasets: [{label: 'Haber sayısı', data: veri.map(v => v.n),
    backgroundColor: RENK[0], borderRadius: 4, maxBarThickness: 26}]},
    options: {...tiklanir(veri, filtre), interaction: {mode: 'nearest', axis: yatay ? 'y' : 'x', intersect: false}, indexAxis: yatay ? 'y' : 'x', maintainAspectRatio: false, plugins: {legend: {display: false}},
      scales: yatay ? {x: eksen, y: {...duz, ticks: {autoSkip: false}}} : {y: eksen, x: duz}}});
}
function isiHaritasi(veri) {
  const enCok = Math.max(1, ...veri.map(v => v.n)), m = new Map(veri.map(v => [v.gun + '-' + v.saat, v.n]));
  let h = '<span></span>' + [...Array(24).keys()].map(s => `<span class="e">${s}</span>`).join('');
  GUN.forEach((g, i) => { h += `<span class="e">${g}</span>`;
    for (let s = 0; s < 24; s++) { const n = m.get(`${i + 1}-${s}`) || 0;
      const r = n ? TON[Math.min(6, Math.floor(n / enCok * 7))] : BOS;
      h += `<span class="h" style="background:${r}" title="${g} ${String(s).padStart(2, '0')}:00 — ${n} haber"></span>`; } });
  $('isi').innerHTML = h;
  $('isi-aciklama').textContent = `${document.documentElement.dataset.bsTheme === 'dark' ? 'Açık' : 'Koyu'} renk = daha çok haber (en yüksek kutu: ${enCok}). Ayrıntı için kutunun üzerine gelin.`;
}
// Diğer filtrelere göre haberi olmayan seçenekleri kapatır, sayılarını yazar.
function secenekYaz(secenek) {
  Object.entries(secenek).forEach(([ad, liste]) => { const k = $('f-' + ad);
    liste.forEach(x => { const o = k.querySelector(`option[value="${x.id}"]`); if (!o) return;
      o.textContent = `${x.ad} (${x.n})`; o.disabled = !x.n && !o.selected; }); });
}
let istek;
async function yukle() {
  istek?.abort(); istek = new AbortController();   // eski istek geç gelip yeni sonucu ezmesin
  const p = new URLSearchParams([...new FormData($('filtre'))].filter(([, v]) => v));
  history.replaceState(null, '', p.size ? '?' + p : location.pathname);
  $('uyari').className = 'd-none';
  let d;
  try { const y = await fetch('/api/dashboard?' + p, {signal: istek.signal}); d = await y.json(); if (!y.ok) throw new Error(d.hata); }
  catch (e) { if (e.name === 'AbortError') return; $('grafikler').classList.add('d-none'); document.querySelectorAll('.kpi').forEach(x => x.textContent = '—'); $('aralik').textContent = ''; $('uyari').className = 'alert alert-danger'; $('uyari').textContent = e.message || 'Veriler alınamadı.'; return; }
  sonVeri = d; const k = d.kpi; secenekYaz(d.secenek);
  $('k-haber').textContent = tr(k.haber); $('k-kaynak').textContent = tr(k.kaynak);
  $('k-kategori').textContent = tr(k.kategori); $('k-ulke').textContent = tr(k.ulke);
  $('k-kelime').textContent = tr(k.kelime); $('k-lider').textContent = d.lider || '—';
  $('aralik').textContent = k.ilk ? `Gösterilen haberler: ${k.ilk} – ${k.son}` : '';
  $('grafikler').classList.toggle('d-none', !k.haber);
  if (!k.haber) { $('uyari').className = 'alert alert-info'; $('uyari').textContent = 'Bu filtrelere uyan haber yok. Tarih aralığını genişletin veya filtreleri temizleyin.'; return; }

  grafikCiz(d);
}
function grafikCiz(d) {
  renkOku(); const k = d.kpi;
  const et = [], n = [], noktalar = [];
  d.zaman.forEach(z => { if (z.bosluk) { et.push('…'); n.push(null); noktalar.push(null); } et.push(z.etiket); n.push(z.n); noktalar.push(z); });
  $('b-zaman').textContent = d.gunluk ? 'Günlere göre haber sayısı' : 'Aylara göre haber sayısı';
  ciz('g-zaman', {type: 'line', data: {labels: et, datasets: [{label: 'Haber sayısı', data: n, borderColor: RENK[0], backgroundColor: RENK[0],
    borderWidth: 2, pointRadius: et.length > 40 ? 2 : 4, pointHoverRadius: 6, tension: 0}]},
    options: {...tiklanir(noktalar, z => ({bas: z.bas, bit: z.bit})), maintainAspectRatio: false, interaction: {mode: 'index', intersect: false}, plugins: {legend: {display: false}}, scales: {y: eksen, x: duz}}});
  cubuk('g-kategori', d.kategori, false, x => ({kategori: x.id})); cubuk('g-kaynak', d.kaynak, true, x => ({kaynak: x.id})); cubuk('g-kelime', d.kelime, true, x => ({kelime: x.ad}));
  cubuk('g-uzunluk', d.uzunluk.map(u => ({ad: `${u.bas}-${u.bas + 9}`, n: u.n})));

  const ilk = d.ulke.slice(0, 5), kalan = d.ulke.slice(5).reduce((a, u) => a + u.n, 0);
  const pay = kalan ? [...ilk, {ad: 'Diğer', n: kalan}] : ilk;
  ciz('g-ulke', {type: 'doughnut', data: {labels: pay.map(u => u.ad), datasets: [{data: pay.map(u => u.n),
    backgroundColor: pay.map((u, i) => u.ad === 'Diğer' ? GRI : RENK[i]), borderColor: KART, borderWidth: 2}]},
    options: {...tiklanir(pay, x => x.id ? {ulke: x.id} : null), maintainAspectRatio: false, cutout: '58%', plugins: {legend: {position: innerWidth < 700 ? 'bottom' : 'right'},
      tooltip: {callbacks: {label: c => ` ${c.label}: ${tr(c.raw)} (%${(100 * c.raw / k.haber).toFixed(1).replace('.', ',')})`}}}}});

  // Renk kategoriye aittir: ilk 5 kategori numarası sabit renk alır, gerisi "Diğer" olur.
  const ulkeler = d.ulke.map(u => u.ad), bul = (u, f) => d.ulke_kategori.filter(x => x.ulke === u && f(x)).reduce((a, x) => a + x.n, 0);
  const oran = f => ulkeler.map((u, i) => 100 * bul(u, f) / d.ulke[i].n);
  const katlar = [...d.kategori].filter(c => c.id <= 5).sort((a, b) => a.id - b.id)
    .map(c => ({label: c.ad, data: oran(x => x.id === c.id), backgroundColor: RENK[c.id - 1]}));
  if (d.kategori.some(c => c.id > 5)) katlar.push({label: 'Diğer', data: oran(x => x.id > 5), backgroundColor: GRI});
  katlar.forEach(s => Object.assign(s, {borderColor: KART, borderWidth: 1, maxBarThickness: 26}));
  ciz('g-ulkekat', {type: 'bar', data: {labels: ulkeler, datasets: katlar}, options: {indexAxis: 'y', maintainAspectRatio: false,
    plugins: {legend: {position: 'bottom'}, tooltip: {callbacks: {label: c => ` ${c.dataset.label}: %${c.raw.toFixed(1).replace('.', ',')}`}}},
    scales: {x: {...eksen, stacked: true, max: 100, ticks: {callback: v => '%' + v}}, y: {...duz, stacked: true, ticks: {autoSkip: false}}}}});
  isiHaritasi(d.isi);
}
filtreKur($('filtre'), yukle);
document.addEventListener('temadegisti', () => sonVeri?.kpi.haber && grafikCiz(sonVeri));
$('temizle').addEventListener('click', () => { [...$('filtre').elements].forEach(e => { if (e.name) e.value = ''; }); yukle(); });
const ilkP = new URLSearchParams(location.search);
[...$('filtre').elements].forEach(e => { if (e.name && ilkP.has(e.name)) e.value = ilkP.get(e.name); });
yukle();
