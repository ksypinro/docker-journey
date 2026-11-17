"""Check the separate Chapter 4 pages and their portable archive."""
import html
import json
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

from build_tutorial import load_approaches
from validate_tutorial import Audit

ROOT = Path(__file__).parent

PAGE_QA = r'''
(async () => {
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const checks=[];const check=(name,result)=>checks.push({name,pass:!!result});
check('one page title',$$('h1').length===1);
check('nine approach links',$$('#toc a').length===9);
check('correct selected page',$$('#toc a[aria-current="page"]').length===1 && $('#toc a[aria-current="page"]').textContent.includes('EXPECTED_TITLE'));
check('working outline',$$('.page-outline a').length>=7 && $$('.page-outline a').every(a=>document.getElementById(a.hash.slice(1))));
check('detailed pros and cons',$$('h2').some(h=>h.textContent.includes('Advantages')) && $$('h2').some(h=>h.textContent.includes('Disadvantages')));
check('previous and next navigation',$$('.page-turns a').length===2);
$('#theme').click();check('theme control',document.body.classList.contains('dark'));$('#theme').click();
$('#menu').click();check('mobile navigation opens',$('#menu').getAttribute('aria-expanded')==='true');$('#menu').click();
let copied=null;
Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>{copied=text;}},configurable:true});
$('.copy').click();await new Promise(resolve=>setTimeout(resolve,0));
check('copy preserves source',copied===$('.codebox pre code').textContent);
check('no horizontal overflow',document.documentElement.scrollWidth<=innerWidth+1);
check('no script errors',!(window.__qaErrors||[]).length);
const report=document.createElement('pre');report.id='qa-results';report.hidden=true;report.textContent=JSON.stringify({width:innerWidth,checks,errors:window.__qaErrors||[]});document.body.append(report);
})();
'''


def main():
    pages = load_approaches()
    assert len(pages) == 9
    files = [ROOT / 'docker-tutorial.html'] + sorted((ROOT / 'foundations').glob('*.html')) + sorted((ROOT / 'core').glob('*.html'))
    audits = {}
    for file in files:
        audit = Audit(); audit.feed(file.read_text())
        assert len(audit.ids) == len(set(audit.ids)), file
        assert not audit.external_assets, file
        audits[file.resolve()] = audit
    local_links = 0
    for file, audit in audits.items():
        for href in audit.links:
            parsed = urlsplit(href)
            if parsed.scheme or parsed.netloc:
                continue
            target = (file.parent / unquote(parsed.path)).resolve() if parsed.path else file
            assert target.is_file(), (file, href)
            if parsed.fragment:
                assert unquote(parsed.fragment) in audits[target].ids, (file, href)
            local_links += 1
    for page in pages:
        body = page['body']
        assert len(re.findall(r'\b[\w-]+\b', body)) >= 800, page['title']
        assert '## Advantages' in body and '## Disadvantages' in body
        assert '```' in body and 'https://' in body
    archive_path = ROOT / 'docker-tutorial-complete.zip'
    with zipfile.ZipFile(archive_path) as archive:
        assert archive.testzip() is None
        for file in files + [ROOT / 'docker-lab.zip']:
            assert archive.read(str(file.relative_to(ROOT))) == file.read_bytes()
        with tempfile.TemporaryDirectory(prefix='docker-offline-check-', dir='/private/tmp') as folder:
            archive.extractall(folder)
            for file in files:
                extracted = Path(folder) / file.relative_to(ROOT)
                audit = audits[file.resolve()]
                for href in audit.links:
                    parsed = urlsplit(href)
                    if not parsed.scheme and not parsed.netloc and parsed.path:
                        assert (extracted.parent / unquote(parsed.path)).is_file(), href
    report = {'pages': 9, 'local_links_verified': local_links, 'self_contained_pages': True, 'zip_roundtrip': True, 'all_pages_have_detailed_content': True, 'browser': []}
    chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
    for page, label, size in [(pages[0], 'desktop', '1440,1100'), (pages[-1], 'mobile', '500,1100')]:
        with tempfile.TemporaryDirectory(prefix='docker-approaches-qa-', dir='/private/tmp') as folder:
            document = (ROOT / 'foundations' / page['filename']).read_text()
            document = document.replace('<head>', '<head><script>window.__qaErrors=[];addEventListener("error",e=>window.__qaErrors.push(e.message));</script>')
            document = document.replace('</body>', '<script>' + PAGE_QA.replace('EXPECTED_TITLE', page['title']) + '</script></body>')
            path = Path(folder) / 'qa.html'; path.write_text(document)
            result = subprocess.run([chrome, '--headless', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--user-data-dir='+folder+'/profile', '--window-size='+size, '--hide-scrollbars', '--virtual-time-budget=1500', '--screenshot=/private/tmp/docker-approaches-'+label+'.png', '--dump-dom', path.as_uri()], text=True, capture_output=True, timeout=40)
            assert result.returncode == 0, result.stderr[-1500:]
            match = re.search(r'<pre id="qa-results"[^>]*>(.*?)</pre>', result.stdout, re.S)
            assert match, 'Browser did not produce a report'
            data = json.loads(html.unescape(match[1])); data['view'] = label
            assert all(check['pass'] for check in data['checks']), data
            report['browser'].append(data)
    (ROOT / 'approaches-validation-report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
