// Silme gibi geri alınamayan formlarda onay ister.
document.addEventListener('submit', e => {
  const m = e.target.dataset.onay;
  if (m && !confirm(m)) { e.preventDefault(); return; }
  const b = e.target.querySelector('[data-bekle]');
  if (b) { b.disabled = true; b.textContent = b.dataset.bekle; }
});
// Karanlık / aydınlık görünüm. Seçim tarayıcıda hatırlanır.
document.getElementById('tema').addEventListener('click', () => {
  const kok = document.documentElement, yeni = kok.dataset.bsTheme === 'dark' ? 'light' : 'dark';
  kok.dataset.bsTheme = yeni;
  try { localStorage.setItem('tema', yeni); } catch (e) {}
  document.dispatchEvent(new Event('temadegisti'));
});
