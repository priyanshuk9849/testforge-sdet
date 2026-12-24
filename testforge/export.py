import io, zipfile, json, csv
def export(run):
    b=io.BytesIO()
    # The generated suite imports only the bundled audited read-only fetcher; no repository source.
    cases=[]
    if run['mode']=='repository':
        for r in run['assets'].get('routes',[]):
            if r['executable'] and r['expected']: cases.append({'path':r['path'],'expected':r['expected']})
    else:cases=[{'name':c['name'],'category':c['category']} for c in run['checks'] if c['status'] in ('PASS','FAIL','ERROR') and c['category']!='Network']
    runner="""import json, os, unittest
from pathlib import Path
from testforge.network import configured_fetch
from testforge.engine import website
REPORT=Path(__file__).parent
CASES=json.loads((REPORT/'cases.json').read_text())
BASE=os.environ.get('TESTFORGE_TARGET','')
MODE=json.loads((REPORT/'report.json').read_text())['mode']
class GeneratedChecks(unittest.TestCase):
    def test_approved_get_contracts(self):
        if not BASE: self.skipTest('Set TESTFORGE_TARGET to an authorized target URL')
        if not CASES: self.skipTest('No documented GET success contracts; review candidates first')
        if MODE=='website':
            observed={c['name']:c for c in website(BASE)['checks']}
            for case in CASES:
                with self.subTest(check=case['name']):
                    c=observed.get(case['name'])
                    self.assertIsNotNone(c,'Check unavailable')
                    self.assertEqual(c['status'],'PASS',c['actual'])
            return
        for case in CASES:
            with self.subTest(path=case['path']):
                response=configured_fetch(BASE.rstrip('/')+case['path'] if case['path'] else BASE)
                self.assertIn(response.status,case['expected'])
if __name__=='__main__': unittest.main()
"""
    s=io.StringIO(); w=csv.DictWriter(s,fieldnames=['id','name','category','status','expected','actual','target','severity']);w.writeheader();w.writerows({k:("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r')) else v) for k,v in c.items()} for c in run['checks'])
    from pathlib import Path
    with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('candidate_cases.json',json.dumps(run.get('assets',{}).get('routes',run['checks']),indent=2));z.writestr('report.json',json.dumps(run,indent=2));z.writestr('report.csv',s.getvalue());z.writestr('cases.json',json.dumps(cases,indent=2));z.writestr('test_generated.py',runner)
        z.writestr('testforge/__init__.py','');z.writestr('testforge/network.py',(Path(__file__).parent/'network.py').read_text());z.writestr('testforge/engine.py',(Path(__file__).parent/'engine.py').read_text())
        z.writestr('test_browser.py',"""# Optional, operator-executed browser smoke on authorized URL only.
import os, unittest
class BrowserSmoke(unittest.TestCase):
    def test_title_and_document(self):
        url=os.getenv('TESTFORGE_TARGET')
        if not url:self.skipTest('Set TESTFORGE_TARGET to an authorized page')
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser=p.chromium.launch()
            try:
                page=browser.new_page()
                response=page.goto(url,wait_until='domcontentloaded',timeout=15000)
                self.assertIsNotNone(response)
                self.assertTrue(response.ok)
                self.assertTrue(page.title().strip())
                self.assertTrue(page.locator('body').count())
            finally:browser.close()
""")
        z.writestr('README.md','''# TestForge generated suite
Review candidate_cases.json, cases.json and report.json before running. Only read-only GET requests are generated; use only against authorized targets. Python 3.10+, no additional dependencies. Set TESTFORGE_TARGET to the authorized page URL (website mode) or deployment base URL (repository mode), then run python -m unittest -v test_generated. Dynamic paths and undocumented contracts are listed for manual review, not guessed. Optional browser smoke: pip install playwright; playwright install chromium; python -m unittest -v test_browser. The browser suite runs only on your machine and does not submit forms. Proxy use is opt-in for exact operator-vetted hosts; configure TESTFORGE_PROXY_HOSTS only for a trusted egress proxy.
''')
    return b.getvalue()
