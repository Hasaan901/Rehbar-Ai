import json,subprocess,time,os
from pathlib import Path
rows=[]
for _ in range(60):
 output=subprocess.check_output(['ps','-Ao','pid=,rss=,pcpu=,comm=,args='],text=True)
 processes=[]
 for line in output.splitlines():
  parts=line.split(None,4)
  if len(parts)!=5: continue
  pid,rss,cpu,comm,args=parts
  if 'ollama' in Path(comm).name.lower(): label='ollama'
  elif 'streamlit run app.py' in args or ('streamlit run' in args and 'lums-Hack/app.py' in args): label='streamlit'
  else: continue
  processes.append({'kind':label,'rss_mib':round(int(rss)/1024,1),'cpu_percent':float(cpu)})
 rows.append({'timestamp':time.time(),'processes':processes}); time.sleep(2)
Path('docs/evidence/POST_DEPLOYMENT_QA/resource_samples.json').write_text(json.dumps(rows,indent=2))
