
#!/usr/bin/env python3

from pathlib import Path
from datetime import datetime
import sys

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"

SKIP_DIRS = {
    ".git", "node_modules", "dist", ".next",
    ".turbo", "coverage", ".migration-backups",
}

UTM_FILE = Path("src/lib/utm.ts")

OLD_STORAGE_KEY = "prisma_utm_attribution"
NEW_STORAGE_KEY = "kumo_utm_attribution"

CONSOLE_DECLARATION = 'export const CONSOLE_HOST = "console.prisma.io";'
STORAGE_DECLARATION = (
    'export const UTM_ATTRIBUTION_STORAGE_KEY = "prisma_utm_attribution";'
)


def log(message: str) -> None:
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def source_files():
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        if path.suffix.lower() not in {
            ".ts", ".tsx", ".js", ".jsx", ".mjs",
            ".cjs", ".json", ".css", ".md", ".mdx",
        }:
            continue
        yield path


def main() -> int:
    utm_path = ROOT / UTM_FILE

    if not utm_path.is_file():
        print(f"ERROR: missing {UTM_FILE}")
        return 1

    contents = {}
    for path in source_files():
        try:
            contents[path] = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

    utm_content = contents[utm_path]

    if CONSOLE_DECLARATION not in utm_content:
        print("ERROR: CONSOLE_HOST declaration does not match expected source.")
        return 1

    if STORAGE_DECLARATION not in utm_content:
        print("ERROR: UTM storage declaration does not match expected source.")
        return 1

    # Do not remove an exported constant while other files still import it.
    console_users = []
    storage_users = []

    for path, content in contents.items():
        if path == utm_path:
            continue

        if "CONSOLE_HOST" in content:
            console_users.append(path.relative_to(ROOT))

        if "UTM_ATTRIBUTION_STORAGE_KEY" in content:
            storage_users.append(path.relative_to(ROOT))

    if console_users or storage_users:
        print("Preflight failed. No files were modified.")

        if console_users:
            print("\nCONSOLE_HOST references:")
            for path in console_users:
                print(f"  {path}")

        if storage_users:
            print("\nUTM_ATTRIBUTION_STORAGE_KEY references:")
            for path in storage_users:
                print(f"  {path}")

        print(
            "\nMove these values to their application-level configuration "
            "and update the callers before rerunning."
        )
        return 1

    updated = utm_content.replace(
        CONSOLE_DECLARATION + "\n", ""
    ).replace(
        STORAGE_DECLARATION,
        f'export const UTM_ATTRIBUTION_STORAGE_KEY = "{NEW_STORAGE_KEY}";'
    )

    if updated == utm_content:
        print("ERROR: no expected changes detected.")
        return 1

    timestamp = datetime.now().astimezone().isoformat()

    try:
        utm_path.write_text(updated, encoding="utf-8")
    except OSError as exc:
        print(f"ERROR: failed to write {UTM_FILE}: {exc}")
        return 1

    log(f"\n===== UTM branding cleanup: {timestamp} =====")
    log(f"UPDATED {UTM_FILE}")
    log(f"REMOVED CONSOLE_HOST declaration")
    log(f"RENAMED {OLD_STORAGE_KEY} -> {NEW_STORAGE_KEY}")

    print(f"UPDATED {UTM_FILE}")
    print("REMOVED CONSOLE_HOST declaration")
    print(f"RENAMED {OLD_STORAGE_KEY} -> {NEW_STORAGE_KEY}")
    print(f"Log: {LOG}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
