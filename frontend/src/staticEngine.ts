import type {
  DashboardResponse,
  GlobalBanner,
  PreIpoRound,
  StockItem,
  TriggerEval,
} from "./types";

const STORAGE_KEY = "hkex_unlock_monitor_static_state_v1";

function daysBetweenIso(fromIso: string, toIso: string): number {
  const a = new Date(`${fromIso}T00:00:00Z`).getTime();
  const b = new Date(`${toIso}T00:00:00Z`).getTime();
  return Math.round((b - a) / 86400000);
}

function currencyToLabel(curr: string): string {
  const c = (curr || "HKD").toUpperCase();
  if (c === "USD") return "美元";
  if (c === "RMB" || c === "CNY") return "人民幣";
  return "港元";
}

function convertToHkd(
  amount: number,
  currency: string,
  usdHkd: number,
  rmbHkd: number
): number {
  const c = (currency || "HKD").toUpperCase();
  if (c === "USD") return amount * usdHkd;
  if (c === "RMB" || c === "CNY") return amount * rmbHkd;
  return amount;
}

function evalTriggersClient(stock: StockItem, asOfIso: string): TriggerEval {
  const code = stock.stock_code;
  const alerts: TriggerEval["alerts"] = [];
  let calendarGuardrailActive = false;
  let primaryBadge = stock.trigger.primary_badge;
  let severity: TriggerEval["severity"] = stock.trigger.severity;

  if (code === "06651.HK") {
    const rate = Number(stock.borrow_rate_pct ?? 100);
    const postFloat =
      asOfIso >= "2026-12-30" &&
      Number(stock.ccass_free_float_expansion_pct ?? 0) >= 5;
    if (rate <= 20 || postFloat) {
      primaryBadge = "可分批介入";
      severity = "ready";
      alerts.push({
        rule_type: "gate_open",
        severity: "ready",
        title: "高息閘門已解除：可分批介入",
        message: `借券年息已降至 ${rate.toFixed(1)}%（<= 20%），符合分批部署條件。`,
      });
    } else {
      primaryBadge = "暫緩建倉（高息軋空風險）";
      severity = "danger";
      alerts.push({
        rule_type: "borrow_gate",
        severity: "danger",
        title: "高息軋空風險閘門鎖定",
        message: `目前借券年息為 ${rate.toFixed(1)}%（高於 20.0% 安全上限）。年息降至 20% 或以下，或 12 月 30 日解禁後流通盤大增前，暫緩建倉。`,
      });
    }
    return {
      primary_badge: primaryBadge,
      severity,
      alerts,
      calendar_guardrail_active: false,
    };
  }

  if (code === "06082.HK") {
    if (stock.full_circulation_approved === 1) {
      return {
        primary_badge: "全流通就緒",
        severity: "ready",
        alerts: [
          {
            rule_type: "hard_switch_open",
            severity: "ready",
            title: "硬開關已切換：全流通批文落地",
            message: "偵測到 8.68 億股 H 股全流通上市批准／轉換完成，可沽售籌碼正式就緒。",
          },
        ],
        calendar_guardrail_active: false,
      };
    }
    return {
      primary_badge: "批文未落地：慎防 15 億港元擁擠淡倉逼空",
      severity: "danger",
      alerts: [
        {
          rule_type: "hard_switch_locked",
          severity: "danger",
          title: "全流通硬開關未開啟：紅色逼空警告",
          message: `8.68 億股 H 股全流通上市批文尚未落地（截至 2026-11-30 仍未完成轉換），SFC 淡倉金額高達 ${(stock.sfc_short_val_100m_hkd ?? 15.18).toFixed(2)} 億港元，慎防擁擠淡倉逼空。`,
        },
      ],
      calendar_guardrail_active: false,
    };
  }

  if (code === "02513.HK") {
    const baseAlerts = stock.trigger.alerts.filter(
      (a) => a.rule_type !== "calendar_guardrail"
    );
    alerts.push(...baseAlerts);
    if (asOfIso >= "2027-01-06" && asOfIso <= "2027-01-08") {
      calendarGuardrailActive = true;
      severity = "danger";
      alerts.unshift({
        rule_type: "calendar_guardrail",
        severity: "danger",
        title: "【日曆護欄警報】2027-01-06 至 2027-01-08 禁忌窗口",
        message: "嚴禁解禁當日追空（2026-07-09 半年解禁曾單日急升逾 20%）",
      });
    } else if (severity === "danger") {
      severity = "watch";
    }
    return {
      primary_badge: primaryBadge,
      severity,
      alerts,
      calendar_guardrail_active: calendarGuardrailActive,
    };
  }

  return stock.trigger;
}

export function recomputeDashboardClient(
  raw: DashboardResponse
): DashboardResponse {
  const usdHkd = Number(raw.settings.fx_usd_hkd || 7.78);
  const rmbHkd = Number(raw.settings.fx_rmb_hkd || 1.09);
  const asOfIso =
    raw.settings.simulated_date && raw.settings.simulated_date.trim()
      ? raw.settings.simulated_date.trim()
      : new Date(Date.now() + 8 * 3600 * 1000).toISOString().slice(0, 10);

  const globalBanners: GlobalBanner[] = [];

  const stocks: StockItem[] = raw.stocks.map((st) => {
    const daysRemaining = daysBetweenIso(asOfIso, st.unlock_date);
    const rounds: PreIpoRound[] = st.rounds.map((r) => {
      const currLabel = currencyToLabel(r.currency);
      if (r.cost_orig === null || r.cost_orig === undefined || r.cost_orig <= 0) {
        return {
          ...r,
          currency_label: currLabel,
          hkd_cost: null,
          discount_to_ipo_pct: null,
          paper_gain_multiple: null,
          net_gain_pct: null,
        };
      }
      const hkdCost = convertToHkd(r.cost_orig, r.currency, usdHkd, rmbHkd);
      const disc =
        st.ipo_price_hkd > 0 ? (1 - hkdCost / st.ipo_price_hkd) * 100 : 0;
      const mult = hkdCost > 0 ? st.latest_price_hkd / hkdCost : 0;
      return {
        ...r,
        currency_label: currLabel,
        hkd_cost: Number(hkdCost.toFixed(2)),
        discount_to_ipo_pct: Number(disc.toFixed(2)),
        paper_gain_multiple: Number(mult.toFixed(2)),
        net_gain_pct: Number(((mult - 1) * 100).toFixed(2)),
      };
    });

    const mults = rounds
      .map((r) => r.paper_gain_multiple)
      .filter((m): m is number => m !== null && m !== undefined);
    let rangeLabel = "待補充輪次成本";
    if (mults.length > 0) {
      const early = mults[0];
      const latest = mults[mults.length - 1];
      rangeLabel =
        Math.abs(early - latest) < 0.01
          ? `${early.toFixed(2)} 倍`
          : `${latest.toFixed(2)} 倍 至 ${early.toFixed(2)} 倍`;
    }

    const trigger = evalTriggersClient(st, asOfIso);
    if (trigger.calendar_guardrail_active) {
      globalBanners.push({
        stock_code: st.stock_code,
        name_zh: st.name_zh,
        severity: "danger",
        message:
          "【日曆護欄警報｜02513.HK 智譜】嚴禁解禁當日追空（2026-07-09 半年解禁曾單日急升逾 20%）",
      });
    }

    return {
      ...st,
      days_remaining: daysRemaining,
      rounds,
      paper_gain_range: {
        min_multiple: mults.length ? Math.min(...mults) : null,
        max_multiple: mults.length ? Math.max(...mults) : null,
        early_multiple: mults.length ? mults[0] : null,
        latest_multiple: mults.length ? mults[mults.length - 1] : null,
        range_label: rangeLabel,
      },
      trigger,
    };
  });

  const result: DashboardResponse = {
    ...raw,
    as_of_date: asOfIso,
    global_banners: globalBanners,
    stocks,
  };

  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(result));
  } catch {
    // Ignore storage quota issues
  }
  return result;
}

export function loadSavedStaticState(): DashboardResponse | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    return JSON.parse(raw) as DashboardResponse;
  } catch {
    return null;
  }
}

export function clearSavedStaticState(): void {
  try {
    localStorage.removeItem(STORAGE_KEY);
  } catch {
    // Ignore
  }
}
