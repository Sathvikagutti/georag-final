# GeoRAG-X Integrated Portal — Vijayawada
AI-powered geospatial decision support for sustainable land-use and urban planning, with an explainable parcel discrepancy audit.

This standalone portal contains the final integrated frontend, Python API, actual precomputed LULC/urban-change layers, GIS arrays, archived government document retrieval, and the parcel-comparison module. It intentionally excludes raw satellite/training archives, original training scripts, old experiment runs and model checkpoints. Those remain in the [complete team handoff](https://drive.google.com/drive/folders/14hpQtYErNAL6sEaf1fGT1kShV6LYK0Zb).

## Run locally
On Windows install Python 3.11 or 3.12, then double-click **START_WINDOWS.bat**. On Linux/macOS run `sh START_LINUX.sh`. Alternatively create a virtual environment, install `requirements.txt` and run `python server.py`. Open http://127.0.0.1:8765. Do not open static/index.html alone: the actual assessment, RAG and parcel features require the local Python API.

## What is integrated
- Satellite-scale map and offline OSM-derived context, AOI selection, 2015/2020/2025 LULC, built-up mask, NDVI/NDBI/NDWI, recovered-pixel provenance and change views.
- GIS constraints, preliminary suitability screening and archived BM25 evidence with government document references.
- Actual measurements from uploaded authorized official and field parcel polygons; registration/revenue comparison and fixed-ID graph discrepancy analysis. Only synthetic example parcels are included.
- Model evaluation and downloadable/printable reports. Model predictions are already exported, so training is not required to run the portal.

## Evaluation and 2025 recovery
Source-aware hybrid: 90.36% combined OA, 89.23% 2025-only OA on reused spatial holdouts. Separate Prithvi + Landsat transfer hybrid: 90.00% OA on matched 20,000-cell holdout, not deployed to the map. No independent field validation or future accuracy guarantee. The 2025 numerical coverage is 98.10% over the broader footprint; 90,663 candidate cells filled, 6,863 unresolved. All 90,663 candidates had at least two independent QA-screened clear dates in the 2025 corroboration audit; 89,426 (98.64%) agreed within 0.15 across all three indices. The original alternative composite's exact acquisition dates and cloud QA remain unverified. No predictions were retrained using the independent QA composite.

See `qa/cloud_quality/README_CLOUD_QA.md`, `results/metrics.json`, `results/model_comparison.csv`, and the linked full team handoff for reproduction sources.

## Scope and limitations
Research prototype, not legal approval or title adjudication. Original imagery provenance, independent field validation, current regulatory applicability and certified survey/official land records must still be verified. Government retrieval is archived/extractive, not a current authority lookup. Land classification uses codes 1 built-up, 2 vegetation, 3 water, 4 open land, 255 NoData. Map imagery uses supplied Landsat-scale imagery and offline GIS, not live high-resolution tiles. Open GeoTIFFs in QGIS. OpenStreetMap contributors, ODbL.
