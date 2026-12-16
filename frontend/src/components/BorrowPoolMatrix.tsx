import { Landmark } from "lucide-react";
import type { BorrowSummary, StockItem } from "../types";

interface BorrowPoolMatrixProps {
  stocks: StockItem[];
  summary: BorrowSummary;
  onSelectStock: (stockCode: string) => void;
}

function getTierBadgeStyle(tier: string) {
  if (tier.includes("充裕")) {
    return "bg-emerald-500/20 text-emerald-300 ring-1 ring-emerald-500/40";
  }
  if (tier.includes("PB")) {
    return "bg-sky-500/20 text-sky-300 ring-1 ring-sky-500/40";
  }
  if (tier.includes("緊絀")) {
    return "bg-amber-500/20 text-amber-300 ring-1 ring-amber-500/40";
  }
  return "bg-rose-500/20 text-rose-300 ring-1 ring-rose-500/40";
}

function formatSharesCompact(shares: number): string {
  if (shares >= 10000) {
    return `${(shares / 10000).toFixed(2)} 萬股`;
  }
  return `${shares.toLocaleString("en-US")} 股`;
}

function formatTurnoverCompact(hkd10k: number): string {
  if (hkd10k >= 10000) {
    return `${(hkd10k / 10000).toFixed(2)} 億港元`;
  }
  return `${hkd10k.toFixed(1)} 萬港元`;
}

export function BorrowPoolMatrix({
  stocks,
  summary,
  onSelectStock,
}: BorrowPoolMatrixProps) {
  return (
    <section
      data-testid="borrow-pool-matrix"
      className="w-full min-w-0 rounded-xl border border-slate-800 bg-slate-900/90 p-3.5 shadow-lg sm:p-4"
    >
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <Landmark className="h-4 w-4 shrink-0 text-amber-400" />
            <h2 className="text-sm font-bold text-white sm:text-base">
              沽空池與借貨渠道即時雷達（哪裡有貨借）
            </h2>
          </div>
          <p className="mt-0.5 text-[11px] text-slate-400 break-words">
            IBKR 實時同步：{summary.ibkr_updated_at || "-"} ｜ 港交所賣空日報：
            {summary.hkex_daily_short_date || "-"} ｜ 點擊行項目即開五渠道詢價明細
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5 text-[11px]">
          <span className="rounded-md bg-slate-800 px-2 py-1 text-slate-200">
            指定賣空資格{" "}
            <strong className="text-emerald-300">
              {summary.hkex_eligible_count}/6
            </strong>
          </span>
          <span className="rounded-md bg-slate-800 px-2 py-1 text-slate-200">
            IBKR 可借{" "}
            <strong className="text-amber-300">
              {summary.ibkr_stocked_count}/6 隻（
              {summary.ibkr_total_val_10k_hkd.toLocaleString("en-US", {
                maximumFractionDigits: 0,
              })}{" "}
              萬港元）
            </strong>
          </span>
          <span className="rounded-md bg-slate-800 px-2 py-1 text-slate-200">
            港交所單日沽空{" "}
            <strong className="text-sky-300">
              {summary.hkex_daily_total_short_100m_hkd.toFixed(2)} 億港元
            </strong>
          </span>
        </div>
      </div>

      {/* Compact 3-Column Mobile-Safe Table (Zero Overflow at 390px) */}
      <div className="mt-3 w-full overflow-hidden rounded-lg border border-slate-800">
        <table className="w-full table-fixed text-xs">
          <thead className="bg-slate-950/90 text-[11px] text-slate-400">
            <tr>
              <th className="w-[30%] px-2 py-2 text-left font-medium">
                股份／狀態
              </th>
              <th className="w-[33%] px-2 py-2 text-left font-medium">
                IBKR 實時池／年息
              </th>
              <th className="w-[37%] px-2 py-2 text-left font-medium">
                機構沽空／借貨渠道
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/80 bg-slate-950/40">
            {stocks.map((st) => {
              const hasIbkr = st.ibkr_available_shares > 0;
              return (
                <tr
                  key={st.stock_code}
                  data-testid={`borrow-row-${st.stock_code}`}
                  onClick={() => onSelectStock(st.stock_code)}
                  className="cursor-pointer transition hover:bg-slate-800/50"
                >
                  <td className="px-2 py-2 align-top break-words">
                    <div className="font-mono text-[11px] font-bold text-amber-400">
                      {st.stock_code}
                    </div>
                    <div className="font-semibold text-white">{st.name_zh}</div>
                    <span
                      className={`mt-1 inline-block rounded px-1.5 py-0.5 text-[10px] font-semibold leading-tight ${getTierBadgeStyle(
                        st.borrow_pool_tier
                      )}`}
                    >
                      {st.borrow_pool_tier}
                    </span>
                  </td>

                  <td className="px-2 py-2 align-top break-words">
                    {hasIbkr ? (
                      <>
                        <div className="font-bold text-emerald-300">
                          {formatSharesCompact(st.ibkr_available_shares)}
                        </div>
                        <div className="text-[11px] text-slate-300">
                          約 {st.ibkr_available_val_10k_hkd.toFixed(1)} 萬港元
                        </div>
                        <div className="text-[11px] font-semibold text-amber-300">
                          年息{" "}
                          {st.ibkr_fee_rate_pct !== null
                            ? `${st.ibkr_fee_rate_pct.toFixed(2)}%`
                            : "-"}
                        </div>
                      </>
                    ) : (
                      <>
                        <div className="font-semibold text-slate-400">
                          0 股（自助池缺貨）
                        </div>
                        <div className="text-[11px] text-slate-500">
                          市場參考息 {st.borrow_rate_pct.toFixed(1)}%
                        </div>
                      </>
                    )}
                  </td>

                  <td className="px-2 py-2 align-top break-words">
                    <div className="font-semibold text-white">
                      {formatTurnoverCompact(st.hkex_daily_short_10k_hkd)}（
                      {st.hkex_daily_short_ratio_pct.toFixed(2)}%）
                    </div>
                    <div className="mt-0.5 text-[11px] text-slate-300">
                      {st.hkex_daily_short_10k_hkd >= 5000
                        ? "外資 PB 櫃檯活躍"
                        : st.hkex_daily_short_10k_hkd >= 300
                        ? "PB／商行零星貨源"
                        : "中登鎖倉／全市場緊絀"}
                    </div>
                    {st.put_warrant_count > 0 ? (
                      <div className="mt-1 inline-block rounded bg-emerald-600/25 px-1.5 py-0.5 text-[10px] font-bold text-emerald-300 ring-1 ring-emerald-500/40">
                        免借貨：{st.put_warrant_count} 隻認沽輪
                      </div>
                    ) : (
                      <div className="mt-0.5 text-[10px] text-slate-500">
                        無場內認沽輪
                      </div>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
