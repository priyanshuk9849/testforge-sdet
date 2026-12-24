"""Exercise the real application through Chromium. Set CHROMIUM_PATH if needed."""
import os,sys,subprocess,time,urllib.request,zipfile,json,io
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT)
server=subprocess.Popen([sys.executable,'-m','uvicorn','testforge.app:app','--host','127.0.0.1','--port','8762'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
checks=[]
def checked(name, fn):
 fn();checks.append(name);print('PASS',name,flush=True)
try:
 for i in range(60):
  try:urllib.request.urlopen('http://127.0.0.1:8762/api/health',timeout=.5);break
  except Exception:time.sleep(.25)
 else:raise RuntimeError("server did not start")
 with sync_playwright() as p:
  args={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
  if os.getenv('CHROMIUM_PATH'):args['executable_path']=os.getenv('CHROMIUM_PATH')
  browser=p.chromium.launch(**args)
  page=browser.new_page(viewport={'width':1440,'height':1100},accept_downloads=True)
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto('http://127.0.0.1:8762/')
  checked('Workspace rendered',lambda: page.get_by_role('heading',name='From source to test suite.').wait_for())
  page.locator('#fixture').select_option('banking')
  page.get_by_role('button',name='Run checks').click()
  page.get_by_role('heading',name='Built-in synthetic site: banking').wait_for()
  checked('Banking fixture shows 2 failures',lambda: __import__('playwright.sync_api',fromlist=['expect']).expect(page.locator('.metric.FAIL strong')).to_have_text('2'))
  page.locator('#filter').select_option('FAIL')
  checked('Failure filter produces 2 rows',lambda: __import__('playwright.sync_api',fromlist=['expect']).expect(page.locator('#rows tr')).to_have_count(2))
  page.locator('#search').fill('duplicate')
  checked('Search finds duplicate-ID defect',lambda: __import__('playwright.sync_api',fromlist=['expect']).expect(page.locator('#rows tr')).to_have_count(1))
  page.locator('#search').fill('');page.locator('#filter').select_option('')
  with page.expect_download() as d:page.locator('#download').click()
  path=d.value.path()
  with zipfile.ZipFile(path) as z:
   report=json.loads(z.read('report.json'));assert report['counts']['FAIL']==2
   assert 'test_generated.py' in z.namelist()
  checks.append('Downloaded real ZIP and verified report');print('PASS',checks[-1],flush=True)
  page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(500)
  page.screenshot(path='reports/desktop-dashboard.png',full_page=True)
  page.get_by_role('tab',name='Demo repository').click();page.get_by_role('button',name='Run checks').click()
  page.get_by_role('heading',name='Built-in sample API').wait_for()
  checked('Repository contract shows 1 failure',lambda: __import__('playwright.sync_api',fromlist=['expect']).expect(page.locator('.metric.FAIL strong')).to_have_text('1'))
  page.locator('#filter').select_option('SKIP')
  checked('Dynamic and write routes skipped',lambda: __import__('playwright.sync_api',fromlist=['expect']).expect(page.locator('#rows tr')).to_have_count(2))
  page.get_by_role('tab',name='Website URL').click();page.locator('#url').fill('http://127.0.0.1');page.locator('#authorized').check();page.get_by_role('button',name='Run checks').click()
  checked('Private URL block visible',lambda: __import__('playwright.sync_api',fromlist=['expect']).expect(page.locator('#error')).to_contain_text('Non-public IP blocked.'))
  if os.getenv('TESTFORGE_BROWSER_EXTERNAL')=='1':
   page.get_by_role('tab',name='Website URL').click();page.locator('#url').fill('https://example.com');page.locator('#authorized').check();page.get_by_role('button',name='Run checks').click();page.get_by_role('heading',name='https://example.com').wait_for(timeout=20000)
   checked('Authorized public URL run displays real results',lambda: __import__('playwright.sync_api',fromlist=['expect']).expect(page.locator('.metric.PASS strong')).not_to_have_text('0'))
  page.set_viewport_size({'width':390,'height':844});page.get_by_role('tab',name='Demo websites').click();page.locator('#fixture').select_option('store');page.get_by_role('button',name='Run checks').click();page.get_by_role('heading',name='Built-in synthetic site: store').wait_for()
  checked('Mobile retail run passes',lambda: __import__('playwright.sync_api',fromlist=['expect']).expect(page.locator('.metric.FAIL strong')).to_have_text('0'))
  page.screenshot(path='reports/mobile-dashboard.png',full_page=True)
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'horizontal page overflow'
  assert not errors,errors
  checks.append('No mobile horizontal page overflow or page errors');print('PASS',checks[-1],flush=True)
  browser.close()
finally:
 server.terminate();server.wait(timeout=5)
 Path('reports/browser-checks.json').write_text(json.dumps({'passed':len(checks),'checks':checks},indent=2))
