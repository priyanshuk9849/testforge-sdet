import http.client, ssl, socket, ipaddress, os, time, urllib.request, urllib.error
from urllib.parse import urlsplit, urlunsplit
from dataclasses import dataclass

MAX_BODY=2_000_000
class ScopeError(ValueError): pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k): return None

@dataclass
class Response:
    status:int; headers:dict; body:bytes; ms:float; url:str

def parse_url(url):
    if not isinstance(url,str) or len(url)>1500: raise ScopeError("Invalid URL.")
    p=urlsplit(url)
    if p.scheme not in ('http','https') or not p.hostname or p.username or p.password or p.fragment:
        raise ScopeError("Use a plain HTTP(S) URL without credentials or fragments.")
    if any(ord(c)<33 or c=='\\' for c in url): raise ScopeError("Invalid URL characters.")
    try: port=p.port
    except ValueError: raise ScopeError("Invalid port.")
    if port not in (None,80,443): raise ScopeError("Only standard HTTP(S) ports are allowed.")
    host=p.hostname.lower().rstrip('.')
    if host=='localhost' or host.endswith(('.local','.internal','.localhost')) or '.' not in host:
        raise ScopeError("Private/local targets are blocked.")
    try:
        if not ipaddress.ip_address(host).is_global: raise ScopeError("Non-public IP blocked.")
    except ValueError as e:
        if isinstance(e,ScopeError): raise
    return p,host,port or (443 if p.scheme=='https' else 80)

def resolve(host,port):
    addresses=list(dict.fromkeys(r[4][0] for r in socket.getaddrinfo(host,port,type=socket.SOCK_STREAM)))
    if not addresses or any(not ipaddress.ip_address(a).is_global for a in addresses):
        raise ScopeError("Target resolves to a private or reserved address.")
    return addresses[0]

class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self,host,ip,port): super().__init__(host,port,timeout=9); self.ip=ip
    def connect(self):
        raw=socket.create_connection((self.ip,self.port),self.timeout)
        self.sock=self._context.wrap_socket(raw,server_hostname=self.host)

def fetch(url, *, proxy_hosts=()):
    p,host,port=parse_url(url)
    t=time.perf_counter()
    headers={'User-Agent':'TestForge-Portfolio-QA/1.0 (read-only)','Accept':'text/html,application/json;q=0.9,*/*;q=0.1','Accept-Encoding':'identity'}
    if host=='api.github.com': headers['Accept']='application/vnd.github+json'
    # Proxy use is opt-in for exact, operator-vetted hosts only. Otherwise pin a public DNS answer.
    if host in proxy_hosts:
        opener=urllib.request.build_opener(NoRedirect())
        try: r=opener.open(urllib.request.Request(url,headers=headers),timeout=12)
        except urllib.error.HTTPError as e: r=e
        with r:
            body=r.read(MAX_BODY+1); status=r.status; h=dict((k.lower(),v) for k,v in r.headers.items())
    else:
        ip=resolve(host,port)
        conn=PinnedHTTPS(host,ip,port) if p.scheme=='https' else http.client.HTTPConnection(ip,port,timeout=9)
        try:
            conn.request('GET',urlunsplit(('', '',p.path or '/',p.query,'')),headers={**headers,'Host':p.netloc})
            r=conn.getresponse(); body=r.read(MAX_BODY+1); status=r.status; h=dict((k.lower(),v) for k,v in r.getheaders())
        finally: conn.close()
    if len(body)>MAX_BODY: raise ScopeError("Response exceeds 2 MB scope limit.")
    return Response(status,h,body,round((time.perf_counter()-t)*1000,1),url)

def configured_fetch(url):
    hosts=tuple(h.strip().lower() for h in os.getenv('TESTFORGE_PROXY_HOSTS','').split(',') if h.strip())
    return fetch(url,proxy_hosts=hosts)
