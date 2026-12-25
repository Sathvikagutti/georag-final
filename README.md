# GeoRAG-X — Integrated Geospatial Decision Support Portal
Vijayawada, Andhra Pradesh | Final-year research prototype.

This repository contains the integrated frontend and Python backend: AOI-based satellite and land-use visualization, urban-change analysis, GIS constraint screening, archived regulatory evidence retrieval, parcel geometry and records comparison, graph discrepancy analysis, model comparison, and reports. Synthetic parcel inputs are included. The original training experiments and raw data are intentionally excluded.

## Run with the authorized team assets
The application uses real precomputed maps and GIS/regulatory data. The project-team runtime assets are **not published in this public source-code repository**. Do not substitute synthetic maps for actual outputs.

1. Clone/download this repository.
2. Obtain the team's `03_Final_Frontend_Models_GIS_RAG.zip` from the authorized project handoff shared by the team. Extract it to a local folder.
3. Install Python 3.11 or 3.12. From this repository run:

   ```bash
   python setup_assets.py "path/to/extracted/GeoRAG_X_Final_Portal"
   ```

   The argument must be the extracted portal directory containing `data`, `results` and `static`. This copies only required runtime assets to ignored local paths, with no network upload.
4. Windows: run `START_WINDOWS.bat`. Linux/macOS: run `sh START_LINUX.sh`. Or install `requirements.txt` into a virtual environment, then run `python server.py`.
5. Open http://127.0.0.1:8765. Keep the terminal running. The frontend needs the backend; do not open index.html directly.

## Evaluation and integrity
The source-aware hybrid achieved 90.36% combined OA and 89.23% 2025-only OA on reused spatial holdouts. The separate Prithvi + Landsat transfer comparison achieved 90.00% OA on a matched 20,000-cell holdout and is not deployed to the map. The 2025 coverage improvement is numerical; independent QA-screened imagery corroborates recovered areas, while original alternative-composite acquisition/cloud QA and independent field validation remain unresolved. The installed team assets retain the actual measured outputs, not fabricated examples.

## Limitations
Research screening, not legal approval or land-title adjudication. Archived document retrieval is extractive, not verification of current law. Actual parcel verification requires authorized cadastral/registration/revenue records and independent certified field surveys. The included parcel demo is synthetic. The portal uses Landsat-scale imagery and offline OSM-derived GIS context, not a live high-resolution satellite basemap. OpenStreetMap contributors, ODbL.

## Test
With runtime assets installed and the server running at port 8876:
```bash
GEORAG_TEST_URL=http://127.0.0.1:8876/ node qa/test_frontend_logic.cjs
```
The DOM-shim checks exercise the actual Python API and frontend interactions; visual browser testing is separate.
