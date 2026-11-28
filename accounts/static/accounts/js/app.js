// Show / hide password toggle on the login page
(function () {
  var btn = document.querySelector('.reveal');
  var pw = document.getElementById('id_password');
  if (!btn || !pw) return;
  btn.addEventListener('click', function () {
    var show = pw.type === 'password';
    pw.type = show ? 'text' : 'password';
    btn.setAttribute('aria-pressed', String(show));
    btn.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
    btn.querySelector('.eye-open').hidden = show;
    btn.querySelector('.eye-off').hidden = !show;
  });
})();
