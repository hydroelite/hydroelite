/* HydroElite — JS mínimo: menú móvil y recordar el idioma elegido. Sin dependencias, sin cookies, sin rastreo. */
(function () {
  document.documentElement.classList.add('js');
  var btn = document.getElementById('burger'), nav = document.getElementById('nav');
  if (btn && nav) {
    var set = function (open) {
      nav.classList.toggle('open', open);
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    };
    btn.addEventListener('click', function () { set(!nav.classList.contains('open')); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && nav.classList.contains('open')) { set(false); btn.focus(); }
    });
    nav.addEventListener('click', function (e) { if (e.target.closest('a')) set(false); });
  }
  // La elección manual de idioma se recuerda solo en este navegador (almacenamiento local, no cookie, sin envío a ningún servidor).
  document.addEventListener('click', function (e) {
    var a = e.target.closest('[data-lang]');
    if (!a) return;
    try { localStorage.setItem('he-lang', a.getAttribute('data-lang')); } catch (err) {}
  });
})();
