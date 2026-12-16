from __future__ import annotations

import io
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill("solid", fgColor="0F172A")
SUBHEADER_FILL = PatternFill("solid", fgColor="1E293B")
ACCENT_FILL = PatternFill("solid", fgColor="EFF6FF")
SUMMARY_FILL = PatternFill("solid", fgColor="F1F5F9")
WARN_FILL = PatternFill("solid", fgColor="FEF2F2")

TITLE_FONT = Font(name="Calibri", size=13, bold=True, color="0F172A")
HEADER_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color="0F172A")
DATA_FONT = Font(name="Calibri", size=10, color="1E293B")
WARN_FONT = Font(name="Calibri", size=10, bold=True, color="B91C1C")

THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)


def _auto_fit_columns(ws: Any, min_width: int = 11, max_width: int = 38) -> None:
    for col_idx in range(1, ws.max_column + 1):
        max_len = 0
        for row_idx in range(1, ws.max_row + 1):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is None:
                continue
            s = str(val)
            if s.startswith("="):
                s = "123456.78"
            max_len = max(max_len, len(s) + (sum(1 for ch in s if ord(ch) > 127) // 2))
        ws.column_dimensions[get_column_letter(col_idx)].width = max(
            min_width, min(max_width, max_len + 3)
        )


def build_excel_report(dashboard_data: dict[str, Any]) -> bytes:
    """Build a 3-sheet live-formula Excel workbook with strictly ZERO dollar signs."""
    wb = Workbook()

    fx_usd_hkd = float(dashboard_data["settings"]["fx_usd_hkd"])
    fx_rmb_hkd = float(dashboard_data["settings"]["fx_rmb_hkd"])
    as_of_date = dashboard_data["as_of_date"]
    stocks = dashboard_data["stocks"]

    # Sheet 1: 六大解禁戰情總表
    ws1 = wb.active
    ws1.title = "六大解禁戰情總表"
    ws1.views.sheetView[0].showGridLines = True

    ws1["A1"] = "港股六大解禁半新股深度監控戰情總表（貨幣單位全部以中文標明）"
    ws1["A1"].font = TITLE_FONT
    ws1["A2"] = f"參考日期：{as_of_date}"
    ws1["C2"] = f"匯率基準：美元兌港元 {fx_usd_hkd:.2f} ｜ 人民幣兌港元 {fx_rmb_hkd:.2f}"
    ws1["F2"] = f"最後刷新：{dashboard_data['settings'].get('last_refresh_at', '')}"
    for ref in ("A2", "C2", "F2"):
        ws1[ref].font = DATA_FONT

    headers_s1 = [
        "股票代碼",
        "公司名稱",
        "優先級標籤",
        "解禁日期",
        "倒數日數",
        "招股價(港元)",
        "解禁股數(億股)",
        "總股本(億股)",
        "佔總股本比例",
        "佔流通或H股比例",
        "最新股價(港元)",
        "較招股價升跌",
        "隱含解禁市值(億港元)",
        "推算總市值(億港元)",
        "1H26營收與盈虧摘要",
        "估值指標",
        "Pre-IPO賬面回報倍數區間",
        "SFC淡倉(億港元)",
        "SFC淡倉週變動",
        "5日均成交(億港元)",
        "當前觸發引擎狀態",
    ]
    header_row_s1 = 4
    for col_idx, title in enumerate(headers_s1, start=1):
        cell = ws1.cell(row=header_row_s1, column=col_idx, value=title)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws1.row_dimensions[header_row_s1].height = 28

    stock_row_map: dict[str, int] = {}
    start_row_s1 = 5
    for idx, st in enumerate(stocks):
        r = start_row_s1 + idx
        stock_row_map[st["stock_code"]] = r
        paper_range = st["paper_gain_range"]["range_label"]
        fin_summary = f"{st['fin_period_label']} 營收 {st['fin_rev_text']}／{st['fin_profit_text']}"
        val_summary = f"{st['val_metric_type']} {st['live_val_multiple']:.1f} 倍"

        row_values = [
            st["stock_code"],
            st["name_zh"],
            st["tier_badge"],
            st["unlock_date"],
            int(st["days_remaining"]),
            float(st["ipo_price_hkd"]),
            float(st["unlock_shares_100m"]),
            float(st["total_shares_100m"]),
            f"=G{r}/H{r}",
            float(st["unlock_pct_float"]) / 100.0,
            float(st["latest_price_hkd"]),
            f"=(K{r}-F{r})/F{r}",
            f"=G{r}*K{r}",
            f"=H{r}*K{r}",
            fin_summary,
            val_summary,
            paper_range,
            float(st["sfc_short_val_100m_hkd"] or 0.0),
            float(st["sfc_short_wow_pct"] or 0.0) / 100.0,
            float(st["adt_5d_100m_hkd"] or 0.0),
            st["trigger"]["primary_badge"],
        ]

        for col_idx, val in enumerate(row_values, start=1):
            c = ws1.cell(row=r, column=col_idx, value=val)
            c.font = BOLD_FONT if col_idx in (1, 2, 21) else DATA_FONT
            c.border = THIN_BORDER
            c.alignment = Alignment(
                vertical="center",
                horizontal="right"
                if col_idx in (5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 18, 19, 20)
                else "left",
            )
            if col_idx in (6, 11, 13, 14, 18, 20):
                c.number_format = "#,##0.00"
            elif col_idx in (7, 8):
                c.number_format = "#,##0.0000"
            elif col_idx in (9, 10, 12, 19):
                c.number_format = "0.00%"
            elif col_idx == 5:
                c.number_format = "#,##0"
            if col_idx == 21 and st["trigger"]["severity"] in ("danger", "critical"):
                c.fill = WARN_FILL
                c.font = WARN_FONT

    end_row_s1 = start_row_s1 + len(stocks) - 1
    sum_row_s1 = end_row_s1 + 1
    ws1.cell(row=sum_row_s1, column=1, value="合計／等權均值").font = BOLD_FONT
    ws1.cell(row=sum_row_s1, column=7, value=f"=SUM(G{start_row_s1}:G{end_row_s1})").number_format = "#,##0.0000"
    ws1.cell(row=sum_row_s1, column=9, value=f"=AVERAGE(I{start_row_s1}:I{end_row_s1})").number_format = "0.00%"
    ws1.cell(row=sum_row_s1, column=12, value=f"=AVERAGE(L{start_row_s1}:L{end_row_s1})").number_format = "0.00%"
    ws1.cell(row=sum_row_s1, column=13, value=f"=SUM(M{start_row_s1}:M{end_row_s1})").number_format = "#,##0.00"
    ws1.cell(row=sum_row_s1, column=14, value=f"=SUM(N{start_row_s1}:N{end_row_s1})").number_format = "#,##0.00"
    ws1.cell(row=sum_row_s1, column=18, value=f"=SUM(R{start_row_s1}:R{end_row_s1})").number_format = "#,##0.00"
    ws1.cell(row=sum_row_s1, column=20, value=f"=SUM(T{start_row_s1}:T{end_row_s1})").number_format = "#,##0.00"
    for col_idx in range(1, len(headers_s1) + 1):
        cell = ws1.cell(row=sum_row_s1, column=col_idx)
        cell.fill = SUMMARY_FILL
        cell.font = BOLD_FONT
        cell.border = THIN_BORDER

    ws1.freeze_panes = "C5"

    # Sheet 2: PreIPO成本階梯與匯率
    ws2 = wb.create_sheet("PreIPO成本階梯與匯率")
    ws2.views.sheetView[0].showGridLines = True

    ws2["A1"] = "Pre-IPO 輪次成本階梯與動態匯率換算表"
    ws2["A1"].font = TITLE_FONT

    ws2["A2"] = "美元兌港元匯率"
    ws2["B2"] = fx_usd_hkd
    ws2["B2"].number_format = "0.0000"
    ws2["A3"] = "人民幣兌港元匯率"
    ws2["B3"] = fx_rmb_hkd
    ws2["B3"].number_format = "0.0000"
    for r_fx in (2, 3):
        ws2.cell(row=r_fx, column=1).font = BOLD_FONT
        ws2.cell(row=r_fx, column=1).fill = ACCENT_FILL
        ws2.cell(row=r_fx, column=2).font = BOLD_FONT
        ws2.cell(row=r_fx, column=2).fill = ACCENT_FILL
        ws2.cell(row=r_fx, column=1).border = THIN_BORDER
        ws2.cell(row=r_fx, column=2).border = THIN_BORDER

    headers_s2 = [
        "股票代碼",
        "公司名稱",
        "融資輪次",
        "原幣種",
        "原幣每股成本",
        "折合港元成本",
        "招股價(港元)",
        "較招股價折讓",
        "最新股價(港元)",
        "現價賬面倍數(倍)",
        "成本性質",
    ]
    header_row_s2 = 5
    for col_idx, title in enumerate(headers_s2, start=1):
        c = ws2.cell(row=header_row_s2, column=col_idx, value=title)
        c.font = HEADER_FONT
        c.fill = HEADER_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = THIN_BORDER
    ws2.row_dimensions[header_row_s2].height = 26

    r2 = 6
    for st in stocks:
        s1_r = stock_row_map[st["stock_code"]]
        for rnd in st["rounds"]:
            cost_val = rnd.get("cost_orig")
            ws2.cell(row=r2, column=1, value=st["stock_code"])
            ws2.cell(row=r2, column=2, value=st["name_zh"])
            ws2.cell(row=r2, column=3, value=rnd["round_name"])
            ws2.cell(row=r2, column=4, value=rnd["currency_label"])
            ws2.cell(row=r2, column=5, value=float(cost_val) if cost_val is not None else None)
            # Dynamic formula using direct B2 / B3 sheet references (zero dollar signs)
            ws2.cell(
                row=r2,
                column=6,
                value=f'=IF(E{r2}="","",IF(D{r2}="港元",E{r2},IF(D{r2}="人民幣",E{r2}*B3,E{r2}*B2)))',
            )
            ws2.cell(row=r2, column=7, value=f"='六大解禁戰情總表'!F{s1_r}")
            ws2.cell(row=r2, column=8, value=f'=IF(F{r2}="","",1-F{r2}/G{r2})')
            ws2.cell(row=r2, column=9, value=f"='六大解禁戰情總表'!K{s1_r}")
            ws2.cell(row=r2, column=10, value=f'=IF(F{r2}="","",I{r2}/F{r2})')
            ws2.cell(
                row=r2,
                column=11,
                value="估算值" if rnd.get("is_estimated") else ("待輸入" if cost_val is None else "招股書核實"),
            )
            for col_idx in range(1, 12):
                cell = ws2.cell(row=r2, column=col_idx)
                cell.font = DATA_FONT
                cell.border = THIN_BORDER
                if col_idx in (5, 6, 7, 9, 10):
                    cell.number_format = "#,##0.00"
                    cell.alignment = Alignment(horizontal="right", vertical="center")
                elif col_idx == 8:
                    cell.number_format = "0.00%"
                    cell.alignment = Alignment(horizontal="right", vertical="center")
            r2 += 1

    # Sheet 3: 做空持倉成本與申報門檻
    ws3 = wb.create_sheet("做空持倉成本與申報門檻")
    ws3.views.sheetView[0].showGridLines = True

    ws3["A1"] = "做空持倉 Carry 成本、打和跌幅及證監會淡倉申報門檻計算表（ACT/365）"
    ws3["A1"].font = TITLE_FONT
    ws3["A2"] = "港交所賣空價規則提醒：本表 6 隻股票均無 Tick Rule 豁免，不可低於最佳賣盤價（Best Ask）沽空。"
    ws3["A2"].font = WARN_FONT
    ws3["A3"] = "證監會 SFC 淡倉申報上限（港元）"
    ws3["B3"] = 30000000
    ws3["B3"].number_format = "#,##0"
    ws3["A3"].font = BOLD_FONT
    ws3["B3"].font = BOLD_FONT

    headers_s3 = [
        "股票代碼",
        "公司名稱",
        "最新股價(港元)",
        "預設淡倉規模(港元)",
        "借券年息(%)",
        "預計持倉日數",
        "借券持倉成本(港元)",
        "打和所需跌幅",
        "打和目標股價(港元)",
        "總股本(億股)",
        "0.02%股份對應市值(港元)",
        "SFC實際申報門檻(港元)",
        "申報門檻狀態檢查",
    ]
    header_row_s3 = 5
    for col_idx, title in enumerate(headers_s3, start=1):
        c = ws3.cell(row=header_row_s3, column=col_idx, value=title)
        c.font = HEADER_FONT
        c.fill = HEADER_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = THIN_BORDER
    ws3.row_dimensions[header_row_s3].height = 28

    for idx, st in enumerate(stocks):
        r3 = 6 + idx
        s1_r = stock_row_map[st["stock_code"]]
        ws3.cell(row=r3, column=1, value=st["stock_code"])
        ws3.cell(row=r3, column=2, value=st["name_zh"])
        ws3.cell(row=r3, column=3, value=f"='六大解禁戰情總表'!K{s1_r}")
        ws3.cell(row=r3, column=4, value=float(st["default_position_hkd"]))
        ws3.cell(row=r3, column=5, value=float(st["borrow_rate_pct"]))
        ws3.cell(row=r3, column=6, value=int(st["default_holding_days"]))
        ws3.cell(row=r3, column=7, value=f"=D{r3}*(E{r3}/100)*(F{r3}/365)")
        ws3.cell(row=r3, column=8, value=f"=G{r3}/D{r3}")
        ws3.cell(row=r3, column=9, value=f"=C{r3}*(1-H{r3})")
        ws3.cell(row=r3, column=10, value=f"='六大解禁戰情總表'!H{s1_r}")
        ws3.cell(row=r3, column=11, value=f"=J{r3}*100000000*0.0002*C{r3}")
        ws3.cell(row=r3, column=12, value=f"=MIN(K{r3}, B3)")
        ws3.cell(row=r3, column=13, value=f'=IF(D{r3}>=L{r3},"超過門檻須向SFC申報","低於申報門檻")')

        for col_idx in range(1, 14):
            cell = ws3.cell(row=r3, column=col_idx)
            cell.font = DATA_FONT
            cell.border = THIN_BORDER
            if col_idx in (3, 5, 7, 9):
                cell.number_format = "#,##0.00"
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif col_idx in (4, 6, 11, 12):
                cell.number_format = "#,##0"
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif col_idx == 8:
                cell.number_format = "0.00%"
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif col_idx == 10:
                cell.number_format = "#,##0.0000"
                cell.alignment = Alignment(horizontal="right", vertical="center")

    # Sheet 4: 沽空池與借貨渠道監察
    ws4 = wb.create_sheet("沽空池與借貨渠道監察")
    ws4.views.sheetView[0].showGridLines = True

    borrow_sum = dashboard_data.get("borrow_summary", {})
    ws4["A1"] = "六大解禁半新股沽空池與多渠道借貨監察（「哪裡有貨借」實況表）"
    ws4["A1"].font = TITLE_FONT
    ws4["A2"] = (
        f"IBKR 同步：{borrow_sum.get('ibkr_updated_at', '-')} ｜ "
        f"港交所賣空日報：{borrow_sum.get('hkex_daily_short_date', '-')} ｜ "
        f"指定賣空名單生效日：{borrow_sum.get('hkex_ds_effective_date', '-')}"
    )
    ws4["A2"].font = DATA_FONT

    headers_s4 = [
        "股票代碼",
        "公司名稱",
        "最新股價(港元)",
        "港交所指定賣空資格",
        "IBKR實時可借(股)",
        "IBKR可借貨值(萬港元)",
        "IBKR實時年息(%)",
        "港交所單日賣空(股)",
        "港交所單日賣空(萬港元)",
        "港交所單日總成交(萬港元)",
        "單日賣空佔比",
        "場內免借貨認沽輪／熊證",
        "最佳執行路線建議",
    ]
    header_row_s4 = 4
    for col_idx, title in enumerate(headers_s4, start=1):
        c = ws4.cell(row=header_row_s4, column=col_idx, value=title)
        c.font = HEADER_FONT
        c.fill = HEADER_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = THIN_BORDER
    ws4.row_dimensions[header_row_s4].height = 28

    for idx, st in enumerate(stocks):
        r4 = 5 + idx
        s1_r = stock_row_map[st["stock_code"]]
        elig_text = (
            "合資格（無Tick Rule豁免）"
            if int(st.get("hkex_short_eligible") or 0) == 1 and int(st.get("tick_rule_exempt") or 0) == 0
            else ("合資格（豁免Tick Rule）" if int(st.get("hkex_short_eligible") or 0) == 1 else "不可賣空")
        )
        puts = [d for d in st.get("listed_puts", []) if d.get("kind") == "認沽輪"]
        bears = [d for d in st.get("listed_puts", []) if d.get("kind") == "熊證"]
        deriv_txt = (
            "／".join(d["code"] for d in puts[:5])
            + (f"（另有熊證 {len(bears)} 隻）" if bears else "")
            if puts
            else "暫無場內認沽輪或熊證"
        )
        ibkr_fee = st.get("ibkr_fee_rate_pct")
        ws4.cell(row=r4, column=1, value=st["stock_code"])
        ws4.cell(row=r4, column=2, value=st["name_zh"])
        ws4.cell(row=r4, column=3, value=f"='六大解禁戰情總表'!K{s1_r}")
        ws4.cell(row=r4, column=4, value=elig_text)
        ws4.cell(row=r4, column=5, value=int(st.get("ibkr_available_shares") or 0))
        ws4.cell(row=r4, column=6, value=f"=E{r4}*C{r4}/10000")
        ws4.cell(row=r4, column=7, value=float(ibkr_fee) if ibkr_fee is not None else None)
        ws4.cell(row=r4, column=8, value=int(st.get("hkex_daily_short_shares") or 0))
        ws4.cell(row=r4, column=9, value=round(float(st.get("hkex_daily_short_hkd") or 0.0) / 10_000.0, 2))
        ws4.cell(row=r4, column=10, value=round(float(st.get("hkex_daily_total_hkd") or 0.0) / 10_000.0, 2))
        ws4.cell(row=r4, column=11, value=f"=IF(J{r4}>0,I{r4}/J{r4},0)")
        ws4.cell(row=r4, column=12, value=deriv_txt)
        ws4.cell(row=r4, column=13, value=st.get("borrow_routing_advice") or "")

        for col_idx in range(1, 14):
            cell = ws4.cell(row=r4, column=col_idx)
            cell.font = DATA_FONT
            cell.border = THIN_BORDER
            if col_idx in (3, 6, 7, 9, 10):
                cell.number_format = "#,##0.00"
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif col_idx in (5, 8):
                cell.number_format = "#,##0"
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif col_idx == 11:
                cell.number_format = "0.00%"
                cell.alignment = Alignment(horizontal="right", vertical="center")

    sum_r4 = 5 + len(stocks)
    ws4.cell(row=sum_r4, column=1, value="合計").font = BOLD_FONT
    ws4.cell(row=sum_r4, column=5, value=f"=SUM(E5:E{sum_r4 - 1})").number_format = "#,##0"
    ws4.cell(row=sum_r4, column=6, value=f"=SUM(F5:F{sum_r4 - 1})").number_format = "#,##0.00"
    ws4.cell(row=sum_r4, column=9, value=f"=SUM(I5:I{sum_r4 - 1})").number_format = "#,##0.00"
    ws4.cell(row=sum_r4, column=10, value=f"=SUM(J5:J{sum_r4 - 1})").number_format = "#,##0.00"
    ws4.cell(row=sum_r4, column=11, value=f"=IF(J{sum_r4}>0,I{sum_r4}/J{sum_r4},0)").number_format = "0.00%"
    for col_idx in range(1, 14):
        c = ws4.cell(row=sum_r4, column=col_idx)
        c.fill = SUMMARY_FILL
        c.font = BOLD_FONT
        c.border = THIN_BORDER

    # Table 2 on Sheet 4: Multi-Broker Borrow Venue Ledger
    v_hdr_row = sum_r4 + 2
    ws4.cell(row=v_hdr_row, column=1, value="五渠道借券貨源與人工詢價台賬").font = TITLE_FONT
    v_cols = [
        "股票代碼",
        "公司名稱",
        "借貨渠道",
        "數據來源類型",
        "貨源狀態",
        "可借／參考股數",
        "指示性借券年息(%)",
        "備註與執行說明",
        "最後核對時間",
    ]
    for col_idx, title in enumerate(v_cols, start=1):
        c = ws4.cell(row=v_hdr_row + 1, column=col_idx, value=title)
        c.font = HEADER_FONT
        c.fill = SUBHEADER_FILL
        c.border = THIN_BORDER
    vr = v_hdr_row + 2
    for st in stocks:
        for v in st.get("borrow_venues", []):
            ws4.cell(row=vr, column=1, value=st["stock_code"])
            ws4.cell(row=vr, column=2, value=st["name_zh"])
            ws4.cell(row=vr, column=3, value=v["venue_name"])
            ws4.cell(row=vr, column=4, value=v["venue_type"])
            ws4.cell(row=vr, column=5, value=v["availability_status"])
            ws4.cell(row=vr, column=6, value=v["available_shares"])
            ws4.cell(row=vr, column=7, value=v["indicative_rate_pct"])
            ws4.cell(row=vr, column=8, value=v["notes"])
            ws4.cell(row=vr, column=9, value=v["updated_at"])
            for col_idx in range(1, 10):
                cell = ws4.cell(row=vr, column=col_idx)
                cell.font = DATA_FONT
                cell.border = THIN_BORDER
                if col_idx == 6:
                    cell.number_format = "#,##0"
                    cell.alignment = Alignment(horizontal="right", vertical="center")
                elif col_idx == 7:
                    cell.number_format = "#,##0.00"
                    cell.alignment = Alignment(horizontal="right", vertical="center")
            vr += 1

    for ws in (ws1, ws2, ws3, ws4):
        _auto_fit_columns(ws)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
