"""Offline checks for the WeKnora 0.9.1 route snapshot. Python 3.9+."""
import csv, hashlib, json, re
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
def read(p):
    return json.loads((D/p).read_text(encoding='utf-8'))
manifest=read('source-manifest.json')
for f in manifest['files']:
    raw=(D/f['path']).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==f['sha256'],f['path']
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==f['git_blob_sha1'],f['path']
def matrix(path,n):
    data=read(path)
    assert data['commit']==manifest['commit'] and not data['runtime_verified']
    idx={(r['method'],r['path']):r for r in data['routes']}
    assert len(idx)==len(data['routes'])==data['route_count']==n
    return idx
details=matrix('routes-147.json',147)
delta=matrix('delta-138.json',138)
merged=matrix('WeKnora-API-Permission-Matrix-v1.2.json',200)
assert delta=={k:r for k,r in details.items() if not r['previously_listed']}
assert all(merged[k]==r for k,r in details.items())
assert Counter(r['scope'] for r in details.values())==dict(knowledge=105,organization_sharing=35,related=7)
with (D/'routes-147.csv').open(encoding='utf-8-sig',newline='') as stream:
    table=list(csv.reader(stream))[1:]
assert len(table)==147 and {(x[2],x[3]) for x in table}==set(details)
def source_line(url):
    file,ln=url.split('/'+manifest['commit']+'/')[1].split('#L')
    return (D/'src'/file).read_text(encoding='utf-8').splitlines()[int(ln)-1]
for (method,path),r in details.items():
    lines=(D/'src'/r['router_file']).read_text(encoding='utf-8').splitlines()
    assert lines[r['line']-1]==source_line(r['source'])
    s=''.join(line.strip() for line in lines[r['line']-1:r['end_line']])
    assert '.'+method+'(' in s or 'http.Method'+method.title() in s,s
    assert '.'+r['handler'] in s and r['handler']+'(' in source_line(r['handler_source']),s
    assert path.startswith('/api/v1/') and path.endswith(re.findall(r'"([^"]*)"',s)[0]),s
    assert r['platform_key']['tenant_header']=='required'
    assert r['tenant_key']['capabilities_any']==r['platform_key']['capabilities_any']
    assert r['platform_key']['admission']==('any_capability' if r['tenant_key']['capabilities_any'] else 'denied')
for file in ['routes_knowledge.go','routes_agent.go']:
    source=(D/'src/internal/router'/file).read_text(encoding='utf-8')
    if file=='routes_agent.go':
        source=source.split('func RegisterOrganizationRoutes(',1)[1].split('\n}',1)[0]
    source=re.sub(r'//.*','',source)
    methods=re.findall(r'\.\s*(GET|POST|PUT|DELETE|PATCH|OPTIONS|HEAD)\(',source)
    methods+=[m.upper() for m in re.findall(r'apiKeyRoute\(r,\s*http.Method(\w+)',source)]
    assert Counter(methods)==Counter(r['method'] for r in details.values() if r['router_file'].endswith(file))
print('PASS',len(manifest['files']),'source files, 147 detailed routes, 138 additions, 200 merged routes. No runtime calls.')

for row in merged.values():
    assert source_line(row['source']).strip()
    if 'workspace_flow' in row:
        assert source_line(row['workspace_flow']['evidence']).strip()
with (D/'WeKnora-API-Permission-Matrix-v1.2.csv').open(encoding='utf-8-sig',newline='') as stream:
    sheet=list(csv.reader(stream))[1:]
assert len(sheet)==200 and {(row[0],row[1]) for row in sheet}==set(merged)
for line in (D/'SHA256SUMS').read_text(encoding='utf-8').splitlines():
    expected,relative=line.split('  ',1)
    assert hashlib.sha256((D/relative).read_bytes()).hexdigest()==expected,relative
print('PASS 200 CSV rows, route source anchors, package file checksums.')
