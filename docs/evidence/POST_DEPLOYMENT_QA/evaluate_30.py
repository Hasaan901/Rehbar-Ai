"""Reproducible 24-case M07-B evaluation using synthetic producer outputs."""
from __future__ import annotations
import importlib.util, json, os, tempfile, time, unicodedata
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd()))
from engine.economic_scenarios import demo_adjustments, run_scenarios, run_sensitivity
from engine.rotation import load_comparison_policy
from models.assistant_evidence import serialize_context
from models.economic_scenarios import SensitivitySetting
from models.farm_profile import validate_profile_input
from services.assistant import check_ollama, generate_structured
from services.assistant_context import build_current_evidence
from services.assistant_workflow import explain, _compact_contract, _required_domains, _prompt, _response_schema_for_domains, _evidence_statement_citations, CONTEXT_LIMIT, OUTPUT_RESERVATION, _numbers
from services.economics_service import calculate_base, compare_crop_inputs, dependency_fingerprint
from services.knowledge_base import load_knowledge_base
from services.rotation_service import get_validated_active_farm, load_offline_climate_context, compare_farm_rotation
from storage.database import initialize_database
from storage.farm_repository import FarmRepository

spec=importlib.util.spec_from_file_location("assistant_context_tests", "tests/test_assistant_context.py")
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
econ_input=mod.economic_input

def make_contract(tmp: Path):
    db=tmp/"synthetic-eval.sqlite3"; initialize_database(db); repo=FarmRepository(db)
    created=repo.create_profile(validate_profile_input({"farm_name":"Synthetic QA Farm","district_id":"sheikhupura",
      "acreage":"2.5","previous_crop":"rice","next_season":"rabi","irrigation_access":"limited",
      "soil_texture":"loamy","seasonal_budget_pkr":"300000"}))
    profile=repo.get_profile(created.id); snapshot=get_validated_active_farm(db)
    climate=load_offline_climate_context(snapshot)
    rotation=compare_farm_rotation(snapshot,intended_crop_id="wheat",analysis_mode="evidence_first",climate_context=climate)
    inputs=econ_input(acreage=Decimal(str(profile.acreage)),seasonal_budget_pkr=Decimal(profile.seasonal_budget_pkr))
    adjustments=demo_adjustments(inputs.provenance); sensitivity=SensitivitySetting(Decimal("10"))
    base=calculate_base(inputs); scenarios=run_scenarios(inputs,adjustments); sens=run_sensitivity(inputs,sensitivity)
    comparison=compare_crop_inputs({"wheat":inputs},adjustments)
    farm_context=mod._farm_context(profile)
    fp=dependency_fingerprint(inputs=inputs,farm_id=profile.id,farm_acreage=Decimal(str(profile.acreage)),
       scenarios=adjustments,sensitivity=sensitivity,rotation_identity=rotation["input_fingerprint"],
       comparison_crops=("wheat",),comparison_inputs={"wheat":inputs},farm_context=farm_context)
    economics={"schema_version":1,"engine_version":"1.0.0","base":base["base"].to_dict(),"warnings":base["warnings"],
       "scenarios":scenarios,"sensitivity":sens,"crop_comparison":{"comparable":comparison["comparable"],
       "leader_crop_id":comparison["leader_crop_id"],"tied_crop_ids":comparison["tied_crop_ids"],
       "results":{k:v.to_dict() for k,v in comparison["results"].items()},"scenario_coverage":comparison["scenario_coverage"],
       "limitations":comparison["limitations"]},"assumptions":base["assumptions"],"limitations":base["limitations"],
       "status":"valid","dependency_fingerprint":fp}
    state={"rotation_result":rotation,"rotation_generated_at":datetime.now(timezone.utc).isoformat(),"economics_result":economics,
      "assistant_economics_snapshot":{"inputs":inputs,"farm_id":profile.id,"scenarios":adjustments,"sensitivity":sensitivity,
      "comparison_crops":("wheat",),"comparison_inputs":{"wheat":inputs},
      "rotation_identity":rotation["input_fingerprint"],"area_source":"farm_profile",
      "budget_source":"farm_profile","fingerprint":fp},"economics_generated_at":datetime.now(timezone.utc).isoformat()}
    return build_current_evidence(state,database_path=str(db)), ("Synthetic QA Farm",str(profile.id))


def script_share(text: str, lang: str) -> float:
    ranges={"ur":lambda c:"ARABIC" in unicodedata.name(c,""),"pa":lambda c:"ARABIC" in unicodedata.name(c,"")}
    if lang=="en": return sum(c.isascii() and c.isalpha() for c in text)/max(1,sum(c.isalpha() for c in text))
    pred=ranges[lang]
    return sum(bool(pred(c) and c.isalpha()) for c in text)/max(1,sum(c.isalpha() for c in text))

QUESTIONS = {
 "en": ["What is the farm acreage?", "What soil and irrigation are recorded for the farm?", "What is the historical rainfall?", "What is the historical temperature?", "Why did crop rotation abstain?", "What is the economic profit?", "What is the economic production cost?", "What is the economic budget balance?", "How does economic sensitivity change profit?", "What historical rainfall and temperature are recorded?"],
 "ur": ["فارم کا رقبہ کتنا ہے؟", "فارم کی مٹی اور آبپاشی کیا درج ہے؟", "تاریخی بارش کتنی ہے؟", "تاریخی درجہ حرارت کیا ہے؟", "فصلوں کی گردش نے درجہ بندی کیوں روکی؟", "معاشی منافع کتنا ہے؟", "معاشی پیداواری لاگت کتنی ہے؟", "معاشی بجٹ کا فرق کتنا ہے؟", "معاشی حساسیت سے منافع کیسے بدلتا ہے؟", "تاریخی بارش اور درجہ حرارت کیا ہیں؟"],
 "pa": ["کھیت دا رقبہ کنا اے؟", "کھیت دی مٹی تے آبپاشی کیہ درج اے؟", "پچھلی بارش کنی اے؟", "پچھلا درجہ حرارت کیہ اے؟", "فصل دی واری نے درجہ بندی کیوں روکی؟", "معاشی منافع کنا اے؟", "معاشی پیداواری خرچہ کنا اے؟", "معاشی بجٹ دا فرق کنا اے؟", "معاشی حساسیت نال منافع کیویں بدلدا اے؟", "پچھلی بارش تے درجہ حرارت کیہ نیں؟"]}
rows=[]
with tempfile.TemporaryDirectory(prefix="kisan-post-qa-") as folder:
 contract,private=make_contract(Path(folder))
 status=check_ollama(model="qwen2.5:7b")
 if not status.available or not status.model_available: raise SystemExit("Local model unavailable")
 for lang,questions in QUESTIONS.items():
  for i,q in enumerate(questions,1):
   captured={}; calls=[]
   def real_generator(*args,**kwargs):
    calls.append(1); response=generate_structured(*args,**kwargs); captured.update(response); return response
   result=explain(contract,q,lang,private_values=private,model_available=True,generator=real_generator)
   nums=_numbers(result.text); context_nums=_numbers(result.serialized_evidence)
   row={"id":f"{lang}-{i:02}","language":lang,"question":q,"generator_calls":len(calls),"model": "qwen2.5:7b" if calls else None,
     "kind":result.kind,"reason":result.reason,"text":result.text,"latency_ms":result.latency_ms,"prompt_bytes":result.prompt_bytes,
     "evidence_refs":list(result.evidence_refs),"numeric_tokens":[str(n) for n in sorted(nums)],"numbers_in_context":nums<=context_nums,
     "private_values_absent":not any(v and v in result.text for v in private),
     "script_share":round(script_share(result.text,lang),3),"model_response":captured.get("response"),
     "metrics":{k:captured[k] for k in ("load_duration","total_duration","prompt_eval_count","eval_count","eval_duration","done_reason") if k in captured}}
   rows.append(row)
   Path('docs/evidence/POST_DEPLOYMENT_QA/genuine_queries.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
   print(row['id'],row['kind'],row['reason'],row['latency_ms'],flush=True)
