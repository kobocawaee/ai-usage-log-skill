import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ai-usage-log" / "scripts"))
import migrate_transcripts as mt  # noqa: E402

MD = ("| 時間 | 節點 | 類型 | 對應圖片 |\r\n| 2026-10-30 19:45 | 01 指令 | 人的輸入 | images/1030_PRD_王小明_01.png |\r\n"
      "| x | 02 | AI 產出 | images/1030_PRD_王小明_02.png |\r\n另有路徑 ../images/old.png 與 docs/images/a.png 不要動\r\n")


def make(tmp_path):
    ai = tmp_path / "ai-log"
    (ai / "images").mkdir(parents=True)
    (ai / "1030_PRD_王小明_對話紀錄.md").write_bytes(("﻿" + MD).encode("utf-8"))
    (ai / "README.md").write_text("不是對話紀錄", encoding="utf-8")
    return ai


def test_fix_links_only_touches_image_refs():
    new, n = mt.fix_links(MD)
    assert n == 2
    assert "| ../images/1030_PRD_王小明_01.png |" in new
    assert "../images/old.png" in new and "../../images/old.png" not in new  # 已是 ../ 不重複
    assert "docs/images/a.png" in new  # 別的資料夾底下的 images 不動


def test_preview_changes_nothing(tmp_path, capsys):
    ai = make(tmp_path)
    assert mt.main(["--output-dir", str(ai)]) == 0
    assert (ai / "1030_PRD_王小明_對話紀錄.md").exists() and not (ai / "transcripts").exists()
    assert "預覽" in capsys.readouterr().out


def test_apply_moves_fixes_links_and_keeps_bom_and_crlf(tmp_path):
    ai = make(tmp_path)
    assert mt.main(["--output-dir", str(ai), "--apply"]) == 0
    assert not (ai / "1030_PRD_王小明_對話紀錄.md").exists()
    raw = (ai / "transcripts" / "1030_PRD_王小明_對話紀錄.md").read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf") and b"\r\n" in raw
    text = raw.decode("utf-8")
    assert "../images/1030_PRD_王小明_01.png" in text
    assert (ai / "README.md").exists()  # 其他檔案不動


def test_existing_destination_is_not_overwritten(tmp_path):
    ai = make(tmp_path)
    (ai / "transcripts").mkdir()
    (ai / "transcripts" / "1030_PRD_王小明_對話紀錄.md").write_text("OLD", encoding="utf-8")
    r = mt.migrate(ai, apply=True)
    assert r["skipped"] == ["1030_PRD_王小明_對話紀錄.md"] and r["moved"] == []
    assert (ai / "transcripts" / "1030_PRD_王小明_對話紀錄.md").read_text(encoding="utf-8") == "OLD"
    assert (ai / "1030_PRD_王小明_對話紀錄.md").exists()  # 沒搬，原檔保留


def test_rerun_after_apply_does_nothing(tmp_path):
    ai = make(tmp_path)
    mt.migrate(ai, apply=True)
    assert mt.migrate(ai, apply=True) == {"moved": [], "skipped": [], "links_fixed": 0}


def test_missing_folder(tmp_path):
    assert mt.main(["--output-dir", str(tmp_path / "nope")]) == 1
