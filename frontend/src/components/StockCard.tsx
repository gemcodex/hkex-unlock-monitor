import { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Lock,
  ShieldAlert,
  TrendingDown,
} from "lucide-react";
import type { StockItem } from "../types";

interface StockCardProps {
  stock: StockItem;
  onOpenDrawer: (stock: StockItem) => void;
  onUpdateInputs: (
    stockCode: string,
    payload: Record<string, number>
  ) => Promise<void>;
}

function getTriggerStyle(severity: string) {
  switch (severity) {
    case "critical":
      return {
        box: "border-rose-500/70 bg-rose-950/50 text-rose-100",
        pill: "bg-rose-600 text-white",
        Icon: ShieldAlert,
      };
    case "danger":
      return {
        box: "border-red-500/70 bg-red-950/50 text-red-100",
        pill: "bg-red-600 text-white",
        Icon: AlertTriangle,
      };
    case "ready":
      return {
        box: "border-emerald-500/60 bg-emerald-950/40 text-emerald-100",
        pill: "bg-emerald-600 text-white",
        Icon: CheckCircle2,
      };
    case "locked":
      return {
        box: "border-slate-600 bg-slate-800/80 text-slate-200",
        pill: "bg-slate-600 text-slate-100",
        Icon: Lock,
      };
    default:
      return {
        box: "border-sky-500/40 bg-sky-950/30 text-sky-100",
        pill: "bg-sky-700 text-white",
        Icon: TrendingDown,
      };
  }
}

export function StockCard({
  stock,
  onOpenDrawer,
  onUpdateInputs,
}: StockCardProps) {
  const [quickBorrow, setQuickBorrow] = useState<string>(
    String(stock.borrow_rate_pct)
  );
  const [savingBorrow, setSavingBorrow] = useState(false);

  useEffect(() => {
    setQuickBorrow(String(stock.borrow_rate_pct));
  }, [stock.borrow_rate_pct]);

  const trigStyle = getTriggerStyle(stock.trigger.severity);
  const TriggerIcon = trigStyle.Icon;
  const isFirstTier = stock.tier_badge === "一線首選";
  const pctVsIpoSign = stock.pct_vs_ipo >= 0 ? "+" : "";
  const wowSign = (stock.sfc_short_wow_pct ?? 0) >= 0 ? "+" : "";

  const handleSaveBorrow = async () => {
    const val = parseFloat(quickBorrow);
    if (Number.isNaN(val) || val < 0) return;
    setSavingBorrow(true);
    try {
      await onUpdateInputs(stock.stock_code, { borrow_rate_pct: val });
    } finally {
      setSavingBorrow(false);
    }
  };

  return (
    <article
      data-testid={`stock-card-${stock.stock_code}`}
      className="flex w-full min-w-0 flex-col justify-between rounded-xl border border-slate-800 bg-slate-900/90 p-3.5 shadow-lg sm:p-4"
    >
      <div className="space-y-3 min-w-0">
        {/* Card Header */}
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-sm font-bold text-amber-400">
                {stock.stock_code}
              </span>
              <h2 className="text-lg font-bold tracking-tight text-white">
                {stock.name_zh}
              </h2>
            </div>
            <p className="mt-0.5 text-xs text-slate-400">
              上市日 {stock.ipo_date}（招股價 {stock.ipo_price_hkd.toFixed(2)}{" "}
              港元）
            </p>
          </div>
          <span
            className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-semibold ${
              isFirstTier
                ? "bg-emerald-500/20 text-emerald-300 ring-1 ring-emerald-500/50"
                : "bg-slate-700/70 text-slate-300 ring-1 ring-slate-600"
            }`}
          >
            {stock.tier_badge}
          </span>
        </div>

        {/* Trigger Status Pill */}
        <div
          className={`flex items-start gap-2 rounded-lg border p-2.5 text-xs ${trigStyle.box}`}
        >
          <TriggerIcon className="mt-0.5 h-4 w-4 shrink-0" />
          <div className="min-w-0 flex-1 space-y-1">
            <div
              data-testid={`trigger-badge-${stock.stock_code}`}
              className="font-bold leading-snug break-words"
            >
              {stock.trigger.primary_badge}
            </div>
            {stock.trigger.alerts[0] && (
              <p className="text-[11px] leading-relaxed opacity-90 break-words">
                {stock.trigger.alerts[0].message}
              </p>
            )}
          </div>
        </div>

        {/* Compact 2-Col Metrics Grid (Mobile 390px Safe) */}
        <div className="grid grid-cols-2 gap-2">
          <div className="min-w-0 rounded-lg bg-slate-950/70 p-2.5">
            <div className="text-[11px] text-slate-400">解禁日期與倒數</div>
            <div className="mt-0.5 text-sm font-bold text-white">
              {stock.unlock_date}
            </div>
            <div
              className={`mt-0.5 text-xs font-semibold ${
                stock.days_remaining <= 15 ? "text-amber-400" : "text-sky-300"
              }`}
            >
              {stock.days_remaining >= 0
                ? `倒數 ${stock.days_remaining} 日`
                : `已解禁 ${Math.abs(stock.days_remaining)} 日`}
            </div>
          </div>

          <div className="min-w-0 rounded-lg bg-slate-950/70 p-2.5">
            <div className="text-[11px] text-slate-400">最新股價／較招股</div>
            <div className="mt-0.5 text-sm font-bold text-white">
              {stock.latest_price_hkd.toFixed(2)} 港元
            </div>
            <div
              className={`mt-0.5 text-xs font-semibold ${
                stock.pct_vs_ipo >= 0 ? "text-rose-400" : "text-emerald-400"
              }`}
            >
              {pctVsIpoSign}
              {stock.pct_vs_ipo.toFixed(2)}%
            </div>
          </div>

          <div className="min-w-0 rounded-lg bg-slate-950/70 p-2.5">
            <div className="text-[11px] text-slate-400">解禁股數／籌碼衝擊</div>
            <div className="mt-0.5 text-sm font-bold text-white">
              {stock.unlock_shares_100m.toFixed(2)} 億股
            </div>
            <div className="mt-0.5 text-[11px] text-slate-300 break-words">
              總股本 {stock.unlock_pct_total.toFixed(2)}% ｜ {stock.float_basis_label}{" "}
              {stock.unlock_pct_float.toFixed(1)}%
            </div>
          </div>

          <div className="min-w-0 rounded-lg bg-slate-950/70 p-2.5">
            <div className="text-[11px] text-slate-400">隱含解禁／總市值</div>
            <div className="mt-0.5 text-sm font-bold text-amber-300">
              {stock.implied_unlock_mcap_100m_hkd.toFixed(2)} 億港元
            </div>
            <div className="mt-0.5 text-[11px] text-slate-300">
              總市值 {stock.live_market_cap_100m_hkd.toFixed(2)} 億港元
            </div>
          </div>

          <div className="min-w-0 rounded-lg bg-slate-950/70 p-2.5">
            <div className="text-[11px] text-slate-400">
              {stock.fin_period_label} 營收與盈虧
            </div>
            <div className="mt-0.5 text-xs font-semibold text-white break-words">
              {stock.fin_rev_text}
            </div>
            <div className="mt-0.5 text-[11px] text-slate-300 break-words">
              {stock.fin_profit_text}
            </div>
          </div>

          <div className="min-w-0 rounded-lg bg-slate-950/70 p-2.5">
            <div className="text-[11px] text-slate-400">
              {stock.val_metric_type}／Pre-IPO倍數
            </div>
            <div className="mt-0.5 text-sm font-bold text-white">
              {stock.live_val_multiple.toFixed(1)} 倍
            </div>
            <div className="mt-0.5 text-[11px] text-amber-300 break-words">
              {stock.paper_gain_range.range_label}
            </div>
          </div>

          <div className="min-w-0 rounded-lg bg-slate-950/70 p-2.5">
            <div className="text-[11px] text-slate-400">
              SFC 淡倉（{stock.sfc_short_date ?? "-"}）
            </div>
            <div className="mt-0.5 text-xs font-bold text-white">
              {(stock.sfc_short_val_100m_hkd ?? 0).toFixed(2)} 億港元
            </div>
            <div className="mt-0.5 text-[11px] text-slate-300">
              {(stock.sfc_short_shares_10k ?? 0).toFixed(2)} 萬股（按週{" "}
              {wowSign}
              {(stock.sfc_short_wow_pct ?? 0).toFixed(1)}%）
            </div>
          </div>

          <div className="min-w-0 rounded-lg bg-slate-950/70 p-2.5">
            <div className="text-[11px] text-slate-400">5日均成交／CCASS</div>
            <div className="mt-0.5 text-xs font-bold text-white">
              ADT {(stock.adt_5d_100m_hkd ?? 0).toFixed(2)} 億港元
            </div>
            <div className="mt-0.5 text-[11px] text-slate-300 break-words">
              {stock.ccass_total_pct !== null
                ? `CCASS ${stock.ccass_total_pct.toFixed(2)}%`
                : "CCASS 持續監察"}
              {stock.csdc_pct !== null
                ? ` ｜ 中登 ${stock.csdc_pct.toFixed(2)}%`
                : ""}
            </div>
          </div>

          <div className="min-w-0 rounded-lg border border-slate-800/80 bg-slate-950/90 p-2.5">
            <div className="text-[11px] text-slate-400">IBKR 實時可借池</div>
            <div
              className={`mt-0.5 text-xs font-bold ${
                stock.ibkr_available_shares >= 10000
                  ? "text-emerald-300"
                  : stock.ibkr_available_shares > 0
                  ? "text-amber-300"
                  : "text-slate-400"
              }`}
            >
              {stock.ibkr_available_shares >= 10000
                ? `${(stock.ibkr_available_shares / 10000).toFixed(2)} 萬股`
                : `${stock.ibkr_available_shares.toLocaleString("en-US")} 股`}
              {stock.ibkr_available_shares > 0
                ? `（${stock.ibkr_available_val_10k_hkd.toFixed(1)} 萬）`
                : ""}
            </div>
            <div className="mt-0.5 text-[11px] text-slate-300">
              {stock.ibkr_fee_rate_pct !== null
                ? `實時年息 ${stock.ibkr_fee_rate_pct.toFixed(2)}%`
                : "自助池缺貨（需 PB 詢價）"}
            </div>
          </div>

          <div className="min-w-0 rounded-lg border border-slate-800/80 bg-slate-950/90 p-2.5">
            <div className="text-[11px] text-slate-400">
              港交所單日賣空／認沽輪
            </div>
            <div className="mt-0.5 text-xs font-bold text-white">
              {stock.hkex_daily_short_10k_hkd >= 10000
                ? `${stock.hkex_daily_short_100m_hkd.toFixed(2)} 億港元`
                : `${stock.hkex_daily_short_10k_hkd.toFixed(1)} 萬港元`}
              （{stock.hkex_daily_short_ratio_pct.toFixed(2)}%）
            </div>
            <div className="mt-0.5 text-[11px]">
              {stock.put_warrant_count > 0 ? (
                <span className="font-semibold text-emerald-300">
                  場內 {stock.put_warrant_count} 隻認沽輪免借貨
                </span>
              ) : (
                <span className="text-slate-400">純現貨借券（無認沽輪）</span>
              )}
            </div>
          </div>
        </div>

        {/* Inline Borrow Rate Gate Control for 06651.HK */}
        {stock.stock_code === "06651.HK" && (
          <div className="rounded-lg border border-amber-500/30 bg-amber-950/20 p-2.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <label
                htmlFor="quick-borrow-06651"
                className="text-xs font-semibold text-amber-200"
              >
                實時借券年息 (%)（≤20% 解鎖）
              </label>
              <div className="flex items-center gap-1.5">
                <input
                  id="quick-borrow-06651"
                  data-testid="quick-borrow-input-06651"
                  type="number"
                  step="0.5"
                  min="0"
                  value={quickBorrow}
                  onChange={(e) => setQuickBorrow(e.target.value)}
                  className="w-20 rounded border border-slate-700 bg-slate-950 px-2 py-1 text-right text-xs font-bold text-white focus:border-amber-400 focus:outline-none"
                />
                <button
                  type="button"
                  data-testid="quick-borrow-save-06651"
                  onClick={handleSaveBorrow}
                  disabled={savingBorrow}
                  className="rounded bg-amber-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-amber-500 disabled:opacity-50"
                >
                  {savingBorrow ? "更新中" : "套用"}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Action Footer */}
      <button
        type="button"
        data-testid={`open-drawer-${stock.stock_code}`}
        onClick={() => onOpenDrawer(stock)}
        className="mt-3 flex w-full items-center justify-center gap-1.5 rounded-lg bg-slate-800 px-3 py-2.5 text-xs font-semibold text-sky-300 transition hover:bg-slate-700 hover:text-white"
      >
        <span>招股成本階梯與做空計算器</span>
        <ArrowRight className="h-3.5 w-3.5" />
      </button>
    </article>
  );
}
