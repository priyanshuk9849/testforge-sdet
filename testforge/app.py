import re, os
from collections import OrderedDict
from threading import Lock, BoundedSemaphore
from pathlib import Path
from fastapi import FastAPI,HTTPException
from fastapi.responses import FileResponse,Response,HTMLResponse
from pydantic import BaseModel,Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .engine import website, repository, github_sources
from .fixtures import PAGES,fixture_fetch,sample_sources,render
from .network import ScopeError,parse_url
from .export import export
from .model import suggest

ROOT=Path(__file__).resolve().parent.parent
app=FastAPI(title='TestForge',version='1.0.0',docs_url=None,redoc_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost','testserver']+[h.strip() for h in os.getenv('TESTFORGE_APP_HOSTS','').split(',') if h.strip() and '*' not in h])
runs=OrderedDict();lock=Lock();slots=BoundedSemaphore(2)
class RunRequest(BaseModel):
    mode:str
    url:str=Field(default='',max_length=1500)
    base_url:str=Field(default='',max_length=1500)
    fixture:str=''
    authorized:bool=False
    ai:bool=False
@app.get('/')
def home():return FileResponse(ROOT/'static/index.html')
@app.get('/assets/{name}')
def asset(name:str):
    if name not in ('style.css','app.js'):raise HTTPException(404)
    return FileResponse(ROOT/'static'/name)
@app.get('/api/health')
def health():return {'status':'ok','engine':'deterministic','model_configured':bool(os.getenv('TESTFORGE_MODEL_PATH'))}
@app.get('/api/fixtures')
def fixtures():return [{'key':k,'title':v[0] or 'Portfolio (deliberately broken)'} for k,v in PAGES.items()]
@app.get('/demo/{key}')
def demo(key:str):
    if key not in PAGES:raise HTTPException(404)
    return HTMLResponse(render(key))
@app.post('/api/runs')
def run(req:RunRequest):
    if not slots.acquire(blocking=False):raise HTTPException(429,'Two jobs are already running. Retry shortly.')
    try:
        if req.mode=='fixture':
            if req.fixture not in PAGES:raise HTTPException(400,'Unknown fixture.')
            data=website('http://fixture.test/fixture/'+req.fixture,fixture_fetch)
            data['fixture']=req.fixture;data['target_label']='Built-in synthetic site: '+req.fixture
        elif req.mode=='repository-demo':
            data=repository('Built-in sample API',sample_sources(),{'scanned':2,'branch':'fixture'},'http://fixture.test',fixture_fetch)
        elif req.mode=='website':
            if not req.authorized:raise HTTPException(400,'Confirm you own or have permission to test this URL.')
            parse_url(req.url);data=website(req.url)
        elif req.mode=='repository':
            if not req.url:raise HTTPException(400,'Enter a public repository URL.')
            if req.base_url and not req.authorized:raise HTTPException(400,'Confirm permission for the deployment URL.')
            if req.base_url:
                p,_,_=parse_url(req.base_url)
                if p.query:raise HTTPException(400,'Deployment base cannot contain a query string.')
            files,meta=github_sources(req.url)
            data=repository(req.url,files,meta,req.base_url or None)
        else:raise HTTPException(400,'Unknown mode.')
        if req.ai:data['advisory']=suggest(data)
        with lock:
            runs[data['run_id']]=data
            if len(runs)>50:runs.popitem(last=False)
        return data
    except ScopeError as e:raise HTTPException(400,str(e))
    except (OSError,ValueError,KeyError) as e:raise HTTPException(502,'Source could not be retrieved: '+str(e)[:180])
    finally:slots.release()
@app.get('/api/runs/{run_id}/download')
def download(run_id:str):
    with lock:data=runs.get(run_id)
    if not data:raise HTTPException(404,'Run expired or unknown.')
    return Response(export(data),media_type='application/zip',headers={'Content-Disposition':f'attachment; filename="testforge-{run_id}.zip"'})
