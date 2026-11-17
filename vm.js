(() => {
  const links = [...document.querySelectorAll('#toc a[href^="#c"]')];
  const targets = links.map(link => document.getElementById(link.hash.slice(1)));
  let pending = false;
  function updateSection() {
    let current = -1;
    targets.forEach((target, i) => {if (target.getBoundingClientRect().top <= 170) current = i;});
    links.forEach((link, i) => {
      link.classList.toggle('active', i === current);
      if (i === current) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
    pending = false;
  }
  links.forEach(link => link.addEventListener('click', () => {
    document.querySelector('#nav-content').classList.remove('open');
    document.querySelector('#menu').setAttribute('aria-expanded', 'false');
  }));
  addEventListener('scroll', () => {if (!pending) {pending = true;requestAnimationFrame(updateSection);}},{passive:true});
  addEventListener('resize', updateSection);
  updateSection();
})();
