"""Deterministic missingness experiment preparation; never alters source files."""
from __future__ import annotations
import argparse
from datetime import date
import json
from pathlib import Path
import random
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))

def historical_replay(records: list[dict], decision_date: str) -> list[dict]:
    cutoff=date.fromisoformat(decision_date)
    selected=[dict(r) for r in records if date.fromisoformat(r["date"]) <= cutoff]
    if any(date.fromisoformat(r["date"]) > cutoff for r in selected):
        raise ValueError("Temporal leakage detected.")
    return selected

def degrade_records(records: list[dict], *, missing_rate: float, seed: int, parameters: tuple[str,...]) -> tuple[list[dict],dict]:
    if not 0 <= missing_rate <= 1: raise ValueError("missing_rate must be in [0,1].")
    rng=random.Random(seed); out=[dict(r) for r in records]; changed=[]
    for row in out:
        for field in parameters:
            if row.get(field) is not None and rng.random() < missing_rate:
                row[field]=None; changed.append({"date":row["date"],"field":field})
    return out,{"synthetic_variant":True,"seed":seed,"requested_missing_rate":missing_rate,"changed_values":len(changed),"mask":changed}

def main() -> int:
    parser=argparse.ArgumentParser(); parser.add_argument("snapshot",type=Path); parser.add_argument("--decision-date")
    parser.add_argument("--missing-rate",type=float,default=0); parser.add_argument("--seed",type=int,default=20261215); parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args(); manifest=json.loads((args.snapshot/"manifest.json").read_text()); raw=(args.snapshot/manifest["normalized_file"]).read_bytes()
    import hashlib
    if hashlib.sha256(raw).hexdigest()!=manifest["normalized_sha256"]: raise SystemExit("Snapshot checksum mismatch")
    records=json.loads(raw)
    if args.decision_date: records=historical_replay(records,args.decision_date)
    variant,change=degrade_records(records,missing_rate=args.missing_rate,seed=args.seed,parameters=("temperature_mean_c","temperature_max_c","temperature_min_c","precipitation_mm"))
    args.output.mkdir(parents=True,exist_ok=False)
    (args.output/"variant.json").write_text(json.dumps(variant,separators=(",",":")),encoding="utf-8")
    (args.output/"transformation.json").write_text(json.dumps({"source_dataset_id":manifest["dataset_id"],**change},indent=2),encoding="utf-8")
    return 0
if __name__=="__main__": raise SystemExit(main())
