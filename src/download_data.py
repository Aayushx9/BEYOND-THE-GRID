"""Download the F1DB open dataset (CSV release) from GitHub and unpack it.

F1DB (https://github.com/f1db/f1db) is a community-maintained Formula 1
database released under CC BY 4.0. The default tag below is the release
used for the reported results. Use --tag latest for the newest release
(numbers in the report will then change as new races are added).
"""
import argparse, io, zipfile, pathlib, requests

RAW = pathlib.Path(__file__).resolve().parents[1] / "data" / "raw"
PINNED_TAG = "v2026.21.0"

def main(tag=PINNED_TAG):
    base = ("https://github.com/f1db/f1db/releases/latest/download/f1db-csv.zip"
            if tag == "latest" else
            f"https://github.com/f1db/f1db/releases/download/{tag}/f1db-csv.zip")
    print("Downloading", base)
    r = requests.get(base, timeout=120)
    r.raise_for_status()
    RAW.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        z.extractall(RAW)
    print("Extracted", len(list(RAW.glob("*.csv"))), "CSV files to", RAW)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default=PINNED_TAG)
    main(ap.parse_args().tag)
