from __future__ import annotations

import json
import zipfile
from pathlib import Path

from backend.excel_exporter import build_excel_report
from backend.main import build_dashboard_payload

OUT_DIR = Path(__file__).resolve().parent / "frontend" / "public" / "data"


def export_static_bundle(out_dir: Path | None = None) -> dict[str, str]:
    target = out_dir or OUT_DIR
    target.mkdir(parents=True, exist_ok=True)

    payload = build_dashboard_payload()
    json_path = target / "dashboard.json"
    json_text = json.dumps(payload, ensure_ascii=False, indent=2)
    assert chr(36) not in json_text, "Dollar sign detected in dashboard.json"
    json_path.write_text(json_text, encoding="utf-8")

    xlsx_bytes = build_excel_report(payload)
    xlsx_path = target / "hkex_6stock_unlock_monitor.xlsx"
    xlsx_path.write_bytes(xlsx_bytes)

    with zipfile.ZipFile(xlsx_path) as zf:
        for name in zf.namelist():
            if name.endswith(".xml"):
                xml_text = zf.read(name).decode("utf-8", errors="ignore")
                assert chr(36) not in xml_text, f"Dollar sign detected in {name}"

    return {
        "json_path": str(json_path),
        "xlsx_path": str(xlsx_path),
        "as_of_date": payload["as_of_date"],
    }


if __name__ == "__main__":
    res = export_static_bundle()
    print(f"已匯出靜態部署快照：{res['json_path']} 及 {res['xlsx_path']}（參考日：{res['as_of_date']}）")
