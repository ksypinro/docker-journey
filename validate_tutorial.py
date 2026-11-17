"""Verify artifact structure, archive contents, and real-browser interactions."""
import base64
import html
import io
import json
import re
import subprocess
import tempfile
import zipfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).parent


class Audit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.links = []
        self.external_assets = []
        self.code = []
        self.in_pre = False
        self.current = ''

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.append(a['id'])
        if tag == 'a':
            self.links.append(a.get('href', ''))
        if tag in ('script', 'img', 'link') and (a.get('src', '').startswith('http') or a.get('href', '').startswith('http')):
            self.external_assets.append(a)
        if tag == 'pre':
            self.in_pre = True
            self.current = ''

    def handle_endtag(self, tag):
        if tag == 'pre':
            self.code.append(self.current)
            self.in_pre = False

    def handle_data(self, data):
        if self.in_pre:
            self.current += data


QA_JS = r'''
(() => {
const results=[];const $=s=>document.querySelector(s);const $$=s=>[...document.querySelectorAll(s)];
function check(name,test){results.push({name,pass:!!test});}
check('28 chapters',$$('.chapter').length===28);
check('28 navigation links',$$('#toc a').length===28);
check('offline lab download',$('.download').href.startsWith('data:application/zip;base64,'));
$('#search').value='service_healthy';$('#search').dispatchEvent(new Event('input'));
check('full text search',!$('#toc a[data-chapter="13"]').hidden && $('#toc a[data-chapter="01"]').hidden);
$('#search').value='term-that-does-not-exist-93278';$('#search').dispatchEvent(new Event('input'));
check('empty search result',$$('#toc a:not([hidden])').length===0 && $('#search-status').textContent.includes('0 matching'));
$('#clear-search').click();check('search clear',$$('#toc a:not([hidden])').length===28);
$('#theme').click();check('dark theme',document.body.classList.contains('dark'));$('#theme').click();
$('#reset-progress').click();$('.complete').click();check('completion tracking',$('#completion-progress').value===1 && $('.complete').getAttribute('aria-pressed')==='true');$('#reset-progress').click();
$('#cache-change').value='deps';$('#cache-change').dispatchEvent(new Event('change'));check('cache dependency scenario',$$('#cache-steps li.rebuild').length===3);
$('#cache-change').value='base';$('#cache-change').dispatchEvent(new Event('change'));check('cache base scenario',$$('#cache-steps li.rebuild').length===4);
$('#cache-change').value='app';$('#cache-change').dispatchEvent(new Event('change'));
const q=$('.question');q.querySelector('.check-answer').click();check('quiz requires selection',q.querySelector('.feedback').textContent.includes('Choose'));
q.querySelector('input[value="0"]').checked=true;q.querySelector('.check-answer').click();check('quiz rejects incorrect answer',q.dataset.correct==='false');
q.querySelector('input[value="1"]').checked=true;q.querySelector('.check-answer').click();check('quiz accepts correct answer',q.dataset.correct==='true');
check('quiz score',$('#quiz-score').textContent==='1 of 10 checked · 1 correct');$('#quiz-reset').click();check('quiz resets',$$('#quiz input:checked').length===0);
$('#menu').click();check('mobile navigation toggle',$('#menu').getAttribute('aria-expanded')==='true');$('#menu').click();
check('no page horizontal overflow',document.documentElement.scrollWidth<=innerWidth+1);
check('no broken internal links',$$('a[href^="#"]').every(a=>document.getElementById(a.hash.slice(1))));
check('no script errors',!(window.__qaErrors||[]).length);
const result=document.createElement('pre');result.id='qa-results';result.textContent=JSON.stringify({width:innerWidth,checks:results,errors:window.__qaErrors||[]});result.hidden=true;document.body.append(result);
document.documentElement.style.scrollBehavior='auto';
document.querySelector('VIEW_TARGET').scrollIntoView();
})();
'''


def main():
    document = (ROOT / 'docker-tutorial.html').read_text()
    audit = Audit(); audit.feed(document)
    assert len(audit.ids) == len(set(audit.ids)), 'Duplicate IDs'
    assert not audit.external_assets, 'Document loads external resources'
    assert all(link[1:] in audit.ids for link in audit.links if link.startswith('#'))
    archive_link = next(link for link in audit.links if link.startswith('data:application/zip'))
    archive_bytes = base64.b64decode(archive_link.split(',', 1)[1])
    assert archive_bytes == (ROOT / 'docker-lab.zip').read_bytes()
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        for path in (ROOT / 'docker-lab').iterdir():
            if path.is_file():
                assert archive.read('docker-lab/' + path.name) == path.read_bytes()
    for filename in ['app.py', 'compose.yaml', 'Dockerfile', 'Dockerfile.basic', '.dockerignore', 'requirements.txt', 'init.sql', 'compose.dev.yaml']:
        assert (ROOT / 'docker-lab' / filename).read_text().rstrip() in audit.code, filename + ' listing differs from lab'
    report = {'static': {'unique_ids': len(audit.ids), 'code_blocks': len(audit.code), 'internal_links': sum(x.startswith('#') for x in audit.links), 'external_assets': 0, 'embedded_archive_matches': True, 'source_listings_match': True}, 'browser': []}
    chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
    for label, size, target in [('desktop', '1440,1100', '#chapter-05 .vm-figure'), ('mobile', '500,1000', '#top'), ('content', '1440,1100', '#chapter-16 .cache-demo')]:
        with tempfile.TemporaryDirectory(prefix='docker-journey-qa-', dir='/private/tmp') as folder:
            path = Path(folder) / 'qa.html'
            content = document.replace('<head>', '<head><script>window.__qaErrors=[];addEventListener("error",e=>window.__qaErrors.push(e.message));</script>')
            content = content.replace('</body>', '<script>' + QA_JS.replace('VIEW_TARGET', target) + '</script></body>')
            path.write_text(content)
            result = subprocess.run([chrome, '--headless', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--user-data-dir=' + folder + '/profile', '--window-size=' + size, '--hide-scrollbars', '--virtual-time-budget=1200', '--screenshot=/private/tmp/docker-journey-' + label + '-qa.png', '--dump-dom', path.as_uri()], capture_output=True, text=True, timeout=40)
            assert result.returncode == 0, result.stderr[-2000:]
            match = re.search(r'<pre id="qa-results"[^>]*>(.*?)</pre>', result.stdout, re.S)
            assert match, 'Browser produced no QA report'
            browser_report = json.loads(html.unescape(match[1]))
            browser_report['view'] = label
            report['browser'].append(browser_report)
            assert all(check['pass'] for check in browser_report['checks']), browser_report
    (ROOT / 'validation-report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
