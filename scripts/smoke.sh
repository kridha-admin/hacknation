#!/usr/bin/env bash
# UNMAPPED smoke test — one curl per endpoint. Run after each phase.
set -uo pipefail

BASE="${BASE:-http://localhost:8000}"
echo "→ smoke @ $BASE"

echo
echo "==> /health"
curl -s "$BASE/health" | python3 -m json.tool

echo
echo "==> /api/config?country=ghana"
curl -s "$BASE/api/config?country=ghana" | python3 -m json.tool | head -40

echo
echo "==> /api/extract (Amara sample)"
curl -s -X POST "$BASE/api/extract" \
  -H "Content-Type: application/json" \
  -d '{"text":"fix phones 5 yrs\nspeak twi eng fr\nhelp aunt shop whatsapp\nlearn python youtube","country":"ghana"}' \
  | python3 -m json.tool | head -80

echo
echo "==> /api/risk (passes a fake passport — for stub check only)"
curl -s -X POST "$BASE/api/risk" \
  -H "Content-Type: application/json" \
  -d '{"passport":{"passport_version":"0.1","user_input_hash":"x","raw_input":"fix phones","country_config":"ghana","extracted_at":"2026-04-25T12:00:00Z","activities":[],"credentials":[],"languages":[],"skills":[],"tasks":[],"uncertainty":{"confident_about":[],"unsure_about":[],"missing_info":[]}},"country":"ghana"}' \
  | python3 -m json.tool | head -40

echo
echo "==> /api/opportunities (passes a fake passport — for stub check only)"
curl -s -X POST "$BASE/api/opportunities" \
  -H "Content-Type: application/json" \
  -d '{"passport":{"passport_version":"0.1","user_input_hash":"x","raw_input":"fix phones","country_config":"ghana","extracted_at":"2026-04-25T12:00:00Z","activities":[],"credentials":[],"languages":[],"skills":[],"tasks":[],"uncertainty":{"confident_about":[],"unsure_about":[],"missing_info":[]}},"country":"ghana"}' \
  | python3 -m json.tool | head -40

echo
echo "✓ smoke done"
