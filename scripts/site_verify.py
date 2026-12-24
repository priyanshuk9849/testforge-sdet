"""Playwright browser regression gate for the public static portfolio, isolated local HTTP."""
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from pathlib import Path
import ast,json,os
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'site')))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
 opts={'headless':True,'args':['--no-sandbox']}
 if os.getenv('CHROMIUM_PATH'):opts['executable_path']=os.environ['CHROMIUM_PATH']
 browser=p.chromium.launch(**opts)
 page=browser.new_page(viewport={'width':1280,'height':900},accept_downloads=True)
 page.goto(base)
 expect(page.get_by_role('heading',name='From source to test suite.')).to_be_visible()
 for name,fail in [('store',0),('booking',0),('banking',2),('support',2),('portfolio',1)]:
  page.locator('#fixture').select_option(name)
  page.get_by_role('button',name='Run checks').click()
  expect(page.locator('#reportTitle')).to_contain_text(name+'.html')
  expect(page.locator('.metric.FAIL strong')).to_have_text(str(fail))
  expect(page.locator('.metric.ERROR strong')).to_have_text('0')
  print('PASS live website fixture',name,flush=True)
 page.get_by_role('tab',name='Fixture URL').click()
 page.locator('#url').fill(base+'fixtures/banking.html')
 page.get_by_role('button',name='Run checks').click()
 expect(page.locator('.metric.FAIL strong')).to_have_text('2')
 page.locator('#filter').select_option('FAIL');expect(page.locator('#rows tr')).to_have_count(2)
 page.locator('#search').fill('duplicate');expect(page.locator('#rows tr')).to_have_count(1)
 for selector,validator in [('#json',lambda path:json.loads(path.read_text())['counts']['FAIL']==2),('#csv',lambda path:'Duplicate element IDs' in path.read_text()),('#script',lambda path:ast.parse(path.read_text()) is not None)]:
  with page.expect_download() as d:page.locator(selector).click()
  assert validator(d.value.path())
 print('PASS URL mode, filter, search and three exports',flush=True)
 page.locator('#url').fill('https://example.com');page.get_by_role('button',name='Run checks').click()
 expect(page.locator('#error')).to_contain_text('Only the five hosted fixture URLs')
 page.get_by_role('tab',name='Demo API contract').click();page.get_by_role('button',name='Run checks').click()
 expect(page.locator('#reportTitle')).to_have_text('Hosted synthetic API contract')
 expect(page.locator('.metric.FAIL strong')).to_have_text('1');expect(page.locator('.metric.SKIP strong')).to_have_text('2')
 page.locator('#filter').select_option('FAIL');expect(page.locator('#rows')).to_contain_text('404')
 print('PASS real contract status and skipped writes',flush=True)
 page.get_by_role('tab',name='Recorded evidence').click();page.locator('#archive').select_option('repo');page.get_by_role('button',name='Load evidence').click()
 expect(page.locator('#runMeta')).to_contain_text('RECORDED EVIDENCE')
 expect(page.locator('#assets')).to_contain_text('Routes: 60')
 page.locator('#archive').select_option('model');page.get_by_role('button',name='Load evidence').click()
 expect(page.locator('#advisory')).to_contain_text('Recorded advisory')
 expect(page.locator('#script')).to_be_hidden()
 print('PASS archived repository and model evidence',flush=True)
 page.set_viewport_size({'width':390,'height':844});page.get_by_role('tab',name='Demo websites').click();page.locator('#fixture').select_option('store');page.get_by_role('button',name='Run checks').click();expect(page.locator('#reportTitle')).to_contain_text('store.html');assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 print('PASS mobile viewport',flush=True)
 browser.close()
server.shutdown()
