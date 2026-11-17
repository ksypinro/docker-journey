(() => {
  'use strict';
  const $ = s => document.querySelector(s);
  const $$ = s => [...document.querySelectorAll(s)];
  const storage = {get(k, fallback) {try {return JSON.parse(localStorage.getItem(k)) ?? fallback;} catch {return fallback;}},set(k,v) {try {localStorage.setItem(k,JSON.stringify(v));} catch {}}};
  let toastTimer;
  function toast(message) {$('#toast').textContent=message;$('#toast').classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').classList.remove('show'),2200);}
  function theme(dark) {document.body.classList.toggle('dark',dark);$('#theme').textContent=dark?'Light mode':'Dark mode';$('#theme').setAttribute('aria-label',dark?'Switch to light theme':'Switch to dark theme');storage.set('docker-journey-theme',dark);}
  theme(storage.get('docker-journey-theme',false));
  $('#theme').addEventListener('click',()=>theme(!document.body.classList.contains('dark')));
  $('#print').addEventListener('click',()=>window.print());
  let previouslyOpen=[];
  addEventListener('beforeprint',()=>{previouslyOpen=$$('details').map(d=>d.open);$$('details').forEach(d=>d.open=true);});
  addEventListener('afterprint',()=>$$('details').forEach((d,i)=>d.open=previouslyOpen[i]??false));
  $('#menu').addEventListener('click',()=>{const open=$('#nav-content').classList.toggle('open');$('#menu').setAttribute('aria-expanded',String(open));});
  $$('#toc a').forEach(a=>a.addEventListener('click',()=>{$('#nav-content').classList.remove('open');$('#menu').setAttribute('aria-expanded','false');}));
  const chapters=$$('.chapter');
  const links=$$('#toc a');
  const searchIndex=chapters.map(s=>s.textContent.toLowerCase());
  function search() {const term=$('#search').value.trim().toLowerCase();let count=0;links.forEach((a,i)=>{const match=!term||searchIndex[i].includes(term);a.hidden=!match;if(match)count++;});$$('.nav-group').forEach(g=>g.hidden=Boolean(term));$('#search-status').textContent=term?`${count} matching chapter${count===1?'':'s'} · Enter to open first`:'';}
  $('#search').addEventListener('input',search);
  $('#search').addEventListener('keydown',e=>{if(e.key==='Enter'){const first=links.find(a=>!a.hidden);if(first)first.click();}if(e.key==='Escape'){$('#search').value='';search();}});
  $('#clear-search').addEventListener('click',()=>{$('#search').value='';search();$('#search').focus();});
  let completed=new Set(storage.get('docker-journey-complete',[]));
  function syncCompletion(){const count=chapters.filter(s=>completed.has(s.dataset.num)).length;$('#completion-label').textContent=`${count} / 28 completed`;$('#completion-progress').value=count;$$('.complete').forEach(b=>{const done=completed.has(b.dataset.num);b.setAttribute('aria-pressed',String(done));b.textContent=done?'✓ Chapter completed':'Mark chapter complete';});links.forEach(a=>a.classList.toggle('done',completed.has(a.dataset.chapter)));storage.set('docker-journey-complete',[...completed]);}
  $$('.complete').forEach(b=>b.addEventListener('click',()=>{completed.has(b.dataset.num)?completed.delete(b.dataset.num):completed.add(b.dataset.num);syncCompletion();}));
  $('#reset-progress').addEventListener('click',()=>{completed.clear();syncCompletion();toast('Reading progress reset');});syncCompletion();
  let scrollPending=false;
  function scrollUpdate(){const total=document.documentElement.scrollHeight-innerHeight;$('#reading-progress').style.width=`${total>0?Math.min(100,scrollY/total*100):0}%`;let current=null;for(const s of chapters){if(s.getBoundingClientRect().top<=170)current=s.id;else break;}links.forEach(a=>{const active=a.hash==='#'+current;a.classList.toggle('active',active);if(active)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');});scrollPending=false;}
  addEventListener('scroll',()=>{if(!scrollPending){scrollPending=true;requestAnimationFrame(scrollUpdate);}},{passive:true});addEventListener('resize',scrollUpdate);scrollUpdate();
  $$('.copy').forEach(button=>button.addEventListener('click',async()=>{const content=button.closest('.codebox').querySelector('pre code').textContent;try{if(!navigator.clipboard)throw Error('fallback');await navigator.clipboard.writeText(content);toast('Code copied');}catch{const area=document.createElement('textarea');area.value=content;area.style.position='fixed';area.style.left='-10000px';document.body.append(area);area.select();let copied=false;try{copied=document.execCommand('copy');}catch{}area.remove();button.focus();toast(copied?'Code copied':'Select the code and copy with your keyboard');}}));
  const cacheMessages={app:'A source-only edit leaves the dependency inputs unchanged. Only the application copy needs new output in this simplified graph.',deps:'A dependency-manifest change invalidates its copy and the dependent package build/install output. The base can still be reused.',base:'A changed base changes the foundation of both stages. Dependent outputs need to be rebuilt or resolved from a cache matching the new base.'};
  function cacheUpdate(){const choice=$('#cache-change').value;const start={app:3,deps:1,base:0}[choice];$$('#cache-steps li').forEach((li,i)=>{li.classList.toggle('rebuild',i>=start);li.querySelector('span').textContent=i>=start?'Rebuild':'Reuse';});$('#cache-explanation').textContent=cacheMessages[choice];}
  $('#cache-change').addEventListener('change',cacheUpdate);cacheUpdate();
  function score() {const checked=$$('.question[data-checked]');const correct=checked.filter(q=>q.dataset.correct==='true').length;$('#quiz-score').textContent=`${checked.length} of 10 checked · ${correct} correct`;}
  $$('.check-answer').forEach(button=>button.addEventListener('click',()=>{const question=button.closest('.question');const selected=question.querySelector('input:checked');const feedback=question.querySelector('.feedback');if(!selected){feedback.textContent='Choose an answer first.';return;}const correct=selected.value===question.dataset.answer;question.dataset.checked='true';question.dataset.correct=String(correct);feedback.className='feedback '+(correct?'correct':'incorrect');feedback.textContent=correct?'Correct. Read the explanation to check your reasoning.':'Not quite. Read the explanation, then try again.';question.querySelector('details').open=true;score();}));
  $$('.question input').forEach(input=>input.addEventListener('change',()=>{const question=input.closest('.question');delete question.dataset.checked;delete question.dataset.correct;question.querySelector('.feedback').textContent='';score();}));
  $('#quiz-reset').addEventListener('click',()=>{$$('.question').forEach(q=>{q.querySelectorAll('input').forEach(i=>i.checked=false);q.querySelector('.feedback').textContent='';q.querySelector('details').open=false;delete q.dataset.checked;delete q.dataset.correct;});score();});
})();
