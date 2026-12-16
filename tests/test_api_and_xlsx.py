import io
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from backend.main import app


def test_api_crud_and_zero_dollar_live_excel(tmp_path: Path, monkeypatch) -> None:
    db_file = tmp_path / "test_monitor.db"
    monkeypatch.setenv("MONITOR_DB_PATH", str(db_file))

    with TestClient(app) as client:
        # 1. Dashboard loads all 6 padded codes sorted by unlock_date
        resp = client.get("/api/dashboard")
        assert resp.status_code == 200
        data = resp.json()
        codes = [s["stock_code"] for s in data["stocks"]]
        assert codes == [
            "03317.HK",
            "06651.HK",
            "06600.HK",
            "06082.HK",
            "02513.HK",
            "00100.HK",
        ]

        # 2. Borrow rate update on 06651.HK flips badge
        patch_resp = client.patch(
            "/api/stocks/06651.HK/inputs",
            json={"borrow_rate_pct": 18.0},
        )
        assert patch_resp.status_code == 200
        s6651 = next(s for s in patch_resp.json()["stocks"] if s["stock_code"] == "06651.HK")
        assert s6651["trigger"]["primary_badge"] == "可分批介入"

        # 3. Editable Pre-IPO rounds on 02513.HK computes HKD cost and paper multiple immediately
        put_resp = client.put(
            "/api/stocks/02513.HK/rounds",
            json={
                "rounds": [
                    {
                        "round_order": 1,
                        "round_name": "A輪（試算）",
                        "currency": "RMB",
                        "cost_orig": 20.0,
                        "is_estimated": 0,
                    }
                ]
            },
        )
        assert put_resp.status_code == 200
        s2513 = next(s for s in put_resp.json()["stocks"] if s["stock_code"] == "02513.HK")
        assert s2513["rounds"][0]["hkd_cost"] == 21.8
        assert s2513["rounds"][0]["paper_gain_multiple"] > 20.0

        # 4. Simulated calendar guardrail on 2027-01-06 activates banner
        set_resp = client.patch("/api/settings", json={"simulated_date": "2027-01-06"})
        assert set_resp.status_code == 200
        assert len(set_resp.json()["global_banners"]) == 1
        assert "嚴禁解禁當日追空" in set_resp.json()["global_banners"][0]["message"]

        # 4b. Verify borrow_summary, borrow_venues, and manual venue locate update
        assert data["borrow_summary"]["hkex_eligible_count"] == 6
        assert data["borrow_summary"]["ibkr_stocked_count"] == 3
        s0100 = next(s for s in data["stocks"] if s["stock_code"] == "00100.HK")
        assert len(s0100["borrow_venues"]) == 5
        assert s0100["put_warrant_count"] == 3

        v_resp = client.patch(
            "/api/stocks/00100.HK/venues/PRIME_BROKER",
            json={
                "availability_status": "PB 已鎖額度",
                "available_shares": 150000,
                "indicative_rate_pct": 14.5,
                "notes": "高盛 PB 實時回覆可鎖 15 萬股",
                "sync_to_calculator": True,
            },
        )
        assert v_resp.status_code == 200
        s0100_after = next(s for s in v_resp.json()["stocks"] if s["stock_code"] == "00100.HK")
        assert s0100_after["borrow_rate_pct"] == 14.5
        pb_venue = next(v for v in s0100_after["borrow_venues"] if v["venue_key"] == "PRIME_BROKER")
        assert pb_venue["available_shares"] == 150000
        assert pb_venue["availability_status"] == "PB 已鎖額度"

        # 5. Export Excel and audit live formulas + ZERO dollar sign across entire 4-sheet workbook
        xls_resp = client.get("/api/export/excel")
        assert xls_resp.status_code == 200
        raw_bytes = xls_resp.content

        wb = load_workbook(io.BytesIO(raw_bytes), data_only=False)
        assert wb.sheetnames == [
            "六大解禁戰情總表",
            "PreIPO成本階梯與匯率",
            "做空持倉成本與申報門檻",
            "沽空池與借貨渠道監察",
        ]

        formula_count = 0
        for ws in wb.worksheets:
            for row in ws.iter_rows():
                for cell in row:
                    val = cell.value
                    fmt = cell.number_format or ""
                    assert chr(36) not in str(val or ""), f"Found dollar sign in {ws.title}!{cell.coordinate}: {val}"
                    assert chr(36) not in fmt, f"Found dollar sign in number_format {ws.title}!{cell.coordinate}: {fmt}"
                    if isinstance(val, str) and val.startswith("="):
                        formula_count += 1
                        for err in ("#REF!", "#NAME?", "#VALUE!", "#DIV/0!"):
                            assert err not in val

        assert formula_count >= 65

        # Also check raw XML inside .xlsx zip for zero dollar signs
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            for name in zf.namelist():
                if name.endswith(".xml"):
                    xml_text = zf.read(name).decode("utf-8", errors="ignore")
                    assert chr(36) not in xml_text, f"Found dollar sign inside XML {name}"
