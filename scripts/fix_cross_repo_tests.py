
#!/usr/bin/env python3

from pathlib import Path
from datetime import datetime
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"
BACKUP = ROOT / ".migration-backups" / "cross-repo-tests"

FILES = {
    "src/components/promptwatch-script.test.tsx": (
        'test("site, blog, and docs mount the shared snippet instead of an inline gated tag", () => {',
        'test("site, blog, and docs mount the shared snippet instead of an inline gated tag", { skip: !existsSync(join(repoRoot, "apps/site")) }, () => {',
    ),
    "src/lib/freebuff-pixel.test.ts": (
        'test("the site, docs and blog layouts each mount the Freebuff pixel once", () => {',
        'test("the site, docs and blog layouts each mount the Freebuff pixel once", { skip: !existsSync(join(repoRoot, "apps/site")) }, () => {',
    ),
    "src/lib/tolt.test.ts": (
        'test("the site and docs layouts mount ToltScript once and no inert tolt tag", () => {',
        'test("the site and docs layouts mount ToltScript once and no inert tolt tag", { skip: !existsSync(join(repoRoot, "apps/site")) }, () => {',
    ),
}


def log(message):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def main():
    LOG.write_text(
        "Cross-repository test adjustment\n"
        f"Started: {datetime.now().astimezone().isoformat()}\n"
        f"Repository: {ROOT}\n\n",
        encoding="utf-8",
    )

    contents = {}

    # Preflight: verify all expected source fragments before changing anything.
    for relative, (old, new) in FILES.items():
        path = ROOT / relative

        if not path.is_file():
            log(f"ERROR: missing file: {relative}")
            return 1

        source = path.read_text(encoding="utf-8")

        if source.count(new) == 1:
            log(f"ALREADY FIXED: {relative}")
            contents[relative] = source
            continue

        if source.count(old) != 1:
            log(f"ERROR: expected exactly one target test in {relative}")
            return 1

        if "existsSync" not in source.splitlines()[1]:
            # The fs import may be on the second line in these files.
            fs_import = 'import { readFileSync } from "node:fs";'
            if fs_import not in source:
                log(f"ERROR: unexpected fs import in {relative}")
                return 1

        contents[relative] = source

    # Create backups before applying changes.
    for relative, source in contents.items():
        backup = BACKUP / relative
        backup.parent.mkdir(parents=True, exist_ok=True)
        if not backup.exists():
            backup.write_text(source, encoding="utf-8")

    changed = []

    try:
        for relative, (old, new) in FILES.items():
            source = contents[relative]

            if new in source:
                continue

            source = source.replace(old, new, 1)
            source = source.replace(
                'import { readFileSync } from "node:fs";',
                'import { existsSync, readFileSync } from "node:fs";',
                1,
            )

            (ROOT / relative).write_text(source, encoding="utf-8")
            changed.append(relative)
            log(f"UPDATED: {relative}")

        # Verify every target and import.
        for relative, (_, new) in FILES.items():
            source = (ROOT / relative).read_text(encoding="utf-8")
            if source.count(new) != 1:
                raise RuntimeError(f"verification failed: {relative}")
            if "import { existsSync, readFileSync } from " not in source:
                raise RuntimeError(f"existsSync import missing: {relative}")

        log("")
        log("PASS: all three cross-repository tests are conditional.")
        log("PASS: component and CSP tests remain unchanged.")
        log("Backups: " + str(BACKUP))
        log("Next: pnpm test")

        return 0

    except Exception as exc:
        log(f"ERROR: {exc}")
        log("Rolling back changed files...")

        for relative in changed:
            backup = BACKUP / relative
            if backup.exists():
                shutil.copy2(backup, ROOT / relative)

        log("Rollback completed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
