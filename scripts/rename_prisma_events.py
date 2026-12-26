
#!/usr/bin/env python3
from pathlib import Path
from datetime import datetime
import sys

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
LOG = ROOT / "1.txt"

REPLACEMENTS = {
    "prisma_cta_click": "kumo_cta_click",
    "prisma_attribution_change": "kumo_attribution_change",
}


def log(message: str) -> None:
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def main() -> int:
    if not SRC.is_dir():
        print(f"ERROR: source directory not found: {SRC}")
        return 1

    files = sorted(p for p in SRC.rglob("*") if p.is_file())
    changes = []
    counts = {old: 0 for old in REPLACEMENTS}

    for path in files:
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

        updated = content
        file_counts = {}

        for old, new in REPLACEMENTS.items():
            count = updated.count(old)
            if count:
                updated = updated.replace(old, new)
                counts[old] += count
                file_counts[old] = count

        if updated != content:
            changes.append((path, content, updated, file_counts))

    missing = [name for name, count in counts.items() if count == 0]
    if missing:
        print("ERROR: expected event names were not found:")
        for name in missing:
            print(f"  - {name}")
        print("No files were modified.")
        return 1

    timestamp = datetime.now().astimezone().isoformat()
    log(f"\n===== Rename Prisma DOM events: {timestamp} =====")

    for path, original, updated, file_counts in changes:
        try:
            path.write_text(updated, encoding="utf-8")
        except OSError as exc:
            print(f"ERROR: failed writing {path}: {exc}")
            print("Some earlier files may already have been modified.")
            return 1

        relative = path.relative_to(ROOT)
        detail = ", ".join(
            f"{old}: {count}" for old, count in file_counts.items()
        )
        log(f"UPDATED {relative}: {detail}")
        print(f"UPDATED {relative}: {detail}")

    for old, new in REPLACEMENTS.items():
        log(f"TOTAL {old} -> {new}: {counts[old]}")

    print("\nReplacement completed.")
    print(f"Log: {LOG}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
