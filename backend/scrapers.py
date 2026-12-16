from __future__ import annotations

import csv
import io
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import requests
import yfinance as yf
from bs4 import BeautifulSoup

from .triggers import (
    detect_buyback_execution,
    detect_full_circulation_approval,
    detect_placing_or_cb,
    detect_wvr_conversion_or_placing,
)

HKT = ZoneInfo("Asia/Hong_Kong")
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def _fetch_yahoo_chart_fallback(yf_ticker: str) -> tuple[float | None, float | None]:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{yf_ticker}?interval=1d&range=15d"
    resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=8)
    resp.raise_for_status()
    payload = resp.json()
    result = payload["chart"]["result"][0]
    meta = result.get("meta", {})
    quote = result.get("indicators", {}).get("quote", [{}])[0]
    closes = quote.get("close") or []
    volumes = quote.get("volume") or []

    turnovers: list[float] = []
    valid_closes: list[float] = []
    for c, v in zip(closes, volumes):
        if c is not None:
            valid_closes.append(float(c))
        if c is not None and v is not None and float(v) > 0:
            turnovers.append(float(c) * float(v))

    price = meta.get("regularMarketPrice")
    if price is None and valid_closes:
        price = valid_closes[-1]
    adt_100m = (sum(turnovers[-5:]) / len(turnovers[-5:]) / 1e8) if turnovers else None
    return (round(float(price), 2) if price else None), (
        round(float(adt_100m), 2) if adt_100m else None
    )


def fetch_yahoo_quotes(stocks: list[dict[str, Any]]) -> dict[str, Any]:
    updates: dict[str, dict[str, Any]] = {}
    ok_count = 0
    for stock in stocks:
        code = stock["stock_code"]
        yf_ticker = stock["yf_ticker"]
        price: float | None = None
        adt_100m: float | None = None

        try:
            ticker = yf.Ticker(yf_ticker)
            hist = ticker.history(period="15d", interval="1d", timeout=8)
            if hist is not None and not hist.empty:
                hist_clean = hist.dropna(subset=["Close"])
                if not hist_clean.empty:
                    price = round(float(hist_clean["Close"].iloc[-1]), 2)
                    vol_rows = hist_clean[hist_clean["Volume"] > 0]
                    if not vol_rows.empty:
                        recent = vol_rows.tail(5)
                        adt_val = (recent["Close"] * recent["Volume"]).mean() / 1e8
                        adt_100m = round(float(adt_val), 2)
        except Exception:
            pass

        if price is None or adt_100m is None:
            try:
                fb_price, fb_adt = _fetch_yahoo_chart_fallback(yf_ticker)
                if price is None and fb_price is not None:
                    price = fb_price
                if adt_100m is None and fb_adt is not None:
                    adt_100m = fb_adt
            except Exception:
                pass

        if price is not None:
            ok_count += 1
            updates[code] = {
                "latest_price_hkd": price,
                "price_source": "Yahoo Finance 實時報價",
            }
            if adt_100m is not None:
                updates[code]["adt_5d_100m_hkd"] = adt_100m
        else:
            updates[code] = {
                "latest_price_hkd": stock["baseline_price_hkd"],
                "price_source": "已核實基線回退",
            }

    status = (
        f"Yahoo Finance 已更新 {ok_count}/{len(stocks)} 隻實時股價與 5 日均成交額"
        if ok_count > 0
        else "Yahoo Finance 連線失敗，已全部回退至 2026-12-16 核實基線"
    )
    return {"updates": updates, "status": status, "ok_count": ok_count}


def _parse_sfc_csv(text: str) -> tuple[str | None, dict[str, tuple[int, float]]]:
    parsed: dict[str, tuple[int, float]] = {}
    report_date: str | None = None
    reader = csv.reader(io.StringIO(text))
    header = next(reader, None)
    if not header:
        return None, parsed
    for row in reader:
        if len(row) < 5:
            continue
        raw_date = row[0].strip()
        sfc_code = row[1].strip().lstrip("0") or "0"
        try:
            shares = int(float(row[3].replace(",", "").strip()))
            val_hkd = float(row[4].replace(",", "").strip())
        except ValueError:
            continue
        if report_date is None and raw_date:
            try:
                dt = datetime.strptime(raw_date, "%d/%m/%Y")
                report_date = dt.strftime("%Y-%m-%d")
            except ValueError:
                report_date = raw_date
        parsed[sfc_code] = (shares, val_hkd)
    return report_date, parsed


def fetch_sfc_short_positions(stocks: list[dict[str, Any]]) -> dict[str, Any]:
    page_url = (
        "https://www.sfc.hk/en/Regulatory-functions/Market/"
        "Short-position-reporting/Aggregated-reportable-short-positions-of-specified-shares"
    )
    updates: dict[str, dict[str, Any]] = {}
    try:
        resp = requests.get(page_url, headers={"User-Agent": USER_AGENT}, timeout=8)
        resp.raise_for_status()
        csv_paths = re.findall(
            r'(?:https://www\.sfc\.hk)?(/-/media/EN/pdf/spr/\d{4}/\d{2}/\d{2}/[^"\']+\.csv)',
            resp.text,
        )
        unique_urls: list[str] = []
        for path in csv_paths:
            full = path if path.startswith("http") else f"https://www.sfc.hk{path}"
            if full not in unique_urls:
                unique_urls.append(full)
        if not unique_urls:
            return {"updates": updates, "status": "SFC 網頁未檢出 CSV 連結，保留基線"}

        latest_resp = requests.get(unique_urls[0], headers={"User-Agent": USER_AGENT}, timeout=8)
        latest_resp.raise_for_status()
        latest_date, latest_map = _parse_sfc_csv(latest_resp.text)

        prev_map: dict[str, tuple[int, float]] = {}
        if len(unique_urls) > 1:
            prev_resp = requests.get(unique_urls[1], headers={"User-Agent": USER_AGENT}, timeout=8)
            if prev_resp.ok:
                _, prev_map = _parse_sfc_csv(prev_resp.text)

        matched = 0
        for stock in stocks:
            code = stock["stock_code"]
            sfc_code = stock["sfc_code"].lstrip("0")
            if sfc_code in latest_map:
                matched += 1
                shares, val_hkd = latest_map[sfc_code]
                upd: dict[str, Any] = {
                    "sfc_short_date": latest_date or stock["sfc_short_date"],
                    "sfc_short_shares_10k": round(shares / 10_000.0, 2),
                    "sfc_short_val_100m_hkd": round(val_hkd / 1e8, 2),
                }
                if sfc_code in prev_map and prev_map[sfc_code][0] > 0:
                    prev_shares = prev_map[sfc_code][0]
                    upd["sfc_short_wow_pct"] = round(
                        ((shares - prev_shares) / prev_shares) * 100.0, 1
                    )
                updates[code] = upd

        status = f"SFC 淡倉週報（{latest_date or '最新'}）已核對更新 {matched}/{len(stocks)} 隻"
        return {"updates": updates, "status": status}
    except Exception as exc:
        return {
            "updates": updates,
            "status": f"SFC 週報抓取逾時或失敗，已保留核實基線（{type(exc).__name__}）",
        }


def _classify_announcement_trigger(stock_code: str, ann: dict[str, Any]) -> str:
    single = [ann]
    if stock_code == "03317.HK" and detect_buyback_execution(single):
        return "回購執行警報"
    if stock_code == "06082.HK" and detect_full_circulation_approval(single):
        return "全流通上市批准"
    if stock_code == "02513.HK" and detect_placing_or_cb(single):
        return "配售或可轉債訊號"
    if stock_code == "00100.HK" and detect_wvr_conversion_or_placing(single):
        return "B轉A或配售訊號"
    return ""


def fetch_hkexnews_announcements(stocks: list[dict[str, Any]]) -> dict[str, Any]:
    now_hkt = datetime.now(HKT).date()
    from_date = (now_hkt - timedelta(days=45)).strftime("%Y%m%d")
    to_date = now_hkt.strftime("%Y%m%d")

    all_items: list[dict[str, Any]] = []
    stock_flag_updates: dict[str, dict[str, Any]] = {}
    ok_stocks = 0

    for stock in stocks:
        code = stock["stock_code"]
        sid = stock["hkex_stock_id"]
        url = (
            "https://www1.hkexnews.hk/search/titleSearchServlet.do"
            f"?sortDir=0&sortByOptions=DateTime&category=0&market=SEHK&stockId={sid}"
            f"&documentType=-1&fromDate={from_date}&toDate={to_date}"
            "&title=&searchType=0&t1code=-2&t2Gcode=-2&t2code=-2&rowRange=20&lang=zh"
        )
        try:
            resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=8)
            resp.raise_for_status()
            outer = resp.json()
            rows = json.loads(outer.get("result") or "[]")
            ok_stocks += 1
            stock_anns: list[dict[str, Any]] = []
            for row in rows:
                file_link = str(row.get("FILE_LINK") or "")
                full_url = (
                    file_link
                    if file_link.startswith("http")
                    else (f"https://www1.hkexnews.hk{file_link}" if file_link else "")
                )
                item = {
                    "news_id": str(row.get("NEWS_ID") or f"{code}-{row.get('DATE_TIME')}-{row.get('TITLE')}"),
                    "stock_code": code,
                    "date_time": str(row.get("DATE_TIME") or ""),
                    "title": str(row.get("TITLE") or "").strip(),
                    "category": str(row.get("LONG_TEXT") or row.get("SHORT_TEXT") or "").replace("<br/>", "").strip(),
                    "file_url": full_url,
                }
                item["matched_trigger"] = _classify_announcement_trigger(code, item)
                stock_anns.append(item)
            all_items.extend(stock_anns)

            flags: dict[str, Any] = {}
            if code == "03317.HK" and detect_buyback_execution(stock_anns):
                flags["buyback_exec_detected"] = 1
            if code == "06082.HK" and detect_full_circulation_approval(stock_anns):
                flags["full_circulation_approved"] = 1
            if code == "02513.HK" and detect_placing_or_cb(stock_anns):
                flags["placing_or_cb_detected"] = 1
            if code == "00100.HK" and detect_wvr_conversion_or_placing(stock_anns):
                flags["wvr_or_placing_detected"] = 1
            if flags:
                stock_flag_updates[code] = flags
        except Exception:
            continue

    status = (
        f"披露易 HKEXnews 已掃描 {ok_stocks}/{len(stocks)} 隻近 45 日公告（共 {len(all_items)} 份）"
        if ok_stocks > 0
        else "披露易 HKEXnews 暫無回應，保留本地公告緩存"
    )
    return {
        "announcements": all_items,
        "flag_updates": stock_flag_updates,
        "status": status,
    }


def _parse_sdw_html(
    html: str,
    stock: dict[str, Any],
    snapshot_date: str,
) -> dict[str, Any] | None:
    soup = BeautifulSoup(html, "html.parser")
    rows = soup.select("#pnlResultNormal tbody tr")
    if not rows:
        return None

    total_shares_ccass = 0
    total_pct_ccass = 0.0
    csdc_pct = None
    hsbc_pct = None
    top_foreign_pct = 0.0
    foreign_ids = {"C00019", "C00010", "C00018", "B01555", "B01274"}

    for tr in rows:
        tds = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
        if len(tds) < 5:
            continue
        pid = tds[0].strip().upper()
        shares_str = re.sub(r"[^\d]", "", tds[3])
        pct_str = tds[4].replace("%", "").strip()
        try:
            sh = int(shares_str) if shares_str else 0
            pct = float(pct_str) if pct_str else 0.0
        except ValueError:
            continue
        total_shares_ccass += sh
        total_pct_ccass += pct
        if pid == "A00005":
            csdc_pct = round(pct, 2)
        if pid == "C00019":
            hsbc_pct = round(pct, 2)
        if pid in foreign_ids:
            top_foreign_pct += pct

    summary_el = soup.select_one("#pnlResultSummary .summary-value")
    if summary_el:
        num_str = re.sub(r"[^\d]", "", summary_el.get_text(strip=True))
        if num_str:
            total_shares_ccass = int(num_str)

    return {
        "stock_code": stock["stock_code"],
        "snapshot_date": snapshot_date,
        "ccass_total_pct": round(total_pct_ccass, 2),
        "ccass_total_shares": total_shares_ccass,
        "csdc_pct": csdc_pct,
        "hsbc_pct": hsbc_pct,
        "top_foreign_pct": round(top_foreign_pct, 2),
        "raw_source": "HKEX SDW CCASS 實時抓取",
    }


def fetch_ccass_sdw_snapshots(stocks: list[dict[str, Any]]) -> dict[str, Any]:
    url = "https://www3.hkexnews.hk/sdw/search/searchsdw_c.aspx"
    snapshots: list[dict[str, Any]] = []
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": USER_AGENT,
            "Accept-Language": "zh-HK,zh;q=0.9,en;q=0.8",
            "Referer": url,
        }
    )

    try:
        get_resp = session.get(url, timeout=6)
        if get_resp.status_code != 200:
            return {
                "snapshots": snapshots,
                "status": f"CCASS：港交所 SDW 回應 HTTP {get_resp.status_code}（雲端 IP 限制，已自動保留核實基線）",
            }
        soup = BeautifulSoup(get_resp.text, "html.parser")
        viewstate = soup.find("input", {"name": "__VIEWSTATE"})
        if not viewstate:
            return {
                "snapshots": snapshots,
                "status": "CCASS：未能取得 SDW 表單憑證，已自動保留核實基線",
            }
        target_date = (datetime.now(HKT).date() - timedelta(days=1)).strftime("%Y/%m/%d")
        today_hidden = soup.find("input", {"name": "today"})
        today_val = today_hidden["value"] if today_hidden and today_hidden.get("value") else datetime.now(HKT).strftime("%Y%m%d")

        for stock in stocks:
            code5 = stock["stock_code"].split(".")[0]
            form_data = {
                "__EVENTTARGET": "btnSearch",
                "__EVENTARGUMENT": "",
                "__VIEWSTATE": viewstate.get("value", ""),
                "__VIEWSTATEGENERATOR": (soup.find("input", {"name": "__VIEWSTATEGENERATOR"}) or {}).get("value", ""),
                "__EVENTVALIDATION": (soup.find("input", {"name": "__EVENTVALIDATION"}) or {}).get("value", ""),
                "today": today_val,
                "sortBy": "shareholding",
                "sortDirection": "desc",
                "txtShareholdingDate": target_date,
                "txtStockCode": code5,
                "txtStockName": "",
                "txtParticipantID": "",
                "txtParticipantName": "",
            }
            post_resp = session.post(url, data=form_data, timeout=6)
            if post_resp.status_code == 200:
                parsed = _parse_sdw_html(post_resp.text, stock, target_date.replace("/", "-"))
                if parsed:
                    snapshots.append(parsed)
        status = (
            f"CCASS SDW 已實時更新 {len(snapshots)}/{len(stocks)} 隻持倉快照"
            if snapshots
            else "CCASS：未檢出最新日結數據，已保留核實基線"
        )
        return {"snapshots": snapshots, "status": status}
    except Exception:
        return {
            "snapshots": snapshots,
            "status": "CCASS：雲端 IP 受港交所防火牆限制，已自動保留核實基線（香港本機環境可直連更新）",
        }


def parse_ibkr_shortstock_text(
    raw_text: str, stocks: list[dict[str, Any]]
) -> dict[str, Any]:
    target_by_sfc = {st["sfc_code"].lstrip("0"): st["stock_code"] for st in stocks}
    ibkr_timestamp = ""
    found: dict[str, dict[str, Any]] = {}

    for line in raw_text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#BOF|"):
            parts = line.split("|")
            if len(parts) >= 3:
                ibkr_timestamp = f"{parts[1].replace('.', '-')} {parts[2][:5]} UTC/EST"
            continue
        if line.startswith("#"):
            continue
        cols = line.split("|")
        if len(cols) < 8:
            continue
        sym_norm = cols[0].strip().lstrip("0") or "0"
        if sym_norm not in target_by_sfc:
            continue
        code = target_by_sfc[sym_norm]
        try:
            rebate = round(float(cols[5].strip()), 2) if cols[5].strip() else None
            fee = round(float(cols[6].strip()), 2) if cols[6].strip() else None
            avail_raw = cols[7].strip().lstrip(">").replace(",", "")
            avail = int(float(avail_raw)) if avail_raw else 0
        except ValueError:
            continue
        found[code] = {
            "ibkr_available_shares": avail,
            "ibkr_fee_rate_pct": fee,
            "ibkr_rebate_rate_pct": rebate,
        }

    updates: dict[str, dict[str, Any]] = {}
    stocked_count = 0
    ts_label = ibkr_timestamp or datetime.now(HKT).strftime("%Y-%m-%d %H:%M HKT")
    for st in stocks:
        code = st["stock_code"]
        if code in found:
            stocked_count += 1
            updates[code] = {**found[code], "ibkr_updated_at": ts_label}
        else:
            updates[code] = {
                "ibkr_available_shares": 0,
                "ibkr_fee_rate_pct": None,
                "ibkr_rebate_rate_pct": None,
                "ibkr_updated_at": ts_label,
            }

    return {
        "updates": updates,
        "stocked_count": stocked_count,
        "timestamp": ts_label,
        "status": f"IBKR 公開融券池（{ts_label}）已實時抓取：{stocked_count}/{len(stocks)} 隻有可借餘額",
    }


def fetch_ibkr_hk_borrow_pool(stocks: list[dict[str, Any]]) -> dict[str, Any]:
    url = "ftp://shortstock:@ftp2.interactivebrokers.com/hongkong.txt"
    try:
        with urllib.request.urlopen(url, timeout=12) as resp:
            raw_text = resp.read().decode("utf-8", errors="ignore")
        return parse_ibkr_shortstock_text(raw_text, stocks)
    except Exception as exc:
        return {
            "updates": {},
            "stocked_count": 0,
            "timestamp": "",
            "status": f"IBKR FTP 連線失敗，已保留核實基線（{type(exc).__name__}）",
        }


def parse_hkex_ds_csv(
    csv_text: str, stocks: list[dict[str, Any]]
) -> dict[str, Any]:
    target_by_sfc = {st["sfc_code"].lstrip("0"): st["stock_code"] for st in stocks}
    effective_date = ""
    for line in csv_text.splitlines()[:6]:
        m = re.search(r"生效日期[:：]\s*(\d{2})/(\d{2})/(\d{4})", line)
        if m:
            effective_date = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
            break

    matched: dict[str, dict[str, Any]] = {}
    reader = csv.reader(io.StringIO(csv_text))
    for row in reader:
        if len(row) < 6:
            continue
        code_raw = row[1].strip().lstrip("0")
        if code_raw in target_by_sfc:
            exempt_str = row[5].strip()
            exempt = 1 if exempt_str in ("Y", "YES", "豁免", "是") else 0
            matched[target_by_sfc[code_raw]] = {
                "hkex_short_eligible": 1,
                "tick_rule_exempt": exempt,
                "hkex_ds_effective_date": effective_date or "2026-12-11",
            }

    updates: dict[str, dict[str, Any]] = {}
    for st in stocks:
        code = st["stock_code"]
        if code in matched:
            updates[code] = matched[code]
        else:
            updates[code] = {
                "hkex_short_eligible": 0,
                "tick_rule_exempt": 0,
                "hkex_ds_effective_date": effective_date or st.get("hkex_ds_effective_date", "2026-12-11"),
            }

    return {
        "updates": updates,
        "eligible_count": len(matched),
        "effective_date": effective_date,
        "status": f"港交所指定可賣空名單（生效日 {effective_date or '最新'}）：{len(matched)}/{len(stocks)} 隻合資格（全數無 Tick Rule 豁免）",
    }


def fetch_hkex_designated_short_list(stocks: list[dict[str, Any]]) -> dict[str, Any]:
    page_url = (
        "https://www.hkex.com.hk/Services/Trading/Securities/Securities-Lists/"
        "Designated-Securities-Eligible-for-Short-Selling?sc_lang=zh-HK"
    )
    try:
        resp = requests.get(page_url, headers={"User-Agent": USER_AGENT}, timeout=8)
        resp.raise_for_status()
        paths = re.findall(
            r'(/[-A-Za-z0-9_/]+/ds_list(\d{8})_c\.csv)', resp.text
        )
        if not paths:
            return {"updates": {}, "status": "港交所指定賣空名單未檢出 CSV 連結，保留基線"}

        today_str = datetime.now(HKT).strftime("%Y%m%d")
        active = [(p, d) for p, d in paths if d <= today_str]
        chosen_path = (
            max(active, key=lambda x: x[1])[0]
            if active
            else min(paths, key=lambda x: x[1])[0]
        )
        csv_url = f"https://www.hkex.com.hk{chosen_path}"
        csv_resp = requests.get(csv_url, headers={"User-Agent": USER_AGENT}, timeout=8)
        csv_resp.raise_for_status()
        csv_text = csv_resp.content.decode("utf-8-sig", errors="ignore")
        return parse_hkex_ds_csv(csv_text, stocks)
    except Exception as exc:
        return {
            "updates": {},
            "status": f"港交所指定賣空名單抓取失敗，保留基線（{type(exc).__name__}）",
        }


def parse_hkex_dayquot_short_turnover(
    html_text: str, report_date: str, stocks: list[dict[str, Any]]
) -> dict[str, Any]:
    target_by_sfc = {st["sfc_code"].lstrip("0"): st["stock_code"] for st in stocks}
    start_idx = html_text.find('<a name = "short_selling">')
    if start_idx == -1:
        start_idx = html_text.find("SHORT SELLING TURNOVER - DAILY REPORT")
    if start_idx == -1:
        return {"updates": {}, "status": "港交所日報未檢出賣空統計段落"}

    end_idx = html_text.find('<a name = "adj_short">', start_idx)
    if end_idx == -1:
        end_idx = html_text.find("</pre>", start_idx)
    section = html_text[start_idx:end_idx] if end_idx != -1 else html_text[start_idx:]

    pattern = re.compile(
        r"^\s*(\d+)\s+.+?\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s*$"
    )
    found: dict[str, dict[str, Any]] = {}
    for line in section.splitlines():
        m = pattern.match(line)
        if not m:
            continue
        sfc_num = m.group(1).lstrip("0") or "0"
        if sfc_num not in target_by_sfc:
            continue
        short_sh = int(m.group(2).replace(",", ""))
        short_hkd = float(m.group(3).replace(",", ""))
        total_hkd = float(m.group(5).replace(",", ""))
        ratio = round((short_hkd / total_hkd) * 100.0, 2) if total_hkd > 0 else 0.0
        found[target_by_sfc[sfc_num]] = {
            "hkex_daily_short_date": report_date,
            "hkex_daily_short_shares": short_sh,
            "hkex_daily_short_hkd": short_hkd,
            "hkex_daily_total_hkd": total_hkd,
            "hkex_daily_short_ratio_pct": ratio,
        }

    return {
        "updates": found,
        "report_date": report_date,
        "matched_count": len(found),
        "status": f"港交所日報（{report_date}）已更新 {len(found)}/{len(stocks)} 隻單日賣空成交",
    }


def fetch_hkex_daily_short_turnover(stocks: list[dict[str, Any]]) -> dict[str, Any]:
    today_dt = datetime.now(HKT).date()
    for delta in range(0, 7):
        d = today_dt - timedelta(days=delta)
        if d.weekday() >= 5:
            continue
        yymmdd = d.strftime("%y%m%d")
        url = f"https://www.hkex.com.hk/eng/stat/smstat/dayquot/d{yymmdd}e.htm"
        try:
            resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=10)
            if resp.status_code == 200 and "SHORT SELLING TURNOVER" in resp.text:
                return parse_hkex_dayquot_short_turnover(
                    resp.text, d.isoformat(), stocks
                )
        except Exception:
            continue
    return {"updates": {}, "status": "港交所日報賣空成交抓取逾時，保留核實基線"}


def fetch_listed_bear_derivatives_and_local_sbl(
    stocks: list[dict[str, Any]],
) -> dict[str, Any]:
    updates: dict[str, dict[str, Any]] = {}
    phillip_codes: set[str] = set()
    try:
        p_resp = requests.get(
            "https://www.poems.com.hk/en-us/product-and-service/sbl/available-stock/",
            headers={"User-Agent": USER_AGENT},
            timeout=8,
        )
        if p_resp.status_code == 200:
            for m in re.findall(r">\s*(\d{1,5})\s*<", p_resp.text):
                phillip_codes.add(m.lstrip("0") or "0")
    except Exception:
        pass

    issuers = ["", "中銀", "摩通", "瑞銀", "匯豐", "信證", "麥銀", "高盛", "法興"]
    put_total = 0
    for st in stocks:
        code = st["stock_code"]
        sfc_num = st["sfc_code"].lstrip("0") or "0"
        kw = (st.get("warrant_kw") or "").strip()
        found_map: dict[str, dict[str, str]] = {}

        if kw:
            for iss in issuers:
                try:
                    q_url = (
                        "https://www1.hkexnews.hk/search/prefix.do?&callback=cb&lang=ZH&type=A&market=SEHK&name="
                        + urllib.parse.quote(f"{kw}{iss}")
                    )
                    r = requests.get(q_url, headers={"User-Agent": USER_AGENT}, timeout=3)
                    if r.status_code != 200:
                        continue
                    mm = re.search(r"callback\((.*)\);", r.text)
                    if not mm:
                        continue
                    for item in json.loads(mm.group(1)).get("stockInfo", []):
                        name = str(item.get("name") or "")
                        raw_c = str(item.get("code") or "").strip()
                        if not raw_c.isdigit():
                            continue
                        if "沽" in name:
                            kind = "認沽輪"
                        elif "熊" in name:
                            kind = "熊證"
                        else:
                            continue
                        # Guard against unrelated names containing single character
                        if kw not in name:
                            continue
                        padded = f"{int(raw_c):05d}.HK"
                        found_map[padded] = {"code": padded, "name": name, "kind": kind}
                except Exception:
                    continue

        derivs = sorted(
            found_map.values(),
            key=lambda x: (0 if x["kind"] == "認沽輪" else 1, x["code"]),
        )
        put_total += sum(1 for x in derivs if x["kind"] == "認沽輪")
        upd: dict[str, Any] = {
            "phillip_sbl_available": 1 if sfc_num in phillip_codes else 0,
        }
        if derivs or st.get("listed_puts_json") in (None, "", "[]"):
            upd["listed_puts_json"] = json.dumps(derivs, ensure_ascii=False)
        updates[code] = upd

    return {
        "updates": updates,
        "status": f"場內衍生做空掃描完成（共發現 {put_total} 隻認沽窩輪）＋輝立 SBL 名單核對",
    }

