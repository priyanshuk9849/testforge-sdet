"""Run five independent fixture websites through the actual app API, with evidence."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from testforge.app import app
from testforge.fixtures import PAGES
client=TestClient(app);runs=[]
for key in PAGES:
    response=client.post('/api/runs',json={'mode':'fixture','fixture':key})
    response.raise_for_status();r=response.json();runs.append(r)
    print(key,r['counts'])
response=client.post('/api/runs',json={'mode':'repository-demo'});response.raise_for_status();r=response.json();runs.append(r);print('repository',r['counts'])
Path('reports').mkdir(exist_ok=True);Path('reports/fixture-runs.json').write_text(json.dumps(runs,indent=2))
assert [r['counts']['FAIL'] for r in runs]==[0,0,2,2,1,1]
assert all(r['counts']['ERROR']==0 for r in runs)
