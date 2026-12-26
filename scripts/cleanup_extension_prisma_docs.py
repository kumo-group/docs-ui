#!/usr/bin/env python3
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent
BACKUP = ROOT / "scripts" / ".backup" / "extension-prisma-cleanup"

REPLACEMENTS = {
    "src/data/extensions.ts": [
        (
            " * Two JSON files back the directory at prisma.io/extensions and the catalog\n",
            " * Two JSON files back the Kumo extension directory and the catalog\n",
        ),
        (
            "  /** URL segment on prisma.io/extensions/<slug>. Lowercase letters, digits, and dashes. */",
            "  /** URL segment in the extension directory. Lowercase letters, digits, and dashes. */",
        ),
    ],
    "src/data/extensions/README.md": [
        (
            "[prisma.io/extensions](https://www.prisma.io/extensions) and the catalog table in\n",
            "the extension directory and the catalog table in\n",
        ),
        (
            "the [Kumo ORM extensions docs](https://www.prisma.io/docs/orm/extensions).",
            "the Kumo ORM extensions docs.",
        ),
        (
            "  submission form at [prisma.io/extensions/submit](https://www.prisma.io/extensions/submit)\n"
            "  appends to when it opens a pull request.",
            "  submission form appends to when it opens a pull request.",
        ),
        (
            "Use the form at [prisma.io/extensions/submit](https://www.prisma.io/extensions/submit).\n",
            "Use the extension submission form.\n",
        ),
    ],
}


def main():
    changes = {}
    for relative, pairs in REPLACEMENTS.items():
        path = ROOT / relative
        original = path.read_text()
        updated = original

        for old, new in pairs:
            if old not in updated:
                raise RuntimeError(f"Preflight failed: expected text missing: {relative}\n{old}")
            updated = updated.replace(old, new, 1)

        changes[path] = (original, updated)

    for path, (original, _) in changes.items():
        backup = BACKUP / path.relative_to(ROOT)
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup)

    try:
        for path, (_, updated) in changes.items():
            path.write_text(updated)

        for path, (_, expected) in changes.items():
            if path.read_text() != expected:
                raise RuntimeError(f"Verification failed: {path.relative_to(ROOT)}")

    except Exception:
        for path, (original, _) in changes.items():
            path.write_text(original)
        raise

    print(f"Updated {len(changes)} files.")
    print(f"Backups: {BACKUP}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)