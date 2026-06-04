#!/bin/bash
# test_api.sh — Quick API test script for judges
# Usage: bash scripts/test_api.sh
# Requires: API running on port 8000 (python run.py serve OR docker run)

BASE_URL="http://localhost:8000"

echo "============================================"
echo "AI Lead Qualification System — API Test"
echo "============================================"
echo ""

# Test 1 — Health check
echo "Test 1: Health check GET /"
curl -s "$BASE_URL/" | python3 -m json.tool
echo ""

# Test 2 — Run pipeline with sample leads
echo "Test 2: POST /run with sample_leads.xlsx"
curl -s -X POST "$BASE_URL/run" \
  -H "Content-Type: application/json" \
  -d '{"excel_path": "data/sample_leads.xlsx", "mode": "sample"}' \
  | python3 -m json.tool
echo ""

echo "============================================"
echo "Test complete. Check output_examples/ for"
echo "generated JSON files and emails."
echo "============================================"
