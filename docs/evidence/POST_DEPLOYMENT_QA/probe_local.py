import json,time,requests
from pathlib import Path
from playwright.sync_api import sync_playwright
base='http://127.0.0.1:8501'; result={'http':[]}
for path in ('/_stcore/health','/'):
 for _ in range(3):
  start=time.perf_counter()
  try:
   r=requests.get(base+path,timeout=10,allow_redirects=False); result['http'].append({'path':path,'status':r.status_code,'ms':round(1000*(time.perf_counter()-start))})
  except requests.RequestException as exc: result['http'].append({'path':path,'error':type(exc).__name__})
try:
 with sync_playwright() as p:
  browser=p.chromium.launch()
  for name,options in [('desktop',{'viewport':{'width':1440,'height':900}}),('mobile',{'viewport':{'width':390,'height':844},'is_mobile':True,'has_touch':True})]:
   ctx=browser.new_context(**options); page=ctx.new_page(); ws=[]; errors=[]
   page.on('websocket',lambda sock:ws.append(True)); page.on('pageerror',lambda exc:errors.append(type(exc).__name__))
   start=time.perf_counter(); page.goto(base,wait_until='domcontentloaded',timeout=20000)
   page.locator('[data-testid="stAppViewContainer"]').wait_for(timeout=20000)
   page.get_by_text('Plan with evidence.',exact=False).first.wait_for(timeout=20000)
   result[name]={'ready_ms':round(1000*(time.perf_counter()-start)),'websocket_count':len(ws),'page_errors':errors,'document_width':page.evaluate('document.documentElement.scrollWidth')}
   ctx.close()
  browser.close()
except Exception as exc: result['browser_error']=type(exc).__name__
Path('docs/evidence/POST_DEPLOYMENT_QA/local_deployment.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
