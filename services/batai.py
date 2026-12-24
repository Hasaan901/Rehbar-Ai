"""Sharecropper (Batai) & Tenant Protection Mode (Upgrade B).

Supports 3 tenure modes:
- owner: 100% revenue & cost belong to farmer
- lease: cash lease (Theka) — tenant pays fixed rent, keeps 100% of harvest
- batai_50_50: 50/50 sharecropper split — landlord & tenant share gross harvest
  50/50 and share eligible input costs transparently (default 50/50).

Produces a tamper-evident SHA-256 verification hash and printable EN/UR/PA
Harvest Settlement Sheet HTML (suitable for browser Print -> Save as PDF).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import html
import json

TENURE_TYPES = ("owner", "lease", "batai_50_50")

TENURE_LABELS = {
    "owner": {"en": "Owner (Malik)", "ur": "مالک (خود کاشت)", "pa": "مالک (خود کاشت)"},
    "lease": {"en": "Cash Lease (Theka)", "ur": "ٹھیکہ (نقد کرایہ)", "pa": "ٹھیکہ (نقد کرایہ)"},
    "batai_50_50": {"en": "Sharecropper (Batai 50/50)", "ur": "بٹائی 50/50 (مزارعہ)", "pa": "وٹائی 50/50 (مزارعہ)"},
}


def tenure_label(tenure_type: str, lang_code: str = "en") -> str:
    bucket = TENURE_LABELS.get(tenure_type, TENURE_LABELS["owner"])
    return bucket.get(lang_code, bucket["en"])


@dataclass(frozen=True)
class TenureSettlement:
    tenure_type: str
    currency: str
    district_name: str
    crop_id: str
    acreage: float
    gross_revenue: float
    total_input_cost: float
    lease_rent: float
    farmer_revenue_share: float
    landlord_revenue_share: float
    farmer_cost_share: float
    landlord_cost_share: float
    farmer_net_income: float
    landlord_net_income: float
    tenant_cost_share_pct: float
    generated_at: str
    verification_hash: str
    notes: str


def calculate_tenure_settlement(
    *,
    tenure_type: str,
    gross_revenue: float,
    total_input_cost: float,
    acreage: float,
    crop_id: str,
    district_name: str,
    currency: str = "PKR",
    lease_rent: float = 0.0,
    tenant_cost_share_pct: float = 50.0,
    generated_at: str | None = None,
) -> TenureSettlement:
    """Calculate fair, deterministic harvest settlement split."""
    if tenure_type not in TENURE_TYPES:
        raise ValueError(f"Unsupported tenure_type: {tenure_type}")
    if acreage <= 0:
        raise ValueError("Acreage must be greater than zero.")
    if gross_revenue < 0 or total_input_cost < 0 or lease_rent < 0:
        raise ValueError("Revenue, cost, and rent must be non-negative.")
    if not (0.0 <= tenant_cost_share_pct <= 100.0):
        raise ValueError("tenant_cost_share_pct must be between 0 and 100.")

    timestamp = generated_at or datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

    if tenure_type == "owner":
        farmer_rev = round(gross_revenue, 2)
        landlord_rev = 0.0
        farmer_cost = round(total_input_cost, 2)
        landlord_cost = 0.0
        notes = "Owner cultivation: 100% revenue and 100% input costs belong to the farmer."
        eff_rent = 0.0
    elif tenure_type == "lease":
        farmer_rev = round(gross_revenue, 2)
        landlord_rev = 0.0
        eff_rent = round(lease_rent, 2)
        farmer_cost = round(total_input_cost + eff_rent, 2)
        landlord_cost = 0.0
        notes = f"Cash Lease (Theka): tenant keeps 100% harvest after fixed rent of {eff_rent:,.0f} {currency}."
    else:  # batai_50_50
        farmer_rev = round(gross_revenue * 0.50, 2)
        landlord_rev = round(gross_revenue - farmer_rev, 2)
        cost_ratio = tenant_cost_share_pct / 100.0
        farmer_cost = round(total_input_cost * cost_ratio, 2)
        landlord_cost = round(total_input_cost - farmer_cost, 2)
        eff_rent = 0.0
        notes = (
            f"Batai 50/50 Sharecropper Settlement: harvest split 50% tenant / 50% landlord; "
            f"shared input costs split {tenant_cost_share_pct:.0f}% tenant / {100.0 - tenant_cost_share_pct:.0f}% landlord."
        )

    farmer_net = round(farmer_rev - farmer_cost, 2)
    landlord_net = round(landlord_rev - landlord_cost + (eff_rent if tenure_type == "lease" else 0.0), 2)

    canonical_payload = json.dumps({
        "tenure_type": tenure_type,
        "currency": currency,
        "district_name": district_name,
        "crop_id": crop_id,
        "acreage": round(acreage, 4),
        "gross_revenue": round(gross_revenue, 2),
        "total_input_cost": round(total_input_cost, 2),
        "lease_rent": eff_rent,
        "farmer_revenue_share": farmer_rev,
        "landlord_revenue_share": landlord_rev,
        "farmer_cost_share": farmer_cost,
        "landlord_cost_share": landlord_cost,
        "farmer_net_income": farmer_net,
        "landlord_net_income": landlord_net,
        "generated_at": timestamp,
    }, sort_keys=True)
    digest = hashlib.sha256(canonical_payload.encode("utf-8")).hexdigest()[:16].upper()

    return TenureSettlement(
        tenure_type=tenure_type,
        currency=currency,
        district_name=district_name,
        crop_id=crop_id,
        acreage=round(acreage, 2),
        gross_revenue=round(gross_revenue, 2),
        total_input_cost=round(total_input_cost, 2),
        lease_rent=eff_rent,
        farmer_revenue_share=farmer_rev,
        landlord_revenue_share=landlord_rev,
        farmer_cost_share=farmer_cost,
        landlord_cost_share=landlord_cost,
        farmer_net_income=farmer_net,
        landlord_net_income=landlord_net,
        tenant_cost_share_pct=tenant_cost_share_pct,
        generated_at=timestamp,
        verification_hash=f"BATAI-{digest}",
        notes=notes,
    )


def render_settlement_sheet_html(settlement: TenureSettlement, lang_code: str = "en") -> str:
    """Return a clean, printable, privacy-scrubbed HTML Harvest Settlement Sheet."""
    rtl = lang_code in {"ur", "pa"}
    direction = "rtl" if rtl else "ltr"
    title = {
        "en": "Harvest & Batai Settlement Sheet (Privacy-Scrubbed)",
        "ur": "فصل اور بٹائی تصفیہ شیٹ (پرائیویسی محفوظ)",
        "pa": "فصل تے وٹائی حساب شیٹ (پرائیویسی محفوظ)",
    }.get(lang_code, "Harvest & Batai Settlement Sheet")

    t_label = tenure_label(settlement.tenure_type, lang_code)
    h_farmer = {"en": "Tenant / Farmer Share", "ur": "مزارعہ / کسان کا حصہ", "pa": "مزارعہ / کسان دا حصہ"}.get(lang_code, "Tenant / Farmer Share")
    h_landlord = {"en": "Landlord Share", "ur": "مالک زمین کا حصہ", "pa": "زمیندار دا حصہ"}.get(lang_code, "Landlord Share")
    h_metric = {"en": "Item", "ur": "مد", "pa": "مد"}.get(lang_code, "Item")
    r_gross = {"en": "Gross Harvest Revenue", "ur": "کل پیداوار کی مالیت", "pa": "کل فصل دی مالیت"}.get(lang_code, "Gross Harvest Revenue")
    r_cost = {"en": "Total Input Costs", "ur": "کل لاگت (کھاد/بیج/ڈیزل)", "pa": "کل خرچہ (کھاد/بیج/ڈیزل)"}.get(lang_code, "Total Input Costs")
    r_net = {"en": "Net Final Settlement", "ur": "خالص حتمی حصہ", "pa": "خالص آخری حصہ"}.get(lang_code, "Net Final Settlement")

    return f"""<!DOCTYPE html>
<html lang="{html.escape(lang_code)}" dir="{direction}">
<head>
<meta charset="utf-8"/>
<title>{html.escape(title)}</title>
<style>
  body {{ font-family: "Noto Nastaliq Urdu", system-ui, sans-serif; margin: 24px; color: #183024; }}
  .sheet {{ border: 2px solid #1b4332; border-radius: 10px; padding: 20px; max-width: 720px; }}
  h1 {{ margin: 0 0 8px 0; color: #1b4332; font-size: 20px; }}
  .meta {{ font-size: 13px; color: #476054; margin-bottom: 14px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
  th, td {{ border: 1px solid #cbd5d0; padding: 8px 10px; text-align: {"right" if rtl else "left"}; }}
  th {{ background: #edf5ef; }}
  .net {{ font-weight: bold; background: #f6fbf7; }}
  .stamp {{ margin-top: 16px; padding: 10px; background: #edf5ef; border-radius: 6px; font-family: monospace; font-size: 12px; }}
  .note {{ margin-top: 10px; font-size: 12px; color: #52665c; }}
</style>
</head>
<body>
<div class="sheet">
  <h1>{html.escape(title)}</h1>
  <div class="meta">
    <strong>{html.escape(t_label)}</strong> &bull;
    {html.escape(settlement.district_name)} &bull;
    {html.escape(settlement.crop_id.replace('_', ' ').title())} &bull;
    {settlement.acreage:g} acres &bull;
    {html.escape(settlement.generated_at)}
  </div>
  <table>
    <thead>
      <tr>
        <th>{html.escape(h_metric)}</th>
        <th>{html.escape(h_farmer)}</th>
        <th>{html.escape(h_landlord)}</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>{html.escape(r_gross)}</td>
        <td>{settlement.farmer_revenue_share:,.0f} {html.escape(settlement.currency)}</td>
        <td>{settlement.landlord_revenue_share:,.0f} {html.escape(settlement.currency)}</td>
      </tr>
      <tr>
        <td>{html.escape(r_cost)}</td>
        <td>{settlement.farmer_cost_share:,.0f} {html.escape(settlement.currency)}</td>
        <td>{settlement.landlord_cost_share:,.0f} {html.escape(settlement.currency)}</td>
      </tr>
      <tr class="net">
        <td>{html.escape(r_net)}</td>
        <td>{settlement.farmer_net_income:,.0f} {html.escape(settlement.currency)}</td>
        <td>{settlement.landlord_net_income:,.0f} {html.escape(settlement.currency)}</td>
      </tr>
    </tbody>
  </table>
  <div class="note">{html.escape(settlement.notes)}</div>
  <div class="stamp">Verification Stamp: {html.escape(settlement.verification_hash)} | Personal names &amp; GPS coordinates excluded (M09 privacy standard).</div>
</div>
</body>
</html>"""
