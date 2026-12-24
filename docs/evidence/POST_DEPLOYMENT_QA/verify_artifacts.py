import sys, json, hashlib, tempfile, subprocess
from pathlib import Path
from decimal import Decimal as D, localcontext
sys.path.insert(0,str(Path.cwd()))
sys.path.insert(0,str(Path(__file__).parent))
from audit_fixture import make_contract
from engine.economics import calculate_economics
import importlib.util
spec=importlib.util.spec_from_file_location("econfixture","tests/test_economics_engine.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
out=Path(__file__).parent
r=calculate_economics(m.fixture())
with localcontext() as ctx:
 ctx.prec=50
 expected={"production_cost_per_acre":D(75000),"total_production_cost":D(75000)*D('3.5'),
 "total_expected_production":D(35)*D('3.5'),"total_expected_production_kg":D(35)*D('3.5')*40,
 "total_gross_revenue":D(35)*D('3.5')*3000,"total_net_profit":D(35)*D('3.5')*3000-D(75000)*D('3.5'),
 "roi_percent":D(105000)/D(262500)*100,"break_even_price_per_yield_unit":D(262500)/D('122.5'),
 "break_even_yield_per_acre":D(75000)/3000,"seasonal_budget_balance":D(300000)-D(262500)}
 checks={k:{"expected":str(v),"actual":str(r.metrics[k].value),"pass":v==r.metrics[k].value} for k,v in expected.items()}
(out/'independent_economics.json').write_text(json.dumps(checks,indent=2))
manifest=json.loads(Path('docs/evidence/M05/automated/run_20261216T155254+0500/snapshot_preservation_hashes.json').read_text())
hashes=[{"path":f["path"],"expected":f["expected_sha256"],"actual":hashlib.sha256(Path(f["path"]).read_bytes()).hexdigest()} for f in manifest["files"]]
(out/'snapshot_hashes.json').write_text(json.dumps(hashes,indent=2))
with tempfile.TemporaryDirectory() as tmp:
 contract,private=make_contract(Path(tmp))
 from services.farm_report import build_farm_report
 folder=out/'pdfs'; folder.mkdir(exist_ok=True)
 for lang in ('en','ur','pa'):
  try:
   pdf=build_farm_report(contract,lang); (folder/f'{lang}.pdf').write_bytes(pdf)
   subprocess.run(['pdftoppm','-f','1','-l','1','-scale-to','1100','-png',str(folder/f'{lang}.pdf'),str(folder/lang)],check=True)
   print(lang,len(pdf))
  except Exception as exc: print(lang,type(exc).__name__,str(exc))
print('economics',all(x['pass'] for x in checks.values()),'snapshots',sum(x['expected']==x['actual'] for x in hashes))
