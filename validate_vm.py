"""Audit Chapter 5's shared source, diagrams, navigation and responsive reading page."""
import html
import json
import re
import subprocess
import tempfile
from pathlib import Path
from validate_tutorial import Audit

ROOT = Path(__file__).parent
QA = r'''
(async()=>{
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const checks=[]; const check=(name,value)=>checks.push({name,pass:!!value});
check('one page title',$$('h1').length===1);
check('28 section headings',$$('h2[id^="c05-s"]').length===28);
check('28 section navigation links',$$('#toc a').length===28);
check('28 outline links',$$('.vm-outline a').length===28);
check('seven architecture diagrams',$$('.vm-figure').length===7);
check('all section links resolve',$$('a[href^="#"]').every(a=>document.getElementById(a.hash.slice(1))));
check('adjacent chapters',$$('.page-turns a').length===2);
$('#theme').click();check('dark theme',document.body.classList.contains('dark'));$('#theme').click();
$('#menu').click();check('menu opens',$('#menu').getAttribute('aria-expanded')==='true');
$('#toc a').click();check('section selection closes menu',$('#menu').getAttribute('aria-expanded')==='false');
let copied=null;Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>{copied=text;}},configurable:true});
$('.copy').click();await new Promise(resolve=>setTimeout(resolve,10));
check('copy preserves command',copied===$('.codebox pre code').textContent);
check('no horizontal overflow',document.documentElement.scrollWidth<=innerWidth+1);
check('no script errors',!(window.__qaErrors||[]).length);
document.documentElement.style.scrollBehavior='auto';window.scrollTo(0,0);
const report=document.createElement('pre');report.id='qa-results';report.hidden=true;report.textContent=JSON.stringify({width:innerWidth,checks,errors:window.__qaErrors||[]});document.body.append(report);
})();
'''

def main():
    source=(ROOT/'virtual-machines.md').read_text()
    standalone=(ROOT/'foundations/05-virtual-machines-deep-dive.html').read_text()
    main_document=(ROOT/'docker-tutorial.html').read_text()
    assert len(re.findall(r'^## ',source,re.M))==28
    assert '{{VM_' not in standalone and '{{VM_' not in main_document
    audit=Audit();audit.feed(standalone)
    assert len(audit.ids)==len(set(audit.ids)) and not audit.external_assets
    for i in range(1,29):
        assert f'id="c05-s{i}"' in main_document and f'id="c05-s{i}"' in standalone
    main_audit=Audit();main_audit.feed(main_document)
    assert all(code in main_audit.code for code in audit.code)
    report={'sections':28,'diagrams':7,'shared_code_listings_match':True,'browser':[]}
    chrome='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
    for label,size in [('desktop','1440,1100'),('mobile','500,1100')]:
        with tempfile.TemporaryDirectory(prefix='docker-vm-qa-',dir='/private/tmp') as folder:
            document=standalone.replace('<head>','<head><script>window.__qaErrors=[];addEventListener("error",e=>window.__qaErrors.push(e.message));</script>')
            document=document.replace('</body>','<script>'+QA+'</script></body>')
            path=Path(folder)/'qa.html';path.write_text(document)
            result=subprocess.run([chrome,'--headless','--disable-gpu','--no-first-run','--no-default-browser-check','--user-data-dir='+folder+'/profile','--window-size='+size,'--hide-scrollbars','--virtual-time-budget=1500','--screenshot=/private/tmp/docker-vm-'+label+'.png','--dump-dom',path.as_uri()],capture_output=True,text=True,timeout=40)
            assert result.returncode==0,result.stderr[-1500:]
            match=re.search(r'<pre id="qa-results"[^>]*>(.*?)</pre>',result.stdout,re.S)
            assert match,'No browser report'
            data=json.loads(html.unescape(match[1]));data['view']=label
            assert all(c['pass'] for c in data['checks']),data
            report['browser'].append(data)
    (ROOT/'vm-validation-report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    main()
