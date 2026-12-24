"""Read-only deployment probes. No form submissions or private data capture."""
import json,time,statistics
from pathlib import Path
import requests
from playwright.sync_api import sync_playwright
out=Path('docs/evidence/POST_DEPLOYMENT_QA'); results={}
for name,base in [('local','http://127.0.0.1:8501'),('public','https://net-uniprotkb-villas-viewer.trycloudflare.com')]:
 row={'http':[]}
 for path in ('/_stcore/health','/'):
  for _ in range(3):
   start=time.perf_counter()
   try:
    r=requests.get(base+path,timeout=20,allow_redirects=False)
    row['http'].append({'path':path,'status':r.status_code,'ms':round((time.perf_counter()-start)*1000),'bytes':len(r.content),'content_type':r.headers.get('content-type')})
   except requests.RequestException as e: row['http'].append({'path':path,'error':type(e).__name__})
 try:
  with sync_playwright() as p:
   browser=p.chromium.launch(); context=browser.new_context(viewport={'width':1440,'height':900}); page=context.new_page(); ws=[]; errors=[]
   page.on('websocket',lambda sock:ws.append({'connected':True,'closed':False}))
   page.on('pageerror',lambda err:errors.append(type(err).__name__))
   start=time.perf_counter(); page.goto(base,wait_until='domcontentloaded',timeout=30000)
   page.get_by_role('radio',name='English',exact=True).wait_for(timeout=30000)
   row['browser']={'ready_ms':round((time.perf_counter()-start)*1000),'websockets':len(ws),'page_errors':errors,'title':page.title()}
   mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True); mp=mobile.new_page()
   mp.goto(base,wait_until='domcontentloaded',timeout=30000); mp.get_by_role('radio',name='English',exact=True).wait_for(timeout=30000)
   row['mobile']={'viewport':[390,844],'body_width':mp.evaluate('document.documentElement.scrollWidth'),'language_control_visible':True}
   mobile.close(); context.close(); browser.close()
 except Exception as e: row['browser_error']=type(e).__name__+': '+str(e).splitlines()[0][:200]
 results[name]=row
(out/'deployment_probe.json').write_text(json.dumps(results,indent=2)); print(json.dumps(results,indent=2))
