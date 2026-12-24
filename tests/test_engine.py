import unittest,json,io,zipfile,re,os
from unittest.mock import patch
from testforge.network import parse_url,resolve,ScopeError,Response
from testforge.engine import website,repository,inspect_sources,github_sources
from testforge.fixtures import PAGES,fixture_fetch,sample_sources
from testforge.export import export
from testforge.model import suggest
from fastapi.testclient import TestClient
from testforge.app import app
client=TestClient(app)
class NetworkTests(unittest.TestCase):
    def test_private_targets(self):
        for url in ('http://127.0.0.1','http://169.254.169.254/latest','http://[::1]','http://localhost','https://host.internal','file:///etc/passwd','https://user:pass@example.com','https://example.com:444','https://example.com#fragment'):
            with self.subTest(url=url),self.assertRaises(ScopeError):parse_url(url)
    def test_dns_private(self):
        with patch('socket.getaddrinfo',return_value=[(2,1,6,'',('10.1.2.3',443))]):
            with self.assertRaises(ScopeError):resolve('public.example',443)
    def test_dns_mixed(self):
        with patch('socket.getaddrinfo',return_value=[(2,1,6,'',('8.8.8.8',443)),(2,1,6,'',('127.0.0.1',443))]):
            with self.assertRaises(ScopeError):resolve('public.example',443)
    def test_redirect_unfollowed(self):
        calls=[]
        def f(url):calls.append(url);return Response(302,{'location':'http://127.0.0.1','content-type':'text/plain'},b'redirect',3,url)
        r=website('https://example.com',f)
        self.assertEqual(len(calls),1);self.assertIn('Redirect',[c['name'] for c in r['checks']])
    def test_private_fixture_route(self):
        with self.assertRaises(ScopeError):fixture_fetch('http://fixture.test/anything')
class EngineTests(unittest.TestCase):
    def test_five_real_http_fixtures(self):
        expected={'store':0,'booking':0,'banking':2,'support':2,'portfolio':1}
        for key,count in expected.items():
            with self.subTest(key=key):
                r=website('http://fixture.test/fixture/'+key,fixture_fetch)
                self.assertEqual(r['counts']['FAIL'],count);self.assertEqual(r['counts']['ERROR'],0)
                self.assertEqual(sum(r['counts'].values()),r['total'])
    def test_api_seeded_failure(self):
        r=repository('fixture',sample_sources(),{'scanned':2},'http://fixture.test',fixture_fetch)
        self.assertEqual(r['counts'],{'PASS':3,'FAIL':1,'REVIEW':0,'ERROR':0,'INFO':0,'SKIP':2})
        self.assertEqual(next(c for c in r['checks'] if c['status']=='FAIL')['actual'],'503')
    def test_no_source_execution(self):
        routes,_=inspect_sources({'app.py':'raise RuntimeError("never execute")\n@app.get("/health")\ndef f(): pass'})
        self.assertEqual(routes[0]['path'],'/health')
    def test_express(self):
        r,_=inspect_sources({'index.js':"router.get('/list', handler); app.post('/create', save)"})
        self.assertEqual(len(r),2);self.assertFalse(r[1]['executable'])
    def test_excluded_routes(self):
        r,_=inspect_sources({'index.js':"router.get('/logout',handler); router.get('/a/../b',handler); router.get('/orders/:id',handler)"})
        self.assertFalse(any(x['executable'] for x in r))
    def test_no_contract_no_request(self):
        r=repository('x',{'app.py':'@app.get("/health")\ndef f(): pass'},{'scanned':1},'http://fixture.test',lambda url:self.fail('Undocumented route fetched'))
        self.assertEqual(r['counts']['REVIEW'],1)
    def test_api_request_budget(self):
        doc={'openapi':'3','paths':{f'/x{i}':{'get':{'responses':{'200':{}}}} for i in range(15)}}
        calls=[]
        def f(url): calls.append(url);return Response(200,{},b'',1,url)
        r=repository('x',{'openapi.json':json.dumps(doc)},{'scanned':1},'https://example.com',f)
        self.assertEqual(len(calls),8);self.assertEqual(r['counts']['SKIP'],7)
    def test_github_scope(self):
        for url in ('https://evil.com/owner/repo','https://github.com/owner/repo/tree/main','https://github.com/../repo'):
            with self.assertRaises(ScopeError):github_sources(url,lambda u:self.fail('Invalid url fetched'))
    def test_export(self):
        r=repository('fixture',sample_sources(),{'scanned':2},'http://fixture.test',fixture_fetch)
        with zipfile.ZipFile(io.BytesIO(export(r))) as z:
            self.assertEqual(len(json.loads(z.read('cases.json'))),3)
            compile(z.read('test_generated.py'),'test_generated.py','exec')
            compile(z.read('test_browser.py'),'test_browser.py','exec')
            self.assertIn('report.csv',z.namelist())
    def test_advisory_fallback(self):
        with patch('testforge.model.load_model',side_effect=RuntimeError('not configured')):
            self.assertEqual(suggest({'checks':[]})['mode'],'deterministic fallback')
class AppTests(unittest.TestCase):
    def test_home_and_assets(self):
        h=client.get('/');self.assertEqual(h.status_code,200);self.assertIn('TestForge',h.text)
        self.assertEqual(client.get('/assets/app.js').status_code,200);self.assertEqual(client.get('/assets/secret').status_code,404)
    def test_fixture_and_report(self):
        for key in PAGES:
            r=client.post('/api/runs',json={'mode':'fixture','fixture':key})
            self.assertEqual(r.status_code,200);self.assertEqual(r.json()['fixture'],key)
            self.assertEqual(client.get('/api/runs/'+r.json()['run_id']+'/download').status_code,200)
    def test_repository_demo(self):
        r=client.post('/api/runs',json={'mode':'repository-demo'})
        self.assertEqual(r.status_code,200);self.assertEqual(r.json()['counts']['FAIL'],1)
    def test_authorization(self):
        self.assertEqual(client.post('/api/runs',json={'mode':'website','url':'https://example.com'}).status_code,400)
        self.assertEqual(client.post('/api/runs',json={'mode':'website','url':'http://127.0.0.1','authorized':True}).status_code,400)
        self.assertEqual(client.post('/api/runs',json={'mode':'repository','url':'https://github.com/a/b','base_url':'https://example.com'}).status_code,400)
    def test_missing_report(self):self.assertEqual(client.get('/api/runs/nonexistent/download').status_code,404)
if __name__=='__main__':unittest.main()
