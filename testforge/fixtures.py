from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from threading import Thread,Lock
from urllib.parse import urlsplit
from .network import Response,ScopeError
import http.client,time,json
ROOT=Path(__file__).resolve().parent.parent
PAGES={
 'store':('Retail storefront','<h1>Retail storefront</h1><img alt="Notebook" src="/product.png"><a href="#details">Details</a><section id="details">Synthetic product catalog</section>','en',True),
 'booking':('Travel booking','<h1>Travel booking</h1><form><label for="city">Destination</label><input id="city"><label for="date">Date</label><input id="date" type="date"></form>','en',True),
 'banking':('Wallet portal','<h1>Demo wallet</h1><form><input id="amount" name="amount"><input id="amount" name="other"></form>','en',False),
 'support':('Support center','<h1>Support center</h1><img src="/support.png"><a href="#missing">Help topic</a>','',True),
 'portfolio':('','<h2>Portfolio projects</h2><img src="/profile.png" alt=""><script>document.body.dataset.loaded="yes"</script>','en',True),
}
API={'/health':(200,{'ok':True}),'/products':(200,[{'id':1,'name':'Notebook'}]),'/orders':(503,{'error':'Deliberately unavailable orders service'})}
def render(key):
    title,body,lang,viewport=PAGES[key]
    return ('<!doctype html><html'+(f' lang="{lang}"' if lang else '')+'><head><meta charset="utf-8">'+('<meta name="viewport" content="width=device-width,initial-scale=1">' if viewport else '')+f'<title>{title}</title></head><body>{body}</body></html>').encode()
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path=urlsplit(self.path).path; key=path.removeprefix('/fixture/')
        if path.startswith('/fixture/') and key in PAGES:status,body,ct=200,render(key),'text/html; charset=utf-8'
        elif path in API:status,data=API[path];body=json.dumps(data).encode();ct='application/json'
        else:status,body,ct=404,b'Not Found','text/plain'
        self.send_response(status);self.send_header('Content-Type',ct);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    def log_message(self,*a):pass
_server=None
_lock=Lock()
def server():
    global _server
    with _lock:
        if _server is None:
            _server=ThreadingHTTPServer(('127.0.0.1',0),Handler);Thread(target=_server.serve_forever,daemon=True).start()
        return _server
def fixture_fetch(url):
    # No user-controlled host or path: only routes in the hard-coded synthetic fixture allowlist.
    p=urlsplit(url);path=p.path
    if p.scheme!='http' or p.netloc!='fixture.test' or p.query or p.fragment or not (path in API or path in ['/fixture/'+k for k in PAGES]):
        raise ScopeError('Not an approved built-in fixture route.')
    t=time.perf_counter()
    conn=http.client.HTTPConnection('127.0.0.1',server().server_port,timeout=3)
    try:
        conn.request('GET',path);r=conn.getresponse();return Response(r.status,{k.lower():v for k,v in r.getheaders()},r.read(),round((time.perf_counter()-t)*1000,1),url)
    finally:conn.close()
def sample_sources():
    return {f:(ROOT/'fixtures'/f).read_text() for f in ('demo_api.py','openapi.json')}
