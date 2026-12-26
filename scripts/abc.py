
#!/usr/bin/env python3
from pathlib import Path
from datetime import datetime
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "src/data/site-nav.ts"
BACKUP_DIR = ROOT / "scripts/.backup/kumo-site-nav"

OLD = '''  {
    label: "Data guide",
    href: "https://kumose.cc",
    external: true,
  },
  {
    label: "Examples",
    href: "https://kumose.cc",
    external: true,
  },'''

NEW = '''  {
    label: "Data guide",
    href: "https://kumose.cc/dataguide",
    external: true,
  },
  {
    label: "Examples",
    href: "https://kumose.cc/examples",
    external: true,
  },'''


def fail(message: str) -> None:
    print(f"[ERROR] {message}")
    sys.exit(1)


def main() -> None:
    print(f"[ROOT] {ROOT}")
    print(f"[TARGET] {TARGET.relative_to(ROOT)}")

    if not TARGET.is_file():
        fail("目标文件不存在")

    original = TARGET.read_text(encoding="utf-8")
    count = original.count(OLD)

    print(f"[CHECK] Data guide / Examples 原始区块命中次数：{count}")

    if count != 1:
        fail(f"预期命中 1 次，实际命中 {count} 次；未修改文件")

    updated = original.replace(OLD, NEW, 1)

    expected = {
        "https://kumose.cc/dataguide": 1,
        "https://kumose.cc/examples": 1,
    }

    for value, wanted in expected.items():
        actual = updated.count(value)
        print(f"[CHECK] {value}：预期 {wanted} 次，实际 {actual} 次")
        if actual != wanted:
            fail(f"替换结果校验失败：{value}")

    if updated.count('href: "https://kumose.cc"') != 0:
        fail("仍存在未区分的 Kumo 根域导航链接")

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = BACKUP_DIR / timestamp
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup = backup_dir / TARGET.name
    shutil.copy2(TARGET, backup)
    print(f"[BACKUP] {backup}")

    try:
        TARGET.write_text(updated, encoding="utf-8")

        written = TARGET.read_text(encoding="utf-8")
        if written != updated:
            raise RuntimeError("写入后内容校验不一致")

        print("[SUCCESS] site-nav.ts 两个资源链接已分别更新")
        print("  Data guide -> https://kumose.cc/dataguide")
        print("  Examples   -> https://kumose.cc/examples")

    except Exception as exc:
        shutil.copy2(backup, TARGET)
        fail(f"修改失败，已从备份回滚：{exc}")


if __name__ == "__main__":
    main()
