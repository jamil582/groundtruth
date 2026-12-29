#!/usr/bin/env bash
# Download the public source data into raw/. Run from the repository root.
set -euo pipefail
mkdir -p raw site/img site/data
H=https://huggingface.co/datasets/hotosm/venezuela_eq_2026/resolve/main
D=https://data.humdata.org/dataset
get(){ curl -fsSL --retry 3 -o "raw/$1" "$2" && echo "raw/$1"; }
get val.geojson "$H/validated/venezuela_validated_damage.geojson"
get health.xlsx "$D/83386482-8c21-415e-a68a-9528c10d42ac/resource/aee672db-d2fa-44d2-9bf3-a9c22202747b/download/project_hope_ven_eq_healthfacilityassessment_public.xlsx"
get rna.xlsx "$D/7bad1125-feef-4660-9aa7-213cc22f0345/resource/6805c03a-0690-4f01-bf82-fdd4744581ba/download/ven_rna_terremoto_0707_analysis_final.xlsx"
get roads0629.zip "$D/ccde7f73-b025-4c86-85ad-a27a10decb6b/resource/1432414e-a602-4cb6-9234-1b6ed31eacd4/download/prn_ven_road_blockages_29_june.zip"
get roads0701.zip "$D/ccde7f73-b025-4c86-85ad-a27a10decb6b/resource/39eb6414-9e4d-4ef8-8df7-e6338a24a058/download/prn_ven_road_blockages_1_july.zip"
get roads0815.zip "$D/ccde7f73-b025-4c86-85ad-a27a10decb6b/resource/e5354ff3-9dca-420a-a05d-d1a8041189e2/download/prn_ven_road_blockages_15_august.zip"
get adm.zip "$D/5b141d29-534f-4f01-a0bc-41e2f375d925/resource/d1898a39-7621-401a-b99c-994bbdf2034e/download/ven_admin_boundaries.geojson.zip"
get quakes.json "https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&starttime=2026-06-24&endtime=2026-07-24&minlatitude=9&maxlatitude=12&minlongitude=-70&maxlongitude=-65&minmagnitude=2.5"
