import ast, json, re, time, uuid
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit,quote
from .network import configured_fetch, ScopeError

class HTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title=''; self.in_title=False; self.lang=''; self.h1=0; self.links=[]; self.images=[]; self.fields=[]; self.labels=set(); self.forms=0; self.ids=[]; self.scripts=0; self.meta_viewport=False; self.label_depth=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if a.get('id'): self.ids.append(a['id'])
        if tag=='html': self.lang=a.get('lang','')
        if tag=='title': self.in_title=True
        if tag=='h1': self.h1+=1
        if tag=='a' and a.get('href'): self.links.append(a['href'])
        if tag=='img': self.images.append(a)
        if tag=='form': self.forms+=1
        if tag=='label':
            self.label_depth+=1
            if a.get('for'): self.labels.add(a['for'])
        if tag in ('input','select','textarea') and a.get('type','text') not in ('hidden','submit','button','reset','image'):
            self.fields.append((a,self.label_depth>0))
        if tag=='script': self.scripts+=1
        if tag=='meta' and a.get('name','').lower()=='viewport': self.meta_viewport=True
    def handle_endtag(self,tag):
        if tag=='title': self.in_title=False
        if tag=='label': self.label_depth=max(0,self.label_depth-1)
    def handle_data(self,s):
        if self.in_title: self.title+=s

def check(name,expected,actual,status,category='Functional',target='',severity='Medium'):
    return dict(id='',name=name,expected=str(expected),actual=str(actual),status=status,category=category,target=target,severity=severity)

def boolean(name,ok,expected,actual,category,target,severity='Medium'):
    return check(name,expected,actual,'PASS' if ok else 'FAIL',category,target,severity)

def website(url,fetcher=configured_fetch):
    checks=[]; assets={}; t=time.perf_counter()
    try:
        r=fetcher(url)
    except Exception as e:
        return result('website',url,[check('Fetch target','HTTP response received',f'{type(e).__name__}: {str(e)[:250]}','ERROR','Network',url)],{},t)
    checks.append(check('HTTP response status','2xx',r.status,'PASS' if 200<=r.status<300 else ('ERROR' if r.status in (401,403,429) or r.status>=500 else 'FAIL'),'HTTP',url,'High'))
    ct=r.headers.get('content-type','')
    checks.append(boolean('Content-Type header',bool(ct),'Present',ct or 'Missing','HTTP',url))
    checks.append(boolean('Response body',len(r.body)>0,'Nonempty',f'{len(r.body)} bytes','HTTP',url))
    checks.append(check('Measured response duration','Observation only',f'{r.ms} ms','INFO','Performance',url,'Info'))
    if 300<=r.status<400:
        checks.append(check('Redirect','Manual review; redirect is not followed',r.headers.get('location','Not supplied'),'REVIEW','HTTP',url))
    if not 200<=r.status<300:
        checks.append(check('Page structure assessment','Successful target content required','Not evaluated on error or redirect response','SKIP','HTML',url))
        return result('website',url,checks,assets,t)
    if 'html' in ct.lower() or r.body.lstrip().lower().startswith((b'<!doctype html',b'<html')):
        p=HTML(); p.feed(r.body.decode('utf-8','replace'))
        checks += [
          boolean('Document title',bool(p.title.strip()),'Nonempty title',p.title.strip() or 'Missing','HTML',url),
          boolean('HTML language',bool(p.lang),'lang specified',p.lang or 'Missing','Accessibility',url),
          boolean('Mobile viewport',p.meta_viewport,'Viewport meta present',p.meta_viewport,'Responsive',url,'Low'),
          check('Heading structure','Review visible primary heading',f'{p.h1} H1 element(s)','PASS' if p.h1==1 else 'REVIEW','Accessibility',url),
          boolean('Image alt attributes',all('alt' in im for im in p.images),'All HTML images declare alt',f'{sum("alt" not in im for im in p.images)}/{len(p.images)} missing','Accessibility',url),
          boolean('Duplicate element IDs',len(p.ids)==len(set(p.ids)),'Unique ids',len(p.ids)-len(set(p.ids)),'HTML',url),
        ]
        unlabeled=[a.get('id') or a.get('name') or '(unnamed)' for a,inside in p.fields if not inside and a.get('id') not in p.labels and not (a.get('aria-label') or a.get('aria-labelledby') or a.get('title'))]
        checks.append(check('Form field labeling','Accessible names; inspect candidates',', '.join(unlabeled)[:250] or 'No obvious unlabeled fields','REVIEW' if unlabeled else 'PASS','Accessibility',url))
        links=[v for v in p.links if v.startswith('#') and len(v)>1 and v[1:] not in p.ids]
        checks.append(check('Fragment anchors','Review anchors without matching static ID',f'{len(links)} candidate(s)','REVIEW' if links else 'PASS','HTML',url))
        assets=dict(title=p.title[:150],links=len(p.links),forms=p.forms,inputs=len(p.fields),images=len(p.images),scripts=p.scripts)
        if p.scripts: checks.append(check('JavaScript application coverage','Rendered UI requires browser journey','Static markup only; scripts not executed','REVIEW','Browser',url,'Info'))
    elif 'json' in ct.lower():
        try: obj=json.loads(r.body); valid=True; assets={'json_type':type(obj).__name__}
        except Exception: valid=False
        checks.append(boolean('JSON response parses',valid,'Valid JSON',valid,'API',url))
    else: checks.append(check('Document structure','HTML or JSON response','Other content type; structure not assessed','REVIEW','HTTP',url))
    return result('website',url,checks,assets,t)

def result(mode,target,checks,assets,t):
    for i,c in enumerate(checks,1): c['id']=f'TF-{i:03d}'
    counts={s:sum(c['status']==s for c in checks) for s in ('PASS','FAIL','REVIEW','ERROR','INFO','SKIP')}
    return dict(run_id=uuid.uuid4().hex[:12],mode=mode,target=target,checks=checks,counts=counts,total=len(checks),assets=assets,elapsed_ms=round((time.perf_counter()-t)*1000),engine='Deterministic read-only QA')

def inspect_sources(files):
    routes=[]; warnings=[]
    def add(method,path,source,expected=None):
        if not isinstance(path,str) or not path.startswith('/') or path.startswith('//') or len(path)>200:return
        route=dict(method=method.upper(),path=path,source=source,expected=expected,contract_source=source if expected else None,executable=method.upper()=='GET' and not re.search(r'[{}<>:*?%\\]',path) and not re.search(r'(^|/)(logout|signout|delete|remove|reset|unsubscribe|admin|purge|destroy)(/|$)',path,re.I) and not any(x in ('.','..') for x in path.split('/')))
        if not any(r['method']==route['method'] and r['path']==path for r in routes):routes.append(route)
        elif expected:
            for r in routes:
                if r['method']==route['method'] and r['path']==path:r['expected']=expected;r['contract_source']=source
    for name,source in files.items():
        if name.endswith('.json'):
            try:
                doc=json.loads(source)
                if 'openapi' in doc or 'swagger' in doc:
                    for path,ops in doc.get('paths',{}).items():
                        for method,op in ops.items():
                            if method.lower() in ('get','post','put','patch','delete','head','options'):
                                statuses=[int(k) for k in op.get('responses',{}) if str(k).isdigit()]
                                add(method,path,name,[s for s in statuses if 200<=s<300] or None)
            except (ValueError,AttributeError): warnings.append(f'Invalid JSON contract: {name}')
        elif name.endswith('.py'):
            try:
                tree=ast.parse(source)
                for node in ast.walk(tree):
                    if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
                        for d in node.decorator_list:
                            if isinstance(d,ast.Call) and isinstance(d.func,ast.Attribute) and d.args and isinstance(d.args[0],ast.Constant):
                                method=d.func.attr.lower()
                                if method in ('get','post','put','patch','delete','head','options'):add(method,d.args[0].value,name)
                                if method=='route':
                                    methods=next((k.value for k in d.keywords if k.arg=='methods'),None)
                                    vals=[x.value for x in methods.elts if isinstance(x,ast.Constant)] if isinstance(methods,(ast.List,ast.Tuple)) else ['GET']
                                    for m in vals:
                                        if isinstance(m,str):add(m,d.args[0].value,name)
            except SyntaxError: warnings.append(f'Python parse skipped: {name}')
        elif name.endswith(('.js','.ts','.mjs')):
            for m in re.finditer(r"""\b(?:app|router|server)\.(get|post|put|patch|delete)\s*\(\s*['"](/[^'"]*)['"]""",source):
                add(m.group(1),m.group(2),name)
    return routes[:60],warnings

def github_sources(url,fetcher=configured_fetch):
    p=urlsplit(url)
    if p.scheme!='https' or p.netloc!='github.com' or p.query or p.fragment: raise ScopeError('Use https://github.com/owner/repository')
    parts=p.path.strip('/').split('/')
    if len(parts)!=2 or any(not re.fullmatch(r'[A-Za-z0-9_.-]+',x) or x in ('.','..') for x in parts):raise ScopeError('Use the repository root URL.')
    owner,repo=parts; repo=repo.removesuffix('.git')
    root=f'https://api.github.com/repos/{owner}/{repo}'
    def get(path):
        r=fetcher(root+path)
        if r.status!=200:raise ScopeError(f'GitHub returned HTTP {r.status}; public repositories only.')
        return json.loads(r.body)
    meta=get(''); branch=meta['default_branch']
    tree=get('/git/trees/'+quote(branch,safe='')+'?recursive=1')
    candidates=[x for x in tree.get('tree',[]) if x.get('type')=='blob' and 0<x.get('size',0)<=100000 and x['path'].endswith(('.py','.js','.ts','.mjs','.json')) and not any('/'+s+'/' in '/'+x['path'] for s in ('node_modules','vendor','tests','test','dist','.git')) and not x['path'].endswith(('package-lock.json','package.json','tsconfig.json'))]
    candidates.sort(key=lambda x:(not any(k in x['path'].lower() for k in ('openapi','swagger','routes','api','server','app','views')),x['path']))
    import base64
    files={}
    for x in candidates[:8]:
        try:
            blob=get('/git/blobs/'+x['sha'])
            if blob.get('encoding')=='base64':files[x['path']]=base64.b64decode(blob['content']).decode('utf-8','replace')
        except Exception: continue
    return files,dict(branch=branch,scanned=len(files),candidate_count=len(candidates),truncated=tree.get('truncated',False) or len(candidates)>8)

def repository(url,files,meta,base=None,fetcher=configured_fetch):
    t=time.perf_counter(); routes,warnings=inspect_sources(files)
    checks=[check('Route discovery','Static routes or OpenAPI operations',f'{len(routes)} discovered across {len(files)} files','PASS' if routes else 'REVIEW','Source',url)]
    for warning in warnings:checks.append(check('Parser coverage','Source parsed',warning,'REVIEW','Source',url))
    executed=0
    for r in routes:
        name=f"{r['method']} {r['path']}"
        if not r['executable']:
            checks.append(check(name,'Human-provided parameters or write authorization','Not executed','SKIP','API',r['source']));continue
        if not base:
            checks.append(check(name,'Specify authorized deployed base URL','Generated candidate; not executed','SKIP','API',r['source']));continue
        dest=base.rstrip('/')+r['path']
        if not r['expected']:
            checks.append(check(name,'Expected status must be confirmed','No documented success status; not executed','REVIEW','API',dest));continue
        if executed>=8:
            checks.append(check(name,'Bounded run: max 8 endpoint requests','Deferred for review','SKIP','API',dest));continue
        executed+=1
        try:
            resp=fetcher(dest); checks.append(boolean(name,resp.status in r['expected'],r['expected'],resp.status,'API',dest,'High'))
        except Exception as e:checks.append(check(name,r['expected'],str(e)[:200],'ERROR','API',dest))
    return result('repository',url,checks,dict(meta, routes=routes, base_url=base or '', notes='Static extraction supports common Python, Express and OpenAPI JSON patterns; no imported code executed.'),t)
