// Filtre formlarının ortak davranışı.
// Kutudan seçim yapınca hemen, tarih yazınca yazma bitince, metinde Enter'a basınca uygulanır.
function filtreKur(form, uygula) {
  let bekle;
  const sonra = ms => { clearTimeout(bekle); bekle = setTimeout(uygula, ms); };
  const tarihTamam = () => ['bas', 'bit'].every(ad => {
    const e = form.elements[ad]; return !e || (e.validity.valid && (!e.value || +e.value.slice(0, 4) >= 2000)); });
  form.addEventListener('submit', e => {
    if (e.submitter && e.submitter.name === 'bicim') return;      // CSV indirme: form olağan biçimde gider
    e.preventDefault(); clearTimeout(bekle); if (tarihTamam()) uygula(); });
  form.addEventListener('change', e => {
    if (e.target.type === 'date') { if (tarihTamam()) sonra(600); } else sonra(0); });
  const yaz = d => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  form.addEventListener('click', e => {
    const b = e.target.closest('[data-donem],[data-son]'); if (!b) return;
    if (b.dataset.donem) [form.elements.bas.value, form.elements.bit.value] = b.dataset.donem.split('|');
    else { const d = new Date(); form.elements.bit.value = yaz(d); d.setDate(d.getDate() - b.dataset.son + 1); form.elements.bas.value = yaz(d); }
    uygula(); });
}
// Boş alanları adrese yazmadan sayfayı yeni filtrelerle açar (haber listesi ve raporlar).
const sayfaFormu = document.querySelector('form[data-sayfa-filtre]');
if (sayfaFormu) filtreKur(sayfaFormu, () => {
  const p = new URLSearchParams([...new FormData(sayfaFormu)].filter(([, v]) => v.trim()));
  location.search = p.toString(); });
