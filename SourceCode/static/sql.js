const $ = id => document.getElementById(id);
let secili = null;
const SORGULAR = JSON.parse($('sorgu-veri').textContent), SEC = JSON.parse($('secenek-veri').textContent);
function el(ad, ozellik = {}, metin) { const e = Object.assign(document.createElement(ad), ozellik); if (metin != null) e.textContent = metin; return e; }

function sec(no) {
  secili = SORGULAR[no - 1]; const q = secili;
  document.querySelectorAll('[data-no]').forEach(b => b.classList.toggle('active', +b.dataset.no === no));
  $('ad').textContent = `${q.no}. ${q.ad}`; $('amac').textContent = q.amac;
  $('teknik').replaceChildren(...q.teknik.split(', ').map(t => el('span', {className: 'badge text-bg-light border me-1 mb-1'}, t)));
  $('kod').textContent = q.sql; $('sonuc-alani').classList.add('d-none'); $('hata').classList.add('d-none');
  $('parametreler').replaceChildren(...q.parametreler.map(([ad, etiket, tur, vars]) => {
    const kutu = el('div', {className: 'col-sm-6 col-lg-3'}), id = 'p-' + ad;
    const lbl = el('label', {className: 'form-label kucuk mb-1', htmlFor: id}, etiket); let g;
    if (tur === 'kategori' || tur === 'kaynak') {
      g = el('select', {className: 'form-select form-select-sm', name: ad, id});
      SEC[tur].forEach(s => g.append(el('option', {value: s, selected: s === vars}, s)));
    } else g = el('input', {className: 'form-control form-control-sm', name: ad, id, value: vars, required: true,
      type: tur === 'int' ? 'number' : tur === 'date' ? 'date' : 'text', ...(tur === 'int' ? {min: 1, max: 1000} : tur === 'date' ? {min: '2000-01-01', max: '2100-12-31'} : {})});
    kutu.append(lbl, g); return kutu;
  }));
  $('donem').classList.toggle('d-none', !['bas', 'bit'].every(ad => q.parametreler.some(p => p[0] === ad)));
  history.replaceState(null, '', '#' + no);
}
function yaz(v, sutun) {
  if (v === null) return '—';
  if (typeof v === 'number' && !/_id$|^sira$/.test(sutun)) return v.toLocaleString('tr-TR');
  return String(v);
}
// Parametre değişince eski sonuç gizlenir; ekrandaki tablo hep yazılan parametrelere aittir.
$('form').addEventListener('input', () => { $('sonuc-alani').classList.add('d-none'); $('hata').classList.add('d-none'); $('kod').textContent = secili.sql; });
$('form').addEventListener('submit', async e => {
  e.preventDefault(); $('hata').classList.add('d-none'); $('calistir').disabled = true;
  try {
    const y = await fetch(`/api/sorgu/${secili.no}?` + new URLSearchParams(new FormData($('form')))), d = await y.json();
    if (!y.ok) throw new Error(d.hata);
    $('kayit').textContent = `${d.kayit_sayisi} kayıt bulundu`; $('kod').textContent = d.calisan_sql;
    const bas = el('tr'); d.sutunlar.forEach((s, i) => bas.append(el('th', {className: d.satirlar.some(r => typeof r[i] === 'number') ? 'sayi' : ''}, s)));
    $('baslik').replaceChildren(bas);
    $('govde').replaceChildren(...d.satirlar.map(r => { const t = el('tr');
      r.forEach((v, i) => t.append(el('td', {className: typeof v === 'number' ? 'sayi' : ''}, yaz(v, d.sutunlar[i])))); return t; }));
    $('bos').classList.toggle('d-none', d.kayit_sayisi > 0); $('sonuc-alani').classList.remove('d-none');
  } catch (x) { $('sonuc-alani').classList.add('d-none'); $('hata').textContent = x.message || 'Sorgu çalıştırılamadı.'; $('hata').classList.remove('d-none'); }
  $('calistir').disabled = false;
});
// Dönem düğmesi tarihleri doldurur ve sorguyu çalıştırır.
document.querySelectorAll('[data-donem]').forEach(b => b.addEventListener('click', () => {
  [$('p-bas').value, $('p-bit').value] = b.dataset.donem.split('|'); $('form').requestSubmit(); }));
document.querySelectorAll('[data-no]').forEach(b => b.addEventListener('click', () => sec(+b.dataset.no)));
sec(Math.min(SORGULAR.length, Math.max(1, parseInt(location.hash.slice(1)) || 1)));
