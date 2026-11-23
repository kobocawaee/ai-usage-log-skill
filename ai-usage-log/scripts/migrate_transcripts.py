"""一次性整理：把 ai-log 底下的「*_對話紀錄.md」搬進 transcripts/ 子資料夾，並把圖片連結改成 ../images/。

用法：
    python migrate_transcripts.py --output-dir <ai-log 資料夾>          # 預覽（不會動任何檔案）
    python migrate_transcripts.py --output-dir <ai-log 資料夾> --apply  # 實際執行

做的事：
- 只處理 <output-dir> 最上層、檔名以「_對話紀錄.md」結尾的檔案。
- 搬到 <output-dir>/transcripts/（資料夾不存在會自動建立）。
- 檔案內的 images/xxx.png 改成 ../images/xxx.png（已經是 ../images/ 的不會重複修改）。
- 目標已有同名檔案就跳過，不覆蓋。
- --apply 時先寫入新位置、確認內容正確後才刪除原檔。只用標準函式庫。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SUFFIX = "_對話紀錄.md"
SUBDIR = "transcripts"
# 前面不是文字／點／斜線，後面接著圖片檔名（.png 或 fallback 的 .html）
IMG_REF = re.compile(r"(?<![\w./\\-])images/([^\s|)\]]+\.(?:png|html))")


def fix_links(text: str) -> tuple[str, int]:
    return IMG_REF.subn(r"../images/\1", text)


def plan(output_dir: Path) -> list[dict]:
    out = []
    for f in sorted(Path(output_dir).glob(f"*{SUFFIX}")):
        if not f.is_file():
            continue
        dest = Path(output_dir) / SUBDIR / f.name
        out.append({"src": f, "dest": dest, "skip": dest.exists()})
    return out


def migrate(output_dir: Path, apply: bool = False) -> dict:
    result = {"moved": [], "skipped": [], "links_fixed": 0}
    for item in plan(output_dir):
        src, dest = item["src"], item["dest"]
        if item["skip"]:
            result["skipped"].append(src.name)
            continue
        raw = src.read_bytes().decode("utf-8")  # 保留 BOM 與換行
        new, n = fix_links(raw)
        result["moved"].append((src.name, n))
        result["links_fixed"] += n
        if not apply:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(new.encode("utf-8"))
        if dest.read_bytes().decode("utf-8") != new:  # 寫入確認無誤才刪原檔
            raise RuntimeError(f"寫入後內容不一致，原檔保留：{src}")
        src.unlink()
    return result


def main(argv=None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-dir", required=True, type=Path, help="ai-log 資料夾")
    ap.add_argument("--apply", action="store_true", help="實際執行（不加則只預覽）")
    a = ap.parse_args(argv)
    if not a.output_dir.is_dir():
        print(f"找不到資料夾：{a.output_dir}", file=sys.stderr)
        return 1
    r = migrate(a.output_dir, a.apply)
    verb = "已搬移" if a.apply else "將搬移（預覽，尚未動任何檔案）"
    print(f"{verb} {len(r['moved'])} 個檔案，修正 {r['links_fixed']} 個圖片連結。")
    for name, n in r["moved"]:
        print(f"  {name}  （連結 {n} 個）")
    if r["skipped"]:
        print(f"略過 {len(r['skipped'])} 個（transcripts/ 已有同名檔案，未覆蓋）：" + "、".join(r["skipped"]))
    if not a.apply and r["moved"]:
        print("確認無誤後，加上 --apply 再執行一次。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
