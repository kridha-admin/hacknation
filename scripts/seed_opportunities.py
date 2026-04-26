"""Seed-opportunity generator for UNMAPPED — *historical / archival*.

⚠️  DO NOT RUN WITHOUT `--force`.
The canonical opportunities JSONs are now produced by `scripts/import_desktop_files.py`,
which adapts desktop-Claude's narrative-engineered curated set into v0.1 schema. This
script's data was D's earlier draft (good schema, less story-tuned). It's preserved here
as a structural reference and as a fallback if the desktop source files disappear; it
will refuse to overwrite the live JSONs unless you pass `--force`.

What this script *did* contribute, even though its data is no longer live:
  - The schema-aligned opportunity shape (ISIC `sector`, `source_note`, `esco:<slug>`
    placeholders) that the desktop adapter then drops its richer content into.
  - The `attach_growth()` pattern — sector_growth_yoy_pct denormalised from
    `ilo_youth_employment.csv` so Window B can do an O(1) lookup. The adapter
    still relies on this for the growth field.
"""

from __future__ import annotations

import csv
import json
import logging
from pathlib import Path

from backend.core.schemas import Opportunity

log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "backend" / "data"
ILO_CSV = DATA_DIR / "ilo_youth_employment.csv"


def load_ilo_growth() -> dict[tuple[str, str], float]:
    """Return {(country, sector): growth_yoy_pct} from the canonical ILO csv."""
    if not ILO_CSV.exists():
        log.warning("ILO csv missing at %s — sector growth will be None on every opp", ILO_CSV)
        return {}
    out: dict[tuple[str, str], float] = {}
    with ILO_CSV.open() as f:
        for row in csv.DictReader(f):
            out[(row["country"], row["sector"])] = float(row["growth_yoy_pct"])
    return out


def attach_growth(opps: list[dict], ilo: dict[tuple[str, str], float]) -> list[dict]:
    """Overwrite `sector_growth_yoy_pct` with the ILO value when the sector matches.

    On miss, the literal value already on the dict is preserved (with a warning),
    so the JSON stays usable even if the ILO csv is unavailable.
    """
    for o in opps:
        key = (o["country"], o["sector"])
        if key in ilo:
            o["sector_growth_yoy_pct"] = ilo[key]
        else:
            log.warning(
                "no ILO match for sector %r in %s — keeping literal %r",
                o["sector"],
                o["country"],
                o.get("sector_growth_yoy_pct"),
            )
    return opps


# ---------- Ghana — urban informal economy (Greater Accra) ----------
# Wage floors are monthly net earnings in GH₵, conservative midpoints from GLSS7,
# Ghana Statistical Service informal-sector reports, GSMA mobile-money agent surveys,
# and Jobberman Ghana wage tracker 2023.
#
# Sector growth YoY %: ILOSTAT EMP_TEMP_SEX_AGE_ECO_NB_A GHA 2022→2023 sectoral deltas,
# cross-referenced with GSMA SSA Mobile Economy 2024 (mobile financial services) and
# Energy Commission of Ghana 2023 (renewables).

GHANA_OPPS: list[dict] = [
    {
        "id": "gha_001",
        "country": "ghana",
        "title": "Phone repair shop owner",
        "description": (
            "Run an informal phone repair stall: screen replacements, board-level fault "
            "diagnosis, software flashing, accessory resale, and walk-in customer service."
        ),
        "sector": "Other services (incl. personal services, repair)",
        "isco_group": "7421",
        "required_esco_skills": [
            "esco:repair-mobile-devices",
            "esco:diagnose-electronic-faults",
            "esco:solder-electronics",
            "esco:provide-customer-service",
            "esco:manage-small-business-finances",
        ],
        "wage_floor_local": 1500.0,
        "wage_currency": "GHS",
        "sector_growth_yoy_pct": 3.5,
        "employment_type": "self_employment",
        "capital_required_local": 3000.0,
        "credential_required": None,
        "source_note": (
            "GLSS7 informal-services owner-operator monthly net (inflation-adjusted to 2024); "
            "ILOSTAT GHA repair sector annual employment growth 2022→2023."
        ),
    },
    {
        "id": "gha_002",
        "country": "ghana",
        "title": "Mobile money (MoMo) agent",
        "description": (
            "Cash-in / cash-out agent for MTN MoMo, AirtelTigo Money or Telecel Cash. "
            "Manage float, KYC customer ID checks, daily reconciliation, branding kiosk."
        ),
        "sector": "Financial and insurance activities",
        "isco_group": "5230",
        "required_esco_skills": [
            "esco:operate-mobile-money-platform",
            "esco:handle-cash",
            "esco:verify-customer-identity",
            "esco:reconcile-daily-takings",
            "esco:provide-customer-service",
        ],
        "wage_floor_local": 1200.0,
        "wage_currency": "GHS",
        "sector_growth_yoy_pct": 12.0,
        "employment_type": "micro_enterprise",
        "capital_required_local": 2000.0,
        "credential_required": "jhs",
        "source_note": (
            "GSMA State of the Industry Mobile Money 2024 — SSA agent commissions median; "
            "Bank of Ghana MoMo transaction value growth 2023."
        ),
    },
    {
        "id": "gha_003",
        "country": "ghana",
        "title": "Bolt / Glovo motorcycle courier",
        "description": (
            "Okada-based food and parcel delivery via Bolt Food, Glovo, or Jumia. Manage "
            "fuel and maintenance, navigate Accra traffic, handle COD payments."
        ),
        "sector": "Transportation and storage",
        "isco_group": "9621",
        "required_esco_skills": [
            "esco:ride-motorcycle-safely",
            "esco:navigate-using-mobile-maps",
            "esco:handle-cash",
            "esco:provide-customer-service",
        ],
        "wage_floor_local": 2000.0,
        "wage_currency": "GHS",
        "sector_growth_yoy_pct": 15.0,
        "employment_type": "informal_employment",
        "capital_required_local": 8000.0,
        "credential_required": "jhs",
        "source_note": (
            "Bolt Ghana driver earnings press disclosures 2023; IFC 'Digital Platforms in "
            "Sub-Saharan Africa' 2022 — gross monthly courier earnings before vehicle costs."
        ),
    },
    {
        "id": "gha_004",
        "country": "ghana",
        "title": "WhatsApp tailor — bespoke ankara/kente",
        "description": (
            "Bespoke garment tailoring (ankara, kente, school uniforms) sold via WhatsApp "
            "Status and Instagram catalog; mobile-money payment, motorbike delivery."
        ),
        "sector": "Manufacturing",
        "isco_group": "7531",
        "required_esco_skills": [
            "esco:tailor-garments",
            "esco:operate-sewing-machine",
            "esco:take-body-measurements",
            "esco:market-products-on-social-media",
            "esco:handle-customer-orders",
        ],
        "wage_floor_local": 1000.0,
        "wage_currency": "GHS",
        "sector_growth_yoy_pct": 2.5,
        "employment_type": "self_employment",
        "capital_required_local": 1500.0,
        "credential_required": None,
        "source_note": (
            "GLSS7 garment trades informal earnings; GSS Labour Force Report 2022 Table 4.7."
        ),
    },
    {
        "id": "gha_005",
        "country": "ghana",
        "title": "Peri-urban farm hand (vegetables / poultry)",
        "description": (
            "Day-labour or seasonal worker on peri-urban Accra vegetable plots and "
            "small poultry farms — irrigation, harvest, feed handling, market loading."
        ),
        "sector": "Agriculture, forestry and fishing",
        "isco_group": "9211",
        "required_esco_skills": [
            "esco:harvest-crops",
            "esco:operate-irrigation-equipment",
            "esco:handle-livestock-feed",
            "esco:perform-physical-labour",
        ],
        "wage_floor_local": 600.0,
        "wage_currency": "GHS",
        "sector_growth_yoy_pct": 1.0,
        "employment_type": "informal_employment",
        "capital_required_local": 0.0,
        "credential_required": None,
        "source_note": (
            "Ghana national daily minimum wage GH₵18.15 (Tripartite Committee Feb 2024) "
            "× 24 working days/month + small premium for skilled tasks."
        ),
    },
    {
        "id": "gha_006",
        "country": "ghana",
        "title": "Digital sales assistant for small shops",
        "description": (
            "Run inventory and online catalog (Instagram, WhatsApp Business, Jiji) for "
            "neighbourhood retail shops — photograph stock, post listings, take orders."
        ),
        "sector": "Wholesale and retail trade; repair of motor vehicles",
        "isco_group": "5223",
        "required_esco_skills": [
            "esco:use-spreadsheet-software",
            "esco:photograph-products",
            "esco:manage-online-product-listings",
            "esco:operate-mobile-money-platform",
            "esco:provide-customer-service",
        ],
        "wage_floor_local": 1100.0,
        "wage_currency": "GHS",
        "sector_growth_yoy_pct": 6.5,
        "employment_type": "informal_employment",
        "capital_required_local": 200.0,
        "credential_required": "jhs",
        "source_note": (
            "Jobberman Ghana 'Entry-level Wage Report' 2023 — informal retail support roles."
        ),
    },
    {
        "id": "gha_007",
        "country": "ghana",
        "title": "Roadside electronics technician",
        "description": (
            "Repair TVs, radios, solar inverters, fans, and small home appliances at a "
            "roadside workshop. Stock common spares, source replacements from Tip-Toe."
        ),
        "sector": "Other services (incl. personal services, repair)",
        "isco_group": "7421",
        "required_esco_skills": [
            "esco:repair-electronic-equipment",
            "esco:diagnose-electronic-faults",
            "esco:solder-electronics",
            "esco:read-circuit-diagrams",
            "esco:provide-customer-service",
        ],
        "wage_floor_local": 1200.0,
        "wage_currency": "GHS",
        "sector_growth_yoy_pct": 3.0,
        "employment_type": "self_employment",
        "capital_required_local": 2500.0,
        "credential_required": None,
        "source_note": (
            "GLSS7 informal repair sector earnings (2018) × CPI inflation factor to 2024."
        ),
    },
    {
        "id": "gha_008",
        "country": "ghana",
        "title": "Salon apprentice — braiding and barbering",
        "description": (
            "Apprenticeship in a neighbourhood salon: braiding, barbering, basic facial "
            "treatments. Apprentice wage; transition to chair-rental within 12–18 months."
        ),
        "sector": "Other services (incl. personal services, repair)",
        "isco_group": "5142",
        "required_esco_skills": [
            "esco:cut-and-style-hair",
            "esco:braid-hair",
            "esco:provide-customer-service",
            "esco:maintain-salon-hygiene",
        ],
        "wage_floor_local": 400.0,
        "wage_currency": "GHS",
        "sector_growth_yoy_pct": 3.0,
        "employment_type": "informal_employment",
        "capital_required_local": 0.0,
        "credential_required": None,
        "source_note": (
            "GSS Labour Force Report 2022 informal services apprentice band; "
            "ILOSTAT GHA personal-services 2023 employment growth."
        ),
    },
    {
        "id": "gha_009",
        "country": "ghana",
        "title": "Trotro mate → driver pathway",
        "description": (
            "Start as a trotro mate (fare collection, route calling, passenger boarding) "
            "with a path to commercial-vehicle licence and driver position within 2 years."
        ),
        "sector": "Transportation and storage",
        "isco_group": "8331",
        "required_esco_skills": [
            "esco:handle-cash",
            "esco:provide-passenger-information",
            "esco:operate-public-vehicle",
            "esco:navigate-urban-routes",
        ],
        "wage_floor_local": 800.0,
        "wage_currency": "GHS",
        "sector_growth_yoy_pct": 4.0,
        "employment_type": "informal_employment",
        "capital_required_local": 0.0,
        "credential_required": None,
        "source_note": (
            "Ghana Private Road Transport Union (GPRTU) reported mate earnings 2023; "
            "ILOSTAT GHA transport sector employment 2022→2023."
        ),
    },
    {
        "id": "gha_010",
        "country": "ghana",
        "title": "Petty trader — corner provisions shop",
        "description": (
            "Operate a small provisions / table-top shop: sachet water, airtime, snacks, "
            "household basics. Daily restock from Makola/Madina, mobile-money receipts."
        ),
        "sector": "Wholesale and retail trade; repair of motor vehicles",
        "isco_group": "5221",
        "required_esco_skills": [
            "esco:manage-small-business-finances",
            "esco:handle-cash",
            "esco:manage-stock-inventory",
            "esco:operate-mobile-money-platform",
        ],
        "wage_floor_local": 900.0,
        "wage_currency": "GHS",
        "sector_growth_yoy_pct": 2.0,
        "employment_type": "self_employment",
        "capital_required_local": 2000.0,
        "credential_required": None,
        "source_note": (
            "GLSS7 retail trade informal earnings; GSS Integrated Business Establishment "
            "Survey 2018 (micro-retail revenue band)."
        ),
    },
    {
        "id": "gha_011",
        "country": "ghana",
        "title": "Mason / construction site helper",
        "description": (
            "Apprentice mason role: block-laying, mortar mixing, scaffolding setup under "
            "a foreman. Move to certified mason within ~3 years."
        ),
        "sector": "Construction",
        "isco_group": "7112",
        "required_esco_skills": [
            "esco:lay-bricks-and-blocks",
            "esco:mix-mortar",
            "esco:read-construction-plans",
            "esco:perform-physical-labour",
        ],
        "wage_floor_local": 700.0,
        "wage_currency": "GHS",
        "sector_growth_yoy_pct": 5.0,
        "employment_type": "informal_employment",
        "capital_required_local": 150.0,
        "credential_required": None,
        "source_note": (
            "GSS Labour Force Report 2022 construction apprentice tier; "
            "ILOSTAT GHA construction sector employment 2022→2023 (~+5%)."
        ),
    },
    {
        "id": "gha_012",
        "country": "ghana",
        "title": "Solar PV installer assistant",
        "description": (
            "Off-grid rooftop solar installation assistant — site survey, panel mounting, "
            "wiring, basic inverter setup. NVTI Renewable Energy track is a direct match."
        ),
        "sector": "Construction",
        "isco_group": "7411",
        "required_esco_skills": [
            "esco:install-solar-photovoltaic-systems",
            "esco:wire-electrical-circuits",
            "esco:read-circuit-diagrams",
            "esco:work-safely-at-height",
        ],
        "wage_floor_local": 1400.0,
        "wage_currency": "GHS",
        "sector_growth_yoy_pct": 9.0,
        "employment_type": "informal_employment",
        "capital_required_local": 500.0,
        "credential_required": "vocational",
        "source_note": (
            "Energy Commission of Ghana 'Strategic National Energy Plan' update 2023 — "
            "off-grid installer wage band; NVTI graduate placement survey 2022."
        ),
    },
]


# ---------- India — rural micro-enterprise (Bihar/UP archetype) ----------
# Wage floors are monthly net earnings in ₹, conservative midpoints from PLFS 2022-23
# rural module, MGNREGA notified rates, NDDB/Amul cooperative reports, NSDC sector
# skill council wage tables, and KVK extension reports.
#
# Sector growth YoY %: ILOSTAT IND rural disaggregation 2022-23 + Bain India e-commerce
# 2024 (e-comm rural reseller); RBI Banking Correspondent network 2023; MNRE KUSUM 2023.

INDIA_RURAL_OPPS: list[dict] = [
    {
        "id": "ind_001",
        "country": "india_rural",
        "title": "Agri-input retailer (seed / fertilizer kiosk)",
        "description": (
            "Licensed retail kiosk for seed, fertilizer, and pesticide — under a district "
            "dealer. Crop advisory to walk-in farmers; bulk season order management."
        ),
        "sector": "Wholesale and retail trade; repair of motor vehicles",
        "isco_group": "5221",
        "required_esco_skills": [
            "esco:advise-on-crop-inputs",
            "esco:manage-stock-inventory",
            "esco:handle-cash",
            "esco:manage-small-business-finances",
            "esco:provide-customer-service",
        ],
        "wage_floor_local": 12000.0,
        "wage_currency": "INR",
        "sector_growth_yoy_pct": 5.0,
        "employment_type": "micro_enterprise",
        "capital_required_local": 35000.0,
        "credential_required": "secondary",
        "source_note": (
            "NABARD 'Status of Microfinance in India' 2022-23 (rural retail micro-enterprise "
            "average earnings); state Agriculture Dept dealer-licence guidelines."
        ),
    },
    {
        "id": "ind_002",
        "country": "india_rural",
        "title": "Dairy aggregator — village milk collection",
        "description": (
            "Operate a milk-collection point for a cooperative (Sudha / Amul / Mother Dairy): "
            "fat-testing, daily logbook, payment disbursal, transport coordination."
        ),
        "sector": "Agriculture, forestry and fishing",
        "isco_group": "6121",
        "required_esco_skills": [
            "esco:test-milk-fat-content",
            "esco:operate-weighing-equipment",
            "esco:maintain-records",
            "esco:handle-cash",
            "esco:coordinate-cold-chain-logistics",
        ],
        "wage_floor_local": 8000.0,
        "wage_currency": "INR",
        "sector_growth_yoy_pct": 6.0,
        "employment_type": "self_employment",
        "capital_required_local": 15000.0,
        "credential_required": "middle",
        "source_note": (
            "NDDB Annual Report 2022-23 (DCS collection-point operator commission band); "
            "Operation Flood IV monitoring data on rural milk-pooling earnings."
        ),
    },
    {
        "id": "ind_003",
        "country": "india_rural",
        "title": "Meesho / GlowRoad reseller",
        "description": (
            "Social-commerce reseller: build a WhatsApp catalog, share product links, "
            "earn margin on each order, manage COD returns."
        ),
        "sector": "Wholesale and retail trade; repair of motor vehicles",
        "isco_group": "5230",
        "required_esco_skills": [
            "esco:market-products-on-social-media",
            "esco:manage-online-product-listings",
            "esco:provide-customer-service",
            "esco:handle-customer-orders",
            "esco:operate-mobile-payment-system",
        ],
        "wage_floor_local": 6000.0,
        "wage_currency": "INR",
        "sector_growth_yoy_pct": 22.0,
        "employment_type": "self_employment",
        "capital_required_local": 3000.0,
        "credential_required": None,
        "source_note": (
            "Bain & Co 'India E-commerce' 2024 (rural reseller income survey, 25th–50th "
            "percentile); LocalCircles 2023 social-commerce participant earnings."
        ),
    },
    {
        "id": "ind_004",
        "country": "india_rural",
        "title": "SHG tailoring co-op member",
        "description": (
            "Member of a Self-Help-Group tailoring unit producing school uniforms, festival "
            "garments, and bulk RMG orders for local government and small brands."
        ),
        "sector": "Manufacturing",
        "isco_group": "7531",
        "required_esco_skills": [
            "esco:tailor-garments",
            "esco:operate-sewing-machine",
            "esco:take-body-measurements",
            "esco:work-in-cooperative-team",
            "esco:perform-quality-checks",
        ],
        "wage_floor_local": 5500.0,
        "wage_currency": "INR",
        "sector_growth_yoy_pct": 2.0,
        "employment_type": "self_employment",
        "capital_required_local": 8000.0,
        "credential_required": None,
        "source_note": (
            "NRLM (National Rural Livelihoods Mission) SHG Member Earnings Report 2023; "
            "Apparel Sector Skill Council benchmarks for SHG tailoring units."
        ),
    },
    {
        "id": "ind_005",
        "country": "india_rural",
        "title": "Micro-irrigation technician",
        "description": (
            "Install and maintain drip / sprinkler systems on small farms under PMKSY. "
            "Site survey, pipe laying, emitter calibration, leak repair, farmer training."
        ),
        "sector": "Construction",
        "isco_group": "7126",
        "required_esco_skills": [
            "esco:install-drip-irrigation",
            "esco:fit-and-repair-piping",
            "esco:read-site-survey-plans",
            "esco:advise-on-water-management",
            "esco:perform-physical-labour",
        ],
        "wage_floor_local": 14000.0,
        "wage_currency": "INR",
        "sector_growth_yoy_pct": 8.0,
        "employment_type": "informal_employment",
        "capital_required_local": 6000.0,
        "credential_required": "iti",
        "source_note": (
            "Plumbing & Infrastructure Sector Skill Council wage tables 2023; "
            "PMKSY 'Per Drop More Crop' implementation report 2022-23."
        ),
    },
    {
        "id": "ind_006",
        "country": "india_rural",
        "title": "Banking Correspondent (BC) agent",
        "description": (
            "Aadhaar-enabled cash-in / cash-out and account-opening agent under a public "
            "or private bank's BC programme — micro-banking presence in unbanked villages."
        ),
        "sector": "Financial and insurance activities",
        "isco_group": "4211",
        "required_esco_skills": [
            "esco:operate-aadhaar-enabled-payment-system",
            "esco:verify-customer-identity",
            "esco:handle-cash",
            "esco:reconcile-daily-takings",
            "esco:provide-customer-service",
        ],
        "wage_floor_local": 7000.0,
        "wage_currency": "INR",
        "sector_growth_yoy_pct": 10.0,
        "employment_type": "self_employment",
        "capital_required_local": 12000.0,
        "credential_required": "secondary",
        "source_note": (
            "RBI 'Report on Trend & Progress of Banking in India' 2023 — BC network growth; "
            "IIBF (Indian Institute of Banking & Finance) BC certification handbook 2023."
        ),
    },
    {
        "id": "ind_007",
        "country": "india_rural",
        "title": "Custom Hiring Centre (CHC) farm equipment operator",
        "description": (
            "Operate small tractor, rotavator, or thresher under a Custom Hiring Centre "
            "scheme — rent equipment to smallholders by hour or acre."
        ),
        "sector": "Agriculture, forestry and fishing",
        "isco_group": "8341",
        "required_esco_skills": [
            "esco:operate-tractor",
            "esco:operate-farm-machinery",
            "esco:perform-routine-vehicle-maintenance",
            "esco:handle-cash",
            "esco:advise-on-crop-inputs",
        ],
        "wage_floor_local": 11000.0,
        "wage_currency": "INR",
        "sector_growth_yoy_pct": 4.0,
        "employment_type": "informal_employment",
        "capital_required_local": 25000.0,
        "credential_required": "secondary",
        "source_note": (
            "Sub-Mission on Agricultural Mechanization (SMAM) progress report 2022-23; "
            "ICAR-CIAE custom-hiring viability study (operator wage band)."
        ),
    },
    {
        "id": "ind_008",
        "country": "india_rural",
        "title": "Backyard poultry / mushroom micro-enterprise",
        "description": (
            "KVK-supported backyard poultry (Vanaraja / Kadaknath) or oyster mushroom unit. "
            "Feed management, disease control, weekly market sale."
        ),
        "sector": "Agriculture, forestry and fishing",
        "isco_group": "6122",
        "required_esco_skills": [
            "esco:rear-poultry",
            "esco:cultivate-mushrooms",
            "esco:handle-livestock-feed",
            "esco:manage-small-business-finances",
            "esco:perform-quality-checks",
        ],
        "wage_floor_local": 4500.0,
        "wage_currency": "INR",
        "sector_growth_yoy_pct": 7.0,
        "employment_type": "micro_enterprise",
        "capital_required_local": 15000.0,
        "credential_required": None,
        "source_note": (
            "ICAR Krishi Vigyan Kendra (KVK) extension reports 2023 — backyard poultry net "
            "monthly income; National Horticulture Mission mushroom production survey."
        ),
    },
    {
        "id": "ind_009",
        "country": "india_rural",
        "title": "Solar pump installer (KUSUM scheme)",
        "description": (
            "Install and service solar irrigation pumps under PM-KUSUM Component B/C. "
            "Site survey, panel mounting, pump alignment, farmer handover and warranty."
        ),
        "sector": "Construction",
        "isco_group": "7412",
        "required_esco_skills": [
            "esco:install-solar-photovoltaic-systems",
            "esco:install-water-pumps",
            "esco:wire-electrical-circuits",
            "esco:read-site-survey-plans",
            "esco:work-safely-at-height",
        ],
        "wage_floor_local": 13000.0,
        "wage_currency": "INR",
        "sector_growth_yoy_pct": 14.0,
        "employment_type": "informal_employment",
        "capital_required_local": 5000.0,
        "credential_required": "iti",
        "source_note": (
            "MNRE PM-KUSUM dashboard, March 2024; Skill Council for Green Jobs 'Solar PV "
            "Installer (Suryamitra)' QP wage table 2023."
        ),
    },
    {
        "id": "ind_010",
        "country": "india_rural",
        "title": "Auto-rickshaw owner-driver",
        "description": (
            "Local taxi / shared transport on fixed routes — block / district headquarters "
            "to surrounding villages. Fuel + maintenance from gross fares."
        ),
        "sector": "Transportation and storage",
        "isco_group": "8322",
        "required_esco_skills": [
            "esco:drive-three-wheeled-vehicle",
            "esco:perform-routine-vehicle-maintenance",
            "esco:provide-passenger-information",
            "esco:handle-cash",
            "esco:navigate-rural-routes",
        ],
        "wage_floor_local": 15000.0,
        "wage_currency": "INR",
        "sector_growth_yoy_pct": 5.0,
        "employment_type": "self_employment",
        "capital_required_local": 150000.0,
        "credential_required": "secondary",
        "source_note": (
            "CMIE Consumer Pyramids Household Survey 2023 (rural self-employed transport "
            "median); MUDRA Tarun loan band typically used to finance vehicle."
        ),
    },
    {
        "id": "ind_011",
        "country": "india_rural",
        "title": "ASHA / Anganwadi worker pathway",
        "description": (
            "Frontline community health worker (ASHA) under NHM, or Anganwadi worker under "
            "ICDS — maternal/child health, immunisation outreach, nutrition counselling."
        ),
        "sector": "Human health and social work activities",
        "isco_group": "3253",
        "required_esco_skills": [
            "esco:provide-community-health-education",
            "esco:maintain-health-records",
            "esco:counsel-on-nutrition",
            "esco:work-with-vulnerable-populations",
            "esco:communicate-in-local-language",
        ],
        "wage_floor_local": 4500.0,
        "wage_currency": "INR",
        "sector_growth_yoy_pct": 3.0,
        "employment_type": "informal_employment",
        "capital_required_local": 0.0,
        "credential_required": "secondary",
        "source_note": (
            "MoHFW 'Update on ASHA Programme' 2023 (state-paid honorarium + incentive "
            "median); ICDS state guidelines on Anganwadi worker honorarium 2024."
        ),
    },
    {
        "id": "ind_012",
        "country": "india_rural",
        "title": "PMKVY trainee — apparel or electronics",
        "description": (
            "Short-term Skill India training cohort under PMKVY 4.0. Free training, monthly "
            "stipend during programme, placement support on completion."
        ),
        "sector": "Education",
        "isco_group": None,
        "required_esco_skills": [
            "esco:follow-vocational-training-curriculum",
            "esco:work-in-team",
            "esco:communicate-in-workplace",
        ],
        "wage_floor_local": 3000.0,
        "wage_currency": "INR",
        "sector_growth_yoy_pct": 9.0,
        "employment_type": "training_pathway",
        "capital_required_local": 0.0,
        "credential_required": "middle",
        "source_note": (
            "NSDC PMKVY 4.0 guidelines (Mar 2024) — trainee stipend / boarding allowance; "
            "MSDE annual report 2022-23 on PMKVY enrolment growth."
        ),
    },
]


def build_validated(opps: list[dict]) -> list[dict]:
    """Validate every opportunity through the Pydantic model, return as JSON-ready dicts.

    Fail-fast: any schema drift surfaces here before we write to disk.
    """
    return [Opportunity.model_validate(o).model_dump() for o in opps]


def write_json(path: Path, data: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    log.info("wrote %d opportunities → %s", len(data), path.relative_to(REPO_ROOT))


def main(force: bool = False) -> None:
    if not force:
        raise SystemExit(
            "refusing to overwrite canonical opportunities. The live JSONs are "
            "produced by scripts/import_desktop_files.py — re-run that instead. "
            "Pass `--force` only if you intentionally want D's archival seed back."
        )
    ilo = load_ilo_growth()
    log.info("loaded %d ILO sector-growth rows", len(ilo))
    write_json(
        DATA_DIR / "opportunities_ghana.json",
        build_validated(attach_growth(GHANA_OPPS, ilo)),
    )
    write_json(
        DATA_DIR / "opportunities_india_rural.json",
        build_validated(attach_growth(INDIA_RURAL_OPPS, ilo)),
    )


if __name__ == "__main__":
    import sys

    main(force="--force" in sys.argv)
