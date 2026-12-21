"""Convert the MovieLens 1M .dat files to CSV.

The original files use "::" as separator and latin-1 encoding. Spark reads
plain UTF-8 CSV files more reliably, so this script converts them once.

Examples:
    python3 scripts/prepare_data.py --download
    python3 scripts/prepare_data.py --zip ~/Downloads/ml-1m.zip
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import logging
import shutil
import ssl
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

DATASET_URL = "https://files.grouplens.org/datasets/movielens/ml-1m.zip"
# SHA-256 of the official ml-1m.zip (its MD5 matches the one GroupLens
# publishes: c4d9eecfca2ab87c1945afe126590906). Every download is checked
# against it, so a changed or broken file is never used.
DATASET_SHA256 = "a6898adb50b9ca05aa231689da44c217cb524e7ebd39d264c56e2832f2c54e20"
# Some Python builds (for example the ones uv installs) do not look in the
# system certificate store. These are the usual places of that store on Linux.
SYSTEM_CA_FILES = ("/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt")
EXPECTED_RATINGS = 1_000_209

FILES = {
    "ratings": ("ml-1m/ratings.dat", ["userId", "movieId", "rating", "timestamp"]),
    "movies": ("ml-1m/movies.dat", ["movieId", "title", "genres"]),
}

log = logging.getLogger("prepare_data")


def download(target: Path) -> None:
    """Download the dataset unless the file is already there.

    The GroupLens certificate comes from a root (emSign) that some systems,
    such as Google Colab and Windows, do not trust. In that case the file is
    downloaded without the certificate check and accepted only if its SHA-256
    matches the official archive.
    """
    if target.exists():
        log.info("Using the existing file %s", target)
        return
    log.info("Downloading %s", DATASET_URL)
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".part")
    try:
        fetch(partial, ssl_context())
    except urllib.error.URLError as error:
        if not isinstance(error.reason, ssl.SSLCertVerificationError):
            raise
        log.warning("This system does not trust the site's certificate (%s).", error.reason.verify_message)
        log.warning("Downloading again and checking the file's SHA-256 instead.")
        fetch(partial, ssl._create_unverified_context())
    digest = sha256(partial)
    if digest != DATASET_SHA256:
        partial.unlink()
        raise ValueError(f"downloaded file has SHA-256 {digest}, expected {DATASET_SHA256}")
    log.info("SHA-256 matches the official archive")
    partial.replace(target)


def fetch(target: Path, context: ssl.SSLContext) -> None:
    """Save DATASET_URL to target."""
    with urllib.request.urlopen(DATASET_URL, context=context, timeout=60) as response, target.open("wb") as out:
        shutil.copyfileobj(response, out)


def sha256(path: Path) -> str:
    """Return the SHA-256 of a file as hex."""
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def ssl_context() -> ssl.SSLContext:
    """Return an SSL context that trusts the system certificates.

    Falls back to the system certificate file when this Python's own
    certificate store is empty, so HTTPS also works in a uv or conda Python.
    """
    context = ssl.create_default_context()
    if not context.get_ca_certs():
        for ca_file in SYSTEM_CA_FILES:
            if Path(ca_file).exists():
                log.info("Using the system certificates in %s", ca_file)
                context.load_verify_locations(cafile=ca_file)
                break
    return context


def convert(archive: zipfile.ZipFile, member: str, header: list[str], target: Path) -> int:
    """Write one .dat file from the archive as CSV and return its row count."""
    rows = 0
    with archive.open(member) as raw, target.open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(header)
        for number, line in enumerate(io.TextIOWrapper(raw, encoding="latin-1"), start=1):
            fields = line.rstrip("\r\n").split("::")
            if len(fields) != len(header):
                raise ValueError(f"{member}, line {number}: expected {len(header)} fields, got {len(fields)}")
            writer.writerow(fields)
            rows += 1
    return rows


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--zip", type=Path, default=Path("data/ml-1m.zip"), help="path of ml-1m.zip")
    parser.add_argument("--download", action="store_true", help="download ml-1m.zip first if it is missing")
    parser.add_argument("--output-dir", type=Path, default=Path("data"), help="folder for the CSV files")
    return parser.parse_args()


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = parse_args()

    try:
        if args.download:
            download(args.zip)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        counts = {}
        with zipfile.ZipFile(args.zip) as archive:
            for name, (member, header) in FILES.items():
                target = args.output_dir / f"{name}.csv"
                counts[name] = convert(archive, member, header, target)
                log.info("Wrote %s (%s rows)", target, f"{counts[name]:,}")
    except FileNotFoundError:
        log.error("%s not found. Add --download, or give its path with --zip.", args.zip)
        return 1
    except (urllib.error.URLError, TimeoutError) as error:
        log.error("Download failed: %s", error)
        return 1
    except (zipfile.BadZipFile, KeyError, ValueError) as error:
        log.error("%s is not a valid MovieLens 1M archive: %s", args.zip, error)
        return 1

    if counts["ratings"] != EXPECTED_RATINGS:
        log.error("Expected %s ratings. Delete %s and download it again.", f"{EXPECTED_RATINGS:,}", args.zip)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
