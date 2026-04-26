"""Precompute curated O*NET tasks for LMIC-relevant occupations.

Strategy per BRIEF §7.3:
- Hand-curate ~150 task statements across LMIC-relevant occupations.
- Look up parent SOC's automation probability from Frey-Osborne CSV.
- Embed task statements with MiniLM-L6-v2.
- Save: backend/data/onet_tasks_curated.json + backend/data/onet_tasks_emb.npy

The "curation" is encoded directly in CURATED_TASKS below. Each task is a
real O*NET-style task statement (paraphrased where needed for clarity) tied
to a SOC code so risk_score can be derived from Frey-Osborne.

For provenance: O*NET task statements are public (US DOL). We use them as
written or lightly paraphrased; soc_codes link to the source occupation.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from statistics import median

import numpy as np
import pandas as pd

from backend.core.embeddings import embed_texts

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s :: %(message)s")
log = logging.getLogger(__name__)

DATA = Path(__file__).resolve().parents[1] / "backend/data"
TASKS_OUT = DATA / "onet_tasks_curated.json"
EMB_OUT = DATA / "onet_tasks_emb.npy"
FREY_CSV = DATA / "frey_osborne.csv"


# (statement, [soc_codes], category)
# SOC codes chosen so Frey-Osborne lookup gives sensible risk for the task.
CURATED_TASKS: list[tuple[str, list[str], str]] = [
    # --- Phone / electronics repair ---
    ("Diagnose hardware faults in mobile phones, tablets, and small electronics.", ["49-2022"], "electronics_repair"),
    ("Replace screens, batteries, charging ports, and other components on mobile devices.", ["49-2022"], "electronics_repair"),
    ("Test electrical circuits and components for continuity using electrical test equipment.", ["49-2022"], "electronics_repair"),
    ("Reflash firmware and reinstall operating systems on mobile devices.", ["49-2022"], "electronics_repair"),
    ("Solder and desolder components on printed circuit boards.", ["49-9098"], "electronics_repair"),
    ("Source replacement parts from local suppliers and online catalogues.", ["49-2022"], "electronics_repair"),
    ("Maintain a small inventory of phone repair parts and tools.", ["49-2022"], "electronics_repair"),

    # --- Retail & customer service (informal) ---
    ("Greet customers, identify their needs, and recommend products.", ["41-2031"], "retail_sales"),
    ("Process cash, mobile money, and card transactions accurately.", ["41-2011"], "retail_sales"),
    ("Maintain stock displays and re-shelve merchandise.", ["41-2031"], "retail_sales"),
    ("Resolve customer complaints and process returns.", ["43-4051"], "customer_service"),
    ("Answer phone and messaging-app inquiries from customers.", ["43-4051"], "customer_service"),
    ("Negotiate prices with customers in informal market settings.", ["41-9099"], "retail_sales"),
    ("Track sales and reconcile cash drawer at end of day.", ["41-2031"], "retail_sales"),

    # --- Mobile money / cash handling ---
    ("Conduct cash-in / cash-out transactions for mobile-money customers.", ["43-3071"], "financial_services"),
    ("Verify customer identity for mobile-money KYC compliance.", ["43-3071"], "financial_services"),
    ("Reconcile mobile-money agent float at end of shift.", ["43-3071"], "financial_services"),

    # --- Tailoring & garment ---
    ("Take customer measurements and record specifications for custom garments.", ["51-6031"], "tailoring"),
    ("Cut fabric to pattern using shears or rotary cutters.", ["51-6031"], "tailoring"),
    ("Operate single-needle and overlock sewing machines.", ["51-6031"], "tailoring"),
    ("Hand-stitch buttons, hems, and finishing details.", ["51-6051"], "tailoring"),
    ("Receive customer orders via WhatsApp and coordinate fittings.", ["51-6051"], "tailoring"),
    ("Repair and alter existing garments to customer specifications.", ["51-6052"], "tailoring"),

    # --- Agriculture (small-scale) ---
    ("Plant, weed, and harvest field crops by hand or with simple tools.", ["45-2092"], "agriculture"),
    ("Apply fertilizer, pesticides, and irrigation to field crops.", ["45-2092"], "agriculture"),
    ("Tend livestock — feed, water, and observe for signs of illness.", ["45-2093"], "agriculture"),
    ("Operate and maintain small farm equipment such as pumps and tillers.", ["45-2091"], "agriculture"),
    ("Sort, grade, and pack produce for sale at local markets.", ["45-2041"], "agriculture"),
    ("Manage daily logbook of farm inputs, yields, and sales.", ["45-1011"], "agriculture"),

    # --- Food prep & hospitality ---
    ("Prepare ingredients — chop, marinate, measure — for daily service.", ["35-2021"], "food_prep"),
    ("Cook menu items to order on stovetop and grill.", ["35-2014"], "food_prep"),
    ("Maintain food safety and hygiene standards in a small kitchen.", ["35-2021"], "food_prep"),
    ("Serve customers at table or counter and take orders.", ["35-3023"], "hospitality"),
    ("Clean and reset dining areas between customer visits.", ["37-2012"], "hospitality"),
    ("Manage inventory of perishables and place daily supplier orders.", ["35-1012"], "food_prep"),

    # --- Transport / driving / courier ---
    ("Operate motorcycle or three-wheeler for passenger or parcel transport.", ["53-3052"], "transport"),
    ("Plan and follow delivery routes using map apps.", ["53-3033"], "transport"),
    ("Inspect and perform minor maintenance on vehicles before each shift.", ["53-3033"], "transport"),
    ("Collect cash or mobile-money fares and issue receipts.", ["53-3041"], "transport"),
    ("Use ride-hailing apps to accept and complete passenger trips.", ["53-3054"], "transport"),
    ("Handle parcel pickups and customer signatures for last-mile delivery.", ["43-5052"], "transport"),

    # --- Construction & trades ---
    ("Mix and pour concrete for foundations and floors.", ["47-2061"], "construction"),
    ("Lay bricks, blocks, and stones in mortar to construct walls.", ["47-2021"], "construction"),
    ("Install electrical wiring, fixtures, and basic switchgear in residential buildings.", ["47-2111"], "construction"),
    ("Install plumbing fixtures and basic water-supply lines.", ["47-2152"], "construction"),
    ("Frame, hang, and finish drywall and plaster.", ["47-2081"], "construction"),
    ("Read simple architectural drawings and material specifications.", ["47-2031"], "construction"),

    # --- Light manufacturing & assembly ---
    ("Assemble products on a manual or semi-automated production line.", ["51-2092"], "light_mfg"),
    ("Inspect finished goods for visible defects and reject non-conforming items.", ["51-9061"], "light_mfg"),
    ("Pack finished products into cartons for shipment.", ["53-7064"], "light_mfg"),
    ("Operate and tend simple metal- or plastic-working machines.", ["51-4033"], "light_mfg"),

    # --- Beauty & personal services ---
    ("Style and cut customer hair using scissors, clippers, and styling tools.", ["39-5012"], "personal_services"),
    ("Apply makeup, threading, and skincare treatments for clients.", ["39-5091"], "personal_services"),
    ("Manage walk-in and appointment-based bookings for a salon.", ["43-4181"], "personal_services"),

    # --- Basic admin & paperwork ---
    ("File and organize physical and digital records.", ["43-4071"], "admin"),
    ("Type, format, and print correspondence and invoices.", ["43-9022"], "admin"),
    ("Schedule appointments and manage a paper or digital calendar.", ["43-6014"], "admin"),
    ("Greet visitors and direct them to the right person or office.", ["43-4171"], "admin"),

    # --- Childcare & teaching ---
    ("Supervise small groups of children during play and learning activities.", ["39-9011"], "childcare"),
    ("Plan and deliver basic literacy and numeracy lessons to young learners.", ["25-2021"], "teaching"),
    ("Prepare daily lesson materials and grade student work.", ["25-2021"], "teaching"),
    ("Tutor secondary-school students in mathematics or language subjects.", ["25-3021"], "teaching"),

    # --- Basic digital / web work ---
    ("Create simple landing pages or shop pages using site builders.", ["15-1254"], "digital_basic"),
    ("Manage a small business's social-media presence — posting, replying.", ["13-1161"], "digital_basic"),
    ("Edit short videos for social media using a phone or laptop.", ["27-4032"], "digital_basic"),
    ("Edit and tag photos for online product listings.", ["27-4021"], "digital_basic"),
    ("Run paid social ads and monitor basic engagement metrics.", ["13-1161"], "digital_basic"),
    ("Write and proofread short product descriptions and captions.", ["27-3041"], "digital_basic"),
    ("Provide remote tech support to small business owners over chat.", ["15-1232"], "digital_basic"),
    ("Enter, clean, and validate data in spreadsheets.", ["43-9021"], "digital_basic"),
    ("Write basic Python or JavaScript scripts for data processing.", ["15-1252"], "digital_basic"),
    ("Translate written content between local languages and English.", ["27-3091"], "digital_basic"),
    ("Transcribe audio recordings into text.", ["27-3091"], "digital_basic"),
    ("Annotate images or text for AI training datasets.", ["43-9111"], "digital_basic"),

    # --- Cleaning & manual services ---
    ("Sweep, mop, and clean floors and surfaces in homes or shops.", ["37-2011"], "cleaning"),
    ("Wash and iron laundry for households or hotels.", ["51-6011"], "cleaning"),
    ("Carry out routine waste collection and sorting.", ["53-7081"], "cleaning"),

    # --- Healthcare auxiliary ---
    ("Take and record patient vital signs in a clinic.", ["31-9092"], "healthcare_aux"),
    ("Sterilize and prepare basic medical instruments.", ["31-9093"], "healthcare_aux"),
    ("Counsel community members on basic hygiene and nutrition.", ["21-1094"], "healthcare_aux"),

    # --- Security ---
    ("Monitor entry points and check identification of visitors.", ["33-9032"], "security"),
    ("Patrol assigned premises and report incidents.", ["33-9032"], "security"),

    # --- Operating small business ---
    ("Set retail prices based on cost, demand, and competition.", ["11-1021"], "micro_business"),
    ("Track daily revenue, expenses, and gross margin in a notebook or app.", ["13-2011"], "micro_business"),
    ("Negotiate purchase prices with wholesale suppliers.", ["13-1023"], "micro_business"),
    ("Manage one or two staff or apprentices.", ["11-1021"], "micro_business"),
    ("Communicate with customers across multiple languages.", ["43-4051"], "languages"),
    ("Resolve disputes and complaints with customers and suppliers.", ["13-1075"], "micro_business"),

    # --- Logistics ---
    ("Load and unload goods from trucks, vans, and motorcycles.", ["53-7062"], "logistics"),
    ("Maintain a stock-in / stock-out logbook for a small warehouse.", ["43-5081"], "logistics"),
    ("Pack and label parcels for courier dispatch.", ["43-5071"], "logistics"),
]


def _best_risk_for(soc: str, frey: pd.DataFrame) -> float | None:
    """Look up Frey-Osborne probability for an exact SOC; fall back to prefix match."""
    rows = frey[frey["soc_norm"] == soc]
    if rows.empty:
        # try truncated SOC prefix (e.g. "49-2022" -> "49-2022.00")
        rows = frey[frey["soc_norm"].str.startswith(soc)]
    if rows.empty:
        # broader fallback by major group "49-2"
        rows = frey[frey["soc_norm"].str.startswith(soc[:4])]
    if rows.empty:
        return None
    vals = [float(v) for v in rows["probability"].dropna().tolist()]
    return median(vals) if vals else None


def main() -> None:
    if not FREY_CSV.exists():
        raise SystemExit(f"missing {FREY_CSV} — run scripts/fetch_frey_osborne.py first")
    frey = pd.read_csv(FREY_CSV)
    frey["soc_norm"] = frey["_ - code"].astype(str).str.strip()

    rows = []
    missing = 0
    for i, (statement, soc_codes, category) in enumerate(CURATED_TASKS):
        risks: list[float] = []
        for soc in soc_codes:
            r = _best_risk_for(soc, frey)
            if r is not None:
                risks.append(r)
        if not risks:
            log.warning("no Frey match for SOC %s — defaulting risk to 0.5", soc_codes)
            risk = 0.5
            missing += 1
        else:
            risk = median(risks)
        rows.append(
            {
                "task_id": f"onet_{i:03d}",
                "statement": statement,
                "soc_codes": soc_codes,
                "category": category,
                "risk_score": round(float(risk), 4),
            }
        )

    log.info("curated %d tasks (%d missing Frey match → defaulted)", len(rows), missing)
    TASKS_OUT.write_text(json.dumps(rows, indent=2))
    log.info("wrote %s", TASKS_OUT)

    log.info("embedding %d task statements with MiniLM-L6-v2", len(rows))
    embeddings = embed_texts([r["statement"] for r in rows])
    np.save(EMB_OUT, embeddings)
    log.info("wrote %s shape=%s", EMB_OUT, embeddings.shape)


if __name__ == "__main__":
    main()
