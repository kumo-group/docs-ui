from datetime import datetime
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "src/data/footer.ts"
BACKUP_ROOT = ROOT / "scripts/.backup/footer-data-kumo"

REPLACEMENTS = {
    "https://www.prisma-status.com": "https://kumose.cc",
    "https://benchmarks.prisma.io/": "https://kumose.cc",
    "https://trust.prisma.io/": "https://kumose.cc",
    "https://github.com/prisma": "https://kumose.cc",
    "https://pris.ly/discord": "https://kumose.cc",
    "https://pris.ly/x": "https://kumose.cc",
    "https://pris.ly/youtube": "https://kumose.cc",
    "https://www.prisma.io": "https://kumose.cc",
}


def main():
    if not SOURCE.is_file():
        raise RuntimeError(f"Source file not found: {SOURCE}")

    original = SOURCE.read_text(encoding="utf-8")
    updated = original
    total = 0

    for old, new in REPLACEMENTS.items():
        count = updated.count(old)
        updated = updated.replace(old, new)
        total += count

    if updated == original:
        print("No changes required.")
        return

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = BACKUP_ROOT / timestamp
    backup_dir.mkdir(parents=True, exist_ok=False)

    backup_file = backup_dir / "footer.ts"
    shutil.copy2(SOURCE, backup_file)

    try:
        SOURCE.write_text(updated, encoding="utf-8")

        if SOURCE.read_text(encoding="utf-8") != updated:
            raise RuntimeError("Content verification failed")

        for old in REPLACEMENTS:
            if old in SOURCE.read_text(encoding="utf-8"):
                raise RuntimeError(f"Old URL remains: {old}")

    except Exception:
        shutil.copy2(backup_file, SOURCE)
        raise

    print(f"Migrated: {SOURCE.relative_to(ROOT)}")
    print(f"Replacements: {total}")
    print(f"Backup: {backup_file}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)