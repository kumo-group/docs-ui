
#!/usr/bin/env python3
"""Fix remaining package references and Node typings after step 1."""

from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"
BACKUP = ROOT / ".migration-backups" / "independent-types-fix"

REPLACEMENTS = {
    "@prisma-docs/ui": "@kumo-group/docs-ui",
    "@prisma/eclipse": "@kumo-group/eclipse",
}

SCAN_DIRS = ("src", "scripts")
SKIP_DIRS = {
    "node_modules",
    ".git",
    ".migration-backups",
    "dist",
    ".next",
}

def log(message: str) -> None:
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def main() -> int:
    LOG.write_text("", encoding="utf-8")
    log("Independent package type/reference fix")
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")

    package_path = ROOT / "package.json"
    tsconfig_path = ROOT / "tsconfig.json"

    if not package_path.is_file() or not tsconfig_path.is_file():
        log("ERROR: package.json or tsconfig.json is missing")
        return 1

    try:
        package = json.loads(package_path.read_text(encoding="utf-8"))
        tsconfig = json.loads(tsconfig_path.read_text(encoding="utf-8"))
    except Exception as exc:
        log(f"ERROR: invalid JSON: {exc}")
        return 1

    if package.get("name") != "@kumo-group/docs-ui":
        log(f"ERROR: unexpected package name: {package.get('name')!r}")
        return 1

    if package.get("private", False):
        log("ERROR: package is still private")
        return 1

    # @types/node belongs to development dependencies. Do not restrict
    # tsconfig.compilerOptions.types to ["node"], because that can hide
    # automatically included React and other ambient type packages.
    dev = package.setdefault("devDependencies", {})
    if "@types/node" not in dev:
        dev["@types/node"] = "^22.15.30"
        log("ADD devDependency @types/node")
    else:
        log(f"KEEP existing @types/node: {dev['@types/node']}")

    outputs: dict[Path, str] = {
        package_path: json.dumps(package, ensure_ascii=False, indent=2) + "\n",
        tsconfig_path: json.dumps(tsconfig, ensure_ascii=False, indent=2) + "\n",
    }

    # Find old package references in source and repository scripts.
    for dirname in SCAN_DIRS:
        base = ROOT / dirname
        if not base.exists():
            continue

        for path in base.rglob("*"):
            if not path.is_file():
                continue
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            if path.suffix not in {
                ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
                ".md", ".mdx", ".json", ".css",
            }:
                continue

            try:
                original = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue

            updated = original
            for old, new in REPLACEMENTS.items():
                updated = updated.replace(old, new)

            if updated != original:
                outputs[path] = updated

    # Validate all changes before touching files.
    for path, content in outputs.items():
        if path.suffix == ".json":
            try:
                json.loads(content)
            except Exception as exc:
                log(f"ERROR: invalid generated JSON for {path}: {exc}")
                return 1

    try:
        for path in outputs:
            relative = path.relative_to(ROOT)
            backup = BACKUP / relative
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, backup)

        log(f"Backups created: {BACKUP}")
    except Exception as exc:
        log(f"ERROR creating backups: {exc}")
        return 1

    changed: list[Path] = []

    try:
        for path, content in outputs.items():
            path.write_text(content, encoding="utf-8")
            changed.append(path)
            log(f"UPDATED {path.relative_to(ROOT)}")

        # Verify no old references remain in the scanned source/script files.
        remaining = []
        for dirname in SCAN_DIRS:
            base = ROOT / dirname
            if not base.exists():
                continue
            for path in base.rglob("*"):
                if not path.is_file() or any(
                    part in SKIP_DIRS for part in path.parts
                ):
                    continue
                if path.suffix not in {
                    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
                    ".md", ".mdx", ".json", ".css",
                }:
                    continue
                try:
                    content = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
                for old in REPLACEMENTS:
                    if old in content:
                        remaining.append(
                            f"{path.relative_to(ROOT)}: {old}"
                        )

        if remaining:
            raise RuntimeError(
                "Old package references remain:\n" + "\n".join(remaining)
            )

        final_package = json.loads(package_path.read_text(encoding="utf-8"))
        if "@types/node" not in final_package.get("devDependencies", {}):
            raise RuntimeError("@types/node was not added")

        log("PASS: Node typings dependency present")
        log("PASS: old package references replaced in src/ and scripts/")
        log("PASS: package metadata remains independent")
        log("Step completed.")
        return 0

    except Exception as exc:
        log(f"ERROR: {exc}")
        log("Rolling back...")

        errors = []
        for path in reversed(changed):
            try:
                shutil.copy2(
                    BACKUP / path.relative_to(ROOT),
                    path,
                )
                log(f"RESTORED {path.relative_to(ROOT)}")
            except Exception as rollback_exc:
                errors.append((path, str(rollback_exc)))

        for path, error in errors:
            log(f"ROLLBACK ERROR {path}: {error}")

        return 1


if __name__ == "__main__":
    sys.exit(main())
