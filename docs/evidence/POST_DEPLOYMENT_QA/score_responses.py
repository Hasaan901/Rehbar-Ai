"""Audit scoring of observed outputs; completeness judgments are manually assigned."""
import json,statistics,re
from pathlib import Path
p=Path(__file__).parent
rows=sum((json.loads((p/f).read_text()) for f in ('genuine_queries.json','supplemental_queries.json')),[])
complete_primary={'en-04','ur-03','ur-04','pa-03'}
complete_extra={'extra-en-02','extra-en-03','extra-en-04','extra-en-05','extra-en-06',
'extra-ur-02','extra-ur-04','extra-ur-06',
'extra-pa-01','extra-pa-02','extra-pa-03','extra-pa-04','extra-pa-05','extra-pa-06'}
scored=[]
for r in rows:
 if r['kind']!='generated': continue
 numeric=re.findall(r'\d+(?:\.\d+)?',r['text'])
 scored.append({'id':r['id'],'complete':r['id'] in complete_primary|complete_extra,
 'numeric_tokens':numeric,'numbers_in_context':all(v in {'121.3063','18.7812'} for v in numeric),
 'private_values_absent':r.get('private_values_absent'),
 'note': 'wrong requested field or partial multipart answer' if r['id'] not in complete_primary|complete_extra else 'requested field answered'})
calls=[r for r in rows if r['generator_calls']]
lat=[r['latency_ms'] for r in calls]
tps=[r['metrics']['eval_count']/(r['metrics']['eval_duration']/1e9) for r in rows if r['kind']=='generated' and r.get('metrics',{}).get('eval_duration')]
summary={'workflow_requests':len(rows),'actual_calls':len(calls),'accepted':len(scored),
 'rejected_after_call':sum(r['kind']!='generated' for r in calls),
 'preflight_fallback':sum(not r['generator_calls'] for r in rows),
 'complete_accepted':sum(r['complete'] for r in scored),
 'numeric_accepted':sum(bool(r['numeric_tokens']) for r in scored),
 'numeric_tokens_in_context':sum(bool(r['numeric_tokens']) and bool(r['numbers_in_context']) for r in scored),
 'median_call_workflow_ms':statistics.median(lat),'max_call_workflow_ms':max(lat),
 'median_accepted_tokens_per_second':statistics.median(tps),'scored':scored}
(p/'response_scoring.json').write_text(json.dumps(summary,indent=2))
print(json.dumps({k:v for k,v in summary.items() if k!='scored'},indent=2))
