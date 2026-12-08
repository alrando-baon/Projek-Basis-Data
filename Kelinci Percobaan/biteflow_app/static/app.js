// Interaksi kecil di sisi browser. Tidak ada logika bisnis di sini.
(function () {
  // pesan hasil proses hilang sendiri
  document.querySelectorAll('.toast').forEach(function (t) {
    setTimeout(function () { t.remove(); }, 5200);
  });

  // pertahankan posisi gulir daftar menu setelah menambah item
  var grid = document.querySelector('.grid-menu');
  if (grid) {
    var kunci = 'bf-scroll';
    var simpan = sessionStorage.getItem(kunci);
    if (simpan) { window.scrollTo(0, parseInt(simpan, 10)); sessionStorage.removeItem(kunci); }
    grid.addEventListener('submit', function () { sessionStorage.setItem(kunci, window.scrollY); });
  }

  // tombol uang pas
  var pas = document.querySelector('[data-pas]');
  if (pas) {
    pas.addEventListener('click', function () {
      var input = document.querySelector('input[name=uang_diterima]');
      input.value = pas.getAttribute('data-pas');
      input.focus();
    });
  }
})();
