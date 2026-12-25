"""Copy existing authorized GeoRAG-X runtime data locally, never upload it."""
import argparse
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent
REQUIRED = (
    "data/portal_arrays.npz", "data/knowledge_base.sqlite3",
    "results/metrics.json", "static/map_meta.json",
    "static/transfer_comparison.json", "static/layers", "static/documents",
)
OPTIONAL = ("static/cloud_quality.json", "results/model_comparison.csv")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path, help="Extracted original GeoRAG_X_Final_Portal folder")
    source = p.parse_args().source.resolve()
    if source == ROOT:
        p.error("Choose the separately extracted team portal archive, not this repository.")
    missing = [n for n in REQUIRED if not (source / n).exists()]
    if missing:
        p.error("Missing runtime inputs: " + ", ".join(missing))
    for n in REQUIRED + OPTIONAL:
        a, b = source / n, ROOT / n
        if not a.exists():
            continue
        b.parent.mkdir(parents=True, exist_ok=True)
        if a.is_dir():
            shutil.copytree(a, b, dirs_exist_ok=True)
        else:
            shutil.copy2(a, b)
        print("Installed", n)
    print("Ready. Start the local GeoRAG-X server.")

if __name__ == "__main__":
    main()
