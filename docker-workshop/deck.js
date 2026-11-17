(()=>{
'use strict';
const $=s=>document.querySelector(s),data=JSON.parse($('#slide-data').textContent);
const templates=[...document.querySelectorAll('template[data-slide]')];
let current=0,audienceWindow=null,resizeFrame=0,printing=false;
const params=new URLSearchParams(location.search);
document.body.classList.toggle('presenter',params.has('presenter'));
document.body.classList.toggle('audience',params.has('audience'));
function resize(){if(printing)return;const workspace=$('#workspace');let width=workspace.clientWidth;let height=workspace.clientHeight;if(document.body.classList.contains('presenter')){if(innerWidth>900)width-=400;else height=Math.min(height*.55,width*720/1280);}const scale=Math.max(.1,Math.min(width/1280,height/720));const viewport=$('#viewport');viewport.style.width=(1280*scale)+'px';viewport.style.height=(720*scale)+'px';viewport.style.setProperty('--u',scale+'px');}
function go(index,updateHash=true){if(!Number.isFinite(index))return;current=Math.max(0,Math.min(data.length-1,Math.trunc(index)));$('#stage').replaceChildren(templates[current].content.cloneNode(true));$('#counter').textContent=`${current+1} / ${data.length}`;$('#phase-name').textContent=data[current].phase;$('#notes-panel').innerHTML='<h2>'+data[current].title+'</h2>'+data[current].notes;$('#notes-panel').scrollTop=0;$('#progress').style.width=((current+1)/data.length*100)+'%';$('#prev').disabled=current===0;$('#next').disabled=current===data.length-1;document.title=`${current+1}. ${data[current].title} / The Docker Journey`;if(updateHash){try{history.replaceState(null,'','#slide-'+(current+1));}catch{}}if(audienceWindow&&!audienceWindow.closed)audienceWindow.postMessage({type:'workshop-slide',index:current},'*');resize();}
function readHash(){const m=location.hash.match(/^#slide-(\d+)$/);go(m?Number(m[1])-1:0,false);}
function overview(show){$('#overview').hidden=!show;(show?$('#close-overview'):$('#overview-button')).focus();}
function presenter(){document.body.classList.toggle('presenter');$('#presenter-button').setAttribute('aria-pressed',String(document.body.classList.contains('presenter')));resize();}
function zoom(img){const target=$('#image-viewer img');target.src=img.src;target.alt=img.alt;$('#image-viewer').showModal();}
async function fullscreen(){try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen();}catch{}}
$('#prev').onclick=()=>go(current-1);$('#next').onclick=()=>go(current+1);
$('#overview-button').onclick=()=>overview(true);$('#close-overview').onclick=()=>overview(false);
$('#overview-grid').onclick=e=>{const button=e.target.closest('[data-go]');if(button){go(Number(button.dataset.go));overview(false);}};
$('#presenter-button').onclick=presenter;$('#fullscreen').onclick=fullscreen;
$('#audience-button').onclick=()=>{const u=new URL(location.href);u.search='?audience=1';u.hash='slide-'+(current+1);audienceWindow=window.open(u.href,'workshop-audience');};
$('#help-button').onclick=()=>$('#help').hidden=!$('#help').hidden;
$('#stage').onclick=e=>{if(e.target.matches('[data-zoom]'))zoom(e.target);};
$('#stage').onkeydown=e=>{if(e.target.matches('[data-zoom]')&&(e.key==='Enter'||e.key===' ')){e.preventDefault();e.stopPropagation();zoom(e.target);}};
$('#close-image').onclick=()=>$('#image-viewer').close();
addEventListener('keydown',e=>{if(e.target.matches('input,textarea,select')||e.ctrlKey||e.metaKey||e.altKey)return;if(e.key==='Escape'){if($('#image-viewer').open)$('#image-viewer').close();if(!$('#overview').hidden)overview(false);$('#help').hidden=true;document.body.classList.remove('blackout');return;}if($('#image-viewer').open||!$('#overview').hidden)return;if((e.key==='Enter'||e.key===' ')&&e.target.closest('button,a,summary'))return;if(['ArrowRight','ArrowDown','PageDown',' '].includes(e.key)){e.preventDefault();go(current+1);}else if(['ArrowLeft','ArrowUp','PageUp'].includes(e.key)){e.preventDefault();go(current-1);}else if(e.key==='Home'){e.preventDefault();go(0);}else if(e.key==='End'){e.preventDefault();go(data.length-1);}else if(e.key.toLowerCase()==='n')presenter();else if(e.key.toLowerCase()==='g')overview(true);else if(e.key.toLowerCase()==='f')fullscreen();else if(e.key.toLowerCase()==='b')document.body.classList.toggle('blackout');});
addEventListener('message',e=>{if(document.body.classList.contains('audience')&&e.source===window.opener&&e.data?.type==='workshop-slide'&&Number.isInteger(e.data.index))go(e.data.index);});
addEventListener('resize',()=>{cancelAnimationFrame(resizeFrame);resizeFrame=requestAnimationFrame(resize);});
addEventListener('hashchange',readHash);
addEventListener('beforeprint',()=>{printing=true;$('#stage').replaceChildren();const fragment=document.createDocumentFragment();templates.forEach(t=>fragment.append(t.content.cloneNode(true)));$('#print-slides').replaceChildren(fragment);});
addEventListener('afterprint',()=>{printing=false;$('#print-slides').replaceChildren();go(current,false);});
$('#presenter-button').setAttribute('aria-pressed',String(document.body.classList.contains('presenter')));
readHash();window.workshop={go,resize,get current(){return current;}};
})();
