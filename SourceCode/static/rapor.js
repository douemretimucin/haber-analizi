// Raporun grafiği: tabloyla aynı verileri çizer.
const kutu = document.getElementById('g-rapor');
if (kutu) {
  const v = JSON.parse(document.getElementById('rapor-veri').textContent); let g;
  const ciz = () => { g?.destroy(); const c = getComputedStyle(document.documentElement), r = ad => c.getPropertyValue('--' + ad).trim();
    Chart.defaults.font.family = getComputedStyle(document.body).fontFamily; Chart.defaults.color = r('soluk');
    const sayi = {grid: {color: r('izgara')}, border: {display: false}, beginAtZero: true, ticks: {precision: 0}}, ad = {grid: {display: false}, ticks: {autoSkip: v.zaman}};
    g = new Chart(kutu, {type: 'bar', data: {labels: v.etiket, datasets: [{label: 'Haber sayısı', data: v.n, backgroundColor: r('g1'), borderRadius: 4, maxBarThickness: 26}]},
      options: {animation: false, indexAxis: v.zaman ? 'x' : 'y', maintainAspectRatio: false, plugins: {legend: {display: false}}, scales: v.zaman ? {y: sayi, x: ad} : {x: sayi, y: ad}}}); };
  ciz(); document.addEventListener('temadegisti', ciz);
}
