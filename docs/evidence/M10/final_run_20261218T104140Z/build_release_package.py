from __future__ import annotations
import csv, hashlib, io, os, subprocess, zipfile
from pathlib import Path

ROOT=Path.cwd()
COMMIT=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
RUN=Path('docs/evidence/M10/final_run_20261218T104140Z')
OUT=Path('/Users/hasaanahmed/Downloads/Kisan_AI_M10_Final_Release_20261218T104140Z.zip')
OUT.parent.mkdir(parents=True,exist_ok=True)

tracked=subprocess.check_output(['git','ls-tree','-r','--name-only',COMMIT],text=True).splitlines()
source_files=[]
exclude=[]
for name in tracked:
    p=Path(name); low=name.lower()
    reason=None
    if name.startswith('docs/evidence/'):
        reason='historical evidence excluded from source tree; curated M10 evidence is packaged separately'
    elif name=='AGENTS.md':
        reason='local development protocol contains a machine-specific repository path; not required to run the application'
    elif any(part.startswith('.venv') or part=='__pycache__' for part in p.parts):
        reason='virtual environment/cache'
    elif p.suffix in {'.pyc','.pyo','.sqlite','.sqlite3','.db','.gguf','.safetensors','.pt','.pth','.onnx','.zip','.pem','.key','.p12','.pfx'}:
        reason='runtime database, model weight, key or browser/archive artifact'
    elif p.name=='.env':
        reason='local secret configuration'
    elif p.name=='.DS_Store':
        reason='OS metadata'
    if reason: exclude.append((name,reason))
    else: source_files.append(name)

extra={
 'PACKAGE_README.md':(RUN/'PACKAGE_README.md').read_bytes(),
 'SOURCE_EXCLUSIONS.txt':(RUN/'SOURCE_EXCLUSIONS.txt').read_bytes(),
 'SOURCE_COMMIT.txt':f'{COMMIT}\n'.encode(),
 'IMPLEMENTATION_COMMITS.txt':('M10 implementation: d8b46ffca8bed66f0a08b9e25f75513219b2070d\nM10 documentation/status: a2b8c237d80ef26ab37537a46046a5ede141a490\nPre-existing concurrent commit: 79eb11166ac3d120332b1296f2851bcc64884704\n'.encode()),
 'review_evidence/M10_FINAL_INTEGRATION.md':subprocess.check_output(['git','cat-file','blob',f'{COMMIT}:docs/reports/M10_FINAL_INTEGRATION.md']),
 'review_evidence/DEVELOPMENT_STATUS.md':subprocess.check_output(['git','cat-file','blob',f'{COMMIT}:docs/DEVELOPMENT_STATUS.md']),
 'review_evidence/FEATURE_AVAILABILITY.md':subprocess.check_output(['git','cat-file','blob',f'{COMMIT}:docs/FEATURE_AVAILABILITY.md']),
 'review_evidence/DEMO_GUIDE.md':subprocess.check_output(['git','cat-file','blob',f'{COMMIT}:docs/DEMO_GUIDE.md']),
 'review_evidence/M10_acceptance_matrix.md':subprocess.check_output(['git','cat-file','blob',f'{COMMIT}:{RUN.as_posix()}/acceptance_matrix.md']),
 'review_evidence/independent_review_status.md':subprocess.check_output(['git','cat-file','blob',f'{COMMIT}:{RUN.as_posix()}/independent_review_status.md']),
 'review_evidence/focused_regression.log':subprocess.check_output(['git','cat-file','blob',f'{COMMIT}:{RUN.as_posix()}/focused_regression.log']),
 'review_evidence/initial_full_regression.log':subprocess.check_output(['git','cat-file','blob',f'{COMMIT}:{RUN.as_posix()}/full_regression.log']),
 'review_evidence/final_full_regression.log':subprocess.check_output(['git','cat-file','blob',f'{COMMIT}:{RUN.as_posix()}/full_regression_retry.log']),
 'review_evidence/integrated_workflow.log':subprocess.check_output(['git','cat-file','blob',f'{COMMIT}:{RUN.as_posix()}/integrated_workflow.log']),
 'review_evidence/genuine_inference_24_cases.json':subprocess.check_output(['git','cat-file','blob',f'{COMMIT}:{RUN.as_posix()}/genuine_inference_24_cases.json']),
 'review_evidence/genuine_inference_summary.log':subprocess.check_output(['git','cat-file','blob',f'{COMMIT}:{RUN.as_posix()}/genuine_inference_summary.log']),
 'review_evidence/genuine_inference_initial_attempt.log':subprocess.check_output(['git','cat-file','blob',f'{COMMIT}:{RUN.as_posix()}/genuine_inference_initial_attempt.log']),
 'review_evidence/runtime_verification.md':subprocess.check_output(['git','cat-file','blob',f'{COMMIT}:{RUN.as_posix()}/runtime_verification.md']),
 'review_evidence/startup_verification.txt':subprocess.check_output(['git','cat-file','blob',f'{COMMIT}:{RUN.as_posix()}/startup_verification.txt']),
 'review_evidence/git_metadata.txt':(RUN/'git_metadata.txt').read_bytes(),
 'review_evidence/scope_preservation.md':(RUN/'scope_preservation.md').read_bytes(),
 'review_evidence/full_climate_request_audit.json':(RUN/'final_climate_request_audit.json').read_bytes(),
 'review_evidence/implementation_diff.patch':subprocess.check_output(['git','diff','--binary','79eb11166ac3d120332b1296f2851bcc64884704',COMMIT,'--','README.md','docs/DEMO_GUIDE.md','docs/DEVELOPMENT_STATUS.md','docs/FEATURE_AVAILABILITY.md','docs/reports/M10_FINAL_INTEGRATION.md','requirements.txt','requirements-dev.txt','tests/test_m05_runtime_scope.py',f'{RUN.as_posix()}/acceptance_matrix.md',f'{RUN.as_posix()}/independent_review_status.md']),
}
shots=['overview_english.png','overview_urdu.png','overview_punjabi.png','farm_saved_english.png','climate_offline_mode.png','rotation_abstention.png','economics_base_result.png','dashboard_current_integrated_evidence.png','report_download_ready.png']
for shot in shots:
    name=f'screenshots/{shot}'
    extra[f'review_evidence/{name}']=(RUN/'screenshots'/shot).read_bytes()

payload={}
source_blob_ids={}
for name in source_files:
    blob=subprocess.check_output(['git','rev-parse',f'{COMMIT}:{name}'],text=True).strip()
    content=subprocess.check_output(['git','cat-file','blob',blob])
    payload[f'source/{name}']=content
    source_blob_ids[f'source/{name}']=blob
payload.update(extra)

# Validate sensitive/irrelevant file classes before writing.
for name in payload:
    lower=name.lower(); parts=Path(name).parts
    if '.git' in parts or any(part.startswith('.venv') for part in parts): raise RuntimeError(f'forbidden path: {name}')
    if lower.endswith(('.sqlite','.sqlite3','.db','.gguf','.safetensors','.pt','.pth','.onnx','.pem','.key','.p12','.pfx')): raise RuntimeError(f'forbidden artifact: {name}')
    if Path(name).name=='.env': raise RuntimeError(f'private environment file: {name}')

exclusion_text='\n'.join(f'{name}: {reason}' for name,reason in exclude)+'\n'
payload['SOURCE_EXCLUSIONS_DETAIL.txt']=exclusion_text.encode()
inventory=io.StringIO(newline='')
writer=csv.writer(inventory); writer.writerow(['path','size_bytes','sha256'])
for name,data in sorted(payload.items()): writer.writerow([name,len(data),hashlib.sha256(data).hexdigest()])
inv_bytes=inventory.getvalue().encode('utf-8')
OUT.unlink(missing_ok=True)
with zipfile.ZipFile(OUT,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=8) as z:
    for name,data in sorted(payload.items()): z.writestr(name,data)
    z.writestr('EVIDENCE_INVENTORY.csv',inv_bytes)
sha=hashlib.sha256(OUT.read_bytes()).hexdigest()
checksum=Path(str(OUT)+'.sha256'); checksum.write_text(f'{sha}  {OUT.name}\n',encoding='utf-8')
with zipfile.ZipFile(OUT) as z:
    bad=z.testzip()
    if bad: raise RuntimeError(f'ZIP CRC failure: {bad}')
    names=set(z.namelist())
    if len(names)!=len(z.namelist()): raise RuntimeError('duplicate ZIP paths')
    rows=list(csv.DictReader(io.StringIO(z.read('EVIDENCE_INVENTORY.csv').decode())))
    if len(rows)!=len(payload): raise RuntimeError('inventory count mismatch')
    for row in rows:
        data=z.read(row['path'])
        if len(data)!=int(row['size_bytes']) or hashlib.sha256(data).hexdigest()!=row['sha256']:
            raise RuntimeError(f'inventory mismatch: {row["path"]}')
    for name,blob in source_blob_ids.items():
        data=z.read(name)
        digest=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        if digest!=blob: raise RuntimeError(f'committed-source blob mismatch: {name}')
if hashlib.sha256(OUT.read_bytes()).hexdigest()!=checksum.read_text().split()[0]: raise RuntimeError('detached checksum mismatch')
print({'archive':str(OUT),'size_bytes':OUT.stat().st_size,'payload_files':len(payload),'entries':len(payload)+1,'sha256':sha,'zip_integrity':'PASS','inventory_hashes':'PASS','source_blobs_verified':len(source_blob_ids),'excluded_source_files':len(exclude)})
