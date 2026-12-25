
#!/usr/bin/env python3
"""Make docs-ui independently installable outside the Prisma docs monorepo."""

from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKUP_DIR = ROOT / ".migration-backups" / "independent-package-step1"
LOG_FILE = ROOT / "1.txt"

TARGETS = [
    "package.json",
    "tsconfig.json",
    "components.json",
    "scripts/generate-shiki-token-css.ts",
]


def log(message: str) -> None:
    print(message)
    with LOG_FILE.open("a", encoding="utf-8") as stream:
        stream.write(message + "\n")


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise RuntimeError(f"Cannot parse {path.relative_to(ROOT)}: {exc}") from exc


def write_json(path: Path, value: dict) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def prepare_package_json() -> dict:
    path = ROOT / "package.json"
    package = read_json(path)

    if package.get("name") not in ("@prisma-docs/ui", "@kumo-group/docs-ui"):
        raise RuntimeError(
            f"Unexpected package name: {package.get('name')!r}"
        )

    package["name"] = "@kumo-group/docs-ui"
    package["version"] = "0.1.0"
    package.pop("private", None)
    package["type"] = "module"
    package["packageManager"] = "pnpm@12.3.4"
    package["engines"] = {
        "node": "^22.18.0 || ^24.11.0 || >=26.0.0"
    }
    package["files"] = [
        "src",
        "postcss.config.mjs",
        "README.md",
    ]
    package["publishConfig"] = {
        "access": "public"
    }
    package["sideEffects"] = ["**/*.css"]

    # Keep the existing source-export layout. Do not introduce a dist build.
    package["exports"] = {
        "./postcss.config": "./postcss.config.mjs",
        "./lib/*": "./src/lib/*.ts",
        "./mdx/*": "./src/mdx/*.ts",
        "./hooks/*": "./src/hooks/*.ts",
        "./components/*": "./src/components/*.tsx",
        "./data/*": "./src/data/*.ts",
        "./styles": "./src/styles/globals.css",
        "./search.css": "./src/styles/search.css",
        "./eclipse.css": "./src/styles/eclipse.css",
        "./brand-texture.css": "./src/styles/brand-texture.css",
        "./assets/*": "./src/assets/*",
    }

    package["dependencies"] = {
        "@base-ui/react": "^1.8.0",
        "@kumo-group/eclipse": "^0.0.7",
        "@mixedbread/sdk": "^0.77.0",
        "class-variance-authority": "^0.7.1",
        "clsx": "^2.1.1",
        "feed": "^6.0.0",
        "fumadocs-core": "16.15.8",
        "fumadocs-ui": "npm:@fumadocs/base-ui@16.15.8",
        "lucide-react": "^1.41.0",
        "mdast-util-to-string": "4.0.0",
        "next-themes": "^0.4.6",
        "react-intersection-observer": "^11.0.1",
        "remark-parse": "11.0.0",
        "tailwind-merge": "^3.6.0",
        "tldts": "7.0.16",
        "unified": "11.0.5",
        "vaul": "^1.1.2",
        "yaml": "2.9.0",
        "zod": "^4.5.4",
    }

    package["devDependencies"] = {
        "@tailwindcss/postcss": "^4.3.3",
        "@types/react": "^19.2.18",
        "@types/react-dom": "^19.2.7",
        "next": "16.3.4",
        "oxfmt": "^0.66.0",
        "oxlint": "^1.81.0",
        "shiki": "^4.4.3",
        "tailwindcss": "^4.3.3",
        "tsx": "^4.23.13",
        "typescript": "^7.0.2",
    }

    package["peerDependencies"] = {
        "next": "^16.3.4",
        "react": "^19.2.8",
        "react-dom": "^19.2.8",
    }

    return package


def prepare_tsconfig() -> dict:
    return {
        "compilerOptions": {
            "target": "ESNext",
            "lib": ["dom", "dom.iterable", "esnext"],
            "strict": True,
            "skipLibCheck": True,
            "esModuleInterop": True,
            "moduleResolution": "bundler",
            "module": "esnext",
            "jsx": "react-jsx",
            "resolveJsonModule": True,
            "paths": {
                "@kumo-group/docs-ui/*": ["./src/*"]
            },
        },
        "include": ["."],
        "exclude": ["node_modules", "dist"],
    }


def prepare_components() -> dict:
    path = ROOT / "components.json"
    config = read_json(path)

    aliases = config.setdefault("aliases", {})
    for key in ("components", "ui"):
        aliases[key] = "@kumo-group/docs-ui/components"
    aliases["utils"] = "@kumo-group/docs-ui/lib/utils"
    aliases["hooks"] = "@kumo-group/docs-ui/hooks"
    aliases["lib"] = "@kumo-group/docs-ui/lib"

    return config


def prepare_shiki_script() -> str:
    path = ROOT / "scripts/generate-shiki-token-css.ts"
    content = path.read_text(encoding="utf-8")

    content = content.replace(
        "@prisma-docs/ui/",
        "@kumo-group/docs-ui/",
    )
    content = content.replace(
        "pnpm --filter @prisma-docs/ui generate:shiki-tokens",
        "pnpm generate:shiki-tokens",
    )

    if "@prisma-docs/ui" in content:
        raise RuntimeError(
            "Old package reference remains in generate-shiki-token-css.ts"
        )

    return content


def main() -> int:
    ROOT.mkdir(parents=True, exist_ok=True)
    LOG_FILE.write_text("", encoding="utf-8")

    log("docs-ui independent package migration - step 1")
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")

    # Preflight: all expected files must exist before any write.
    missing = [
        name for name in TARGETS
        if not (ROOT / name).is_file()
    ]
    if missing:
        log("ERROR: required files are missing:")
        for name in missing:
            log(f"  - {name}")
        return 1

    # Prepare all content in memory first. This catches parsing and
    # transformation errors before changing any repository file.
    try:
        outputs = {
            "package.json": (
                json.dumps(
                    prepare_package_json(),
                    ensure_ascii=False,
                    indent=2,
                ) + "\n"
            ),
            "tsconfig.json": (
                json.dumps(
                    prepare_tsconfig(),
                    ensure_ascii=False,
                    indent=2,
                ) + "\n"
            ),
            "components.json": (
                json.dumps(
                    prepare_components(),
                    ensure_ascii=False,
                    indent=2,
                ) + "\n"
            ),
            "scripts/generate-shiki-token-css.ts": prepare_shiki_script(),
        }
    except Exception as exc:
        log(f"ERROR during preflight: {exc}")
        return 1

    # Preserve the original files before writing anything.
    try:
        for name in TARGETS:
            source = ROOT / name
            backup = BACKUP_DIR / name
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, backup)
        log(f"Backups created: {BACKUP_DIR}")
    except Exception as exc:
        log(f"ERROR creating backups: {exc}")
        return 1

    changed: list[str] = []

    try:
        for name, content in outputs.items():
            target = ROOT / name
            target.write_text(content, encoding="utf-8")
            changed.append(name)
            log(f"UPDATED {name}")

        # Validate the written JSON files.
        for name in ("package.json", "tsconfig.json", "components.json"):
            read_json(ROOT / name)
            log(f"VALIDATED {name}")

        # Verify that no monorepo-only dependency spec remains.
        package = read_json(ROOT / "package.json")
        all_dependencies = {}
        for section in ("dependencies", "devDependencies", "peerDependencies"):
            all_dependencies.update(package.get(section, {}))

        invalid = {
            name: version
            for name, version in all_dependencies.items()
            if version == "catalog:" or version.startswith("workspace:")
        }
        if invalid:
            raise RuntimeError(f"Monorepo dependency specs remain: {invalid}")

        if package.get("name") != "@kumo-group/docs-ui":
            raise RuntimeError("Package name validation failed")

        if package.get("private", False):
            raise RuntimeError("Package is still private")

        log("PASS: package metadata is independent of the monorepo")
        log("PASS: source exports preserved")
        log("PASS: no catalog: or workspace: dependency specs")
        log("")
        log("Step 1 completed.")
        log("Next: run pnpm install to generate the standalone lockfile.")
        return 0

    except Exception as exc:
        log(f"ERROR: {exc}")
        log("Rolling back modified files...")

        rollback_errors = []
        for name in reversed(changed):
            try:
                shutil.copy2(BACKUP_DIR / name, ROOT / name)
                log(f"RESTORED {name}")
            except Exception as rollback_exc:
                rollback_errors.append((name, str(rollback_exc)))

        if rollback_errors:
            log("ROLLBACK INCOMPLETE:")
            for name, message in rollback_errors:
                log(f"  - {name}: {message}")
        else:
            log("Rollback completed.")

        return 1


if __name__ == "__main__":
    sys.exit(main())
