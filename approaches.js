(() => {
  'use strict';
  const $ = selector => document.querySelector(selector);
  let dark = false;
  try {dark = JSON.parse(localStorage.getItem('docker-journey-theme')) === true;} catch {}
  function setTheme(value) {
    dark = value;
    document.body.classList.toggle('dark', dark);
    $('#theme').textContent = dark ? 'Light mode' : 'Dark mode';
    $('#theme').setAttribute('aria-label', dark ? 'Switch to light theme' : 'Switch to dark theme');
    try {localStorage.setItem('docker-journey-theme', JSON.stringify(dark));} catch {}
  }
  setTheme(dark);
  $('#theme').addEventListener('click', () => setTheme(!dark));
  $('#print').addEventListener('click', () => window.print());
  $('#menu').addEventListener('click', () => {
    const open = $('#nav-content').classList.toggle('open');
    $('#menu').setAttribute('aria-expanded', String(open));
  });
  let pending = false;
  function updateProgress() {
    const distance = document.documentElement.scrollHeight - innerHeight;
    $('#reading-progress').style.width = `${distance > 0 ? Math.min(100, scrollY / distance * 100) : 0}%`;
    pending = false;
  }
  addEventListener('scroll', () => {if (!pending) {pending = true; requestAnimationFrame(updateProgress);}}, {passive:true});
  addEventListener('resize', updateProgress);
  updateProgress();
  let timer;
  function notify(message) {
    $('#toast').textContent = message;
    $('#toast').classList.add('show');
    clearTimeout(timer);
    timer = setTimeout(() => $('#toast').classList.remove('show'), 2200);
  }
  document.querySelectorAll('.copy').forEach(button => button.addEventListener('click', async () => {
    const code = button.closest('.codebox').querySelector('pre code').textContent;
    try {
      if (!navigator.clipboard) throw Error('Clipboard unavailable');
      await navigator.clipboard.writeText(code);
      notify('Code copied');
    } catch {
      const area = document.createElement('textarea');
      area.value = code;
      area.style.position = 'fixed';
      area.style.left = '-10000px';
      document.body.append(area);
      area.select();
      let copied = false;
      try {copied = document.execCommand('copy');} catch {}
      area.remove(); button.focus();
      notify(copied ? 'Code copied' : 'Select the code and copy with your keyboard');
    }
  }));
})();
