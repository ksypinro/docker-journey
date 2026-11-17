"""Check shared chapter content, shell syntax, offline diagrams, and reading UI."""
import html
import json
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path
from validate_tutorial import Audit

ROOT = Path(__file__).parent
CHAPTERS = [(11, 'networking.md', '11-networking-deep-dive.html', 'net', 34),
            (12, 'storage.md', '12-storage-deep-dive.html', 'st', 36)]
QA = r'''
(async()=>{
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const checks=[]; const check=(name,value)=>checks.push({name,pass:!!value});
check('one page title',$$('h1').length===1);
check('all section headings',$$('h2[id^="cCHAPTER-s"]').length===SECTIONS);
check('all section navigation links',$$('#toc a').length===SECTIONS);
check('all outline links',$$('.KIND-outline a').length===SECTIONS);
check('twelve architecture diagrams',$$('.KIND-figure').length===12);
check('all section links resolve',$$('a[href^="#"]').every(a=>document.getElementById(a.hash.slice(1))));
check('adjacent chapters',$$('.page-turns a').length===2);
$('#theme').click();check('dark theme',document.body.classList.contains('dark'));$('#theme').click();
$('#menu').click();check('menu opens',$('#menu').getAttribute('aria-expanded')==='true');
$('#toc a').click();check('section selection closes menu',$('#menu').getAttribute('aria-expanded')==='false');
let copied=null;Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>{copied=text;}},configurable:true});
$('.copy').click();await new Promise(resolve=>setTimeout(resolve,10));
check('copy preserves listing',copied===$('.codebox pre code').textContent);
check('no horizontal overflow',document.documentElement.scrollWidth<=innerWidth+1);
check('no script errors',!(window.__qaErrors||[]).length);
document.documentElement.style.scrollBehavior='auto';window.scrollTo(0,0);
const report=document.createElement('pre');report.id='qa-results';report.hidden=true;report.textContent=JSON.stringify({width:innerWidth,checks,errors:window.__qaErrors||[]});document.body.append(report);
})();
'''


def main():
    main_document=(ROOT/'docker-tutorial.html').read_text()
    main_audit=Audit();main_audit.feed(main_document)
    reports=[]
    for chapter, source_name, filename, kind, sections in CHAPTERS:
        source=(ROOT/source_name).read_text()
        standalone=(ROOT/'core'/filename).read_text()
        assert len(re.findall(r'^## ',source,re.M))==sections
        snippets=re.findall(r'```sh\n(.*?)```',source,re.S)
        for code in snippets:
            result=subprocess.run(['sh','-n'],input=code,text=True,capture_output=True)
            assert result.returncode==0,result.stderr
        assert not re.search(r'\{\{(?:NET|ST)_[A-Z_]+\}\}',standalone+main_document)
        audit=Audit();audit.feed(standalone)
        assert len(audit.ids)==len(set(audit.ids)) and not audit.external_assets
        for i in range(1,sections+1):
            assert f'id="c{chapter:02}-s{i}"' in standalone
            assert f'id="c{chapter:02}-s{i}"' in main_document
        assert all(code in main_audit.code for code in audit.code)
        figures=re.findall(r'<figure class="diagram ct-figure '+kind+r'-figure">.*?</figure>',standalone,re.S)
        assert len(figures)==12 and all(figure in main_document for figure in figures)
        with zipfile.ZipFile(ROOT/'docker-tutorial-complete.zip') as archive:
            assert archive.read('core/'+filename)==(ROOT/'core'/filename).read_bytes()
        qa=QA.replace('CHAPTER',str(chapter)).replace('SECTIONS',str(sections)).replace('KIND',kind)
        report={'chapter':chapter,'sections':sections,'diagrams':12,'shell_blocks_syntax_checked':len(snippets),'shared_content_matches':True,'browser':[]}
        chrome='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
        for label,size in [('desktop','1440,1100'),('mobile','500,1100')]:
            with tempfile.TemporaryDirectory(prefix='docker-io-qa-',dir='/private/tmp') as folder:
                document=standalone.replace('<head>','<head><script>window.__qaErrors=[];addEventListener("error",e=>window.__qaErrors.push(e.message));</script>')
                document=document.replace('</body>','<script>'+qa+'</script></body>')
                path=Path(folder)/'qa.html';path.write_text(document)
                result=subprocess.run([chrome,'--headless','--disable-gpu','--no-first-run','--no-default-browser-check','--user-data-dir='+folder+'/profile','--window-size='+size,'--hide-scrollbars','--virtual-time-budget=1500','--screenshot=/private/tmp/docker-'+kind+'-'+label+'.png','--dump-dom',path.as_uri()],capture_output=True,text=True,timeout=40)
                assert result.returncode==0,result.stderr[-1500:]
                match=re.search(r'<pre id="qa-results"[^>]*>(.*?)</pre>',result.stdout,re.S)
                assert match,'No browser report'
                data=json.loads(html.unescape(match[1]));data['view']=label
                assert all(check['pass'] for check in data['checks']),data
                report['browser'].append(data)
        reports.append(report)
    (ROOT/'network-storage-validation-report.json').write_text(json.dumps(reports,indent=2))
    print(json.dumps(reports,indent=2))


if __name__=='__main__':
    main()
