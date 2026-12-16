import { useCallback, useEffect, useState } from "react";
import {
  AlertOctagon,
  Calendar,
  Download,
  RefreshCw,
  Shield,
} from "lucide-react";
import { BorrowPoolMatrix } from "./components/BorrowPoolMatrix";
import { StockCard } from "./components/StockCard";
import { StockDrawer } from "./components/StockDrawer";
import type { DashboardResponse, PreIpoRound, StockItem } from "./types";

export default function App() {
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [selectedCode, setSelectedCode] = useState<string | null>(null);

  const [usdInput, setUsdInput] = useState("7.78");
  const [rmbInput, setRmbInput] = useState("1.09");

  const fetchDashboard = useCallback(async () => {
    try {
      const res = await fetch("/api/dashboard");
      if (!res.ok) throw new Error("無法載入監控數據");
      const json: DashboardResponse = await res.json();
      setData(json);
      setUsdInput(String(json.settings.fx_usd_hkd));
      setRmbInput(String(json.settings.fx_rmb_hkd));
      setErrorMsg(null);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "載入失敗");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboard();
  }, [fetchDashboard]);

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      const res = await fetch("/api/refresh", { method: "POST" });
      if (!res.ok) throw new Error("數據刷新失敗");
      const json: DashboardResponse = await res.json();
      setData(json);
      setErrorMsg(null);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "刷新失敗");
    } finally {
      setRefreshing(false);
    }
  };

  const handleSaveSettings = async (updates: {
    fx_usd_hkd?: number;
    fx_rmb_hkd?: number;
    simulated_date?: string;
  }) => {
    const res = await fetch("/api/settings", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(updates),
    });
    if (res.ok) {
      const json: DashboardResponse = await res.json();
      setData(json);
      setUsdInput(String(json.settings.fx_usd_hkd));
      setRmbInput(String(json.settings.fx_rmb_hkd));
    }
  };

  const handleUpdateStockInputs = async (
    stockCode: string,
    payload: Record<string, number>
  ) => {
    const res = await fetch(
      `/api/stocks/${encodeURIComponent(stockCode)}/inputs`,
      {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }
    );
    if (res.ok) {
      const json: DashboardResponse = await res.json();
      setData(json);
    }
  };

  const handleSaveRounds = async (
    stockCode: string,
    rounds: PreIpoRound[]
  ) => {
    const res = await fetch(
      `/api/stocks/${encodeURIComponent(stockCode)}/rounds`,
      {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rounds }),
      }
    );
    if (res.ok) {
      const json: DashboardResponse = await res.json();
      setData(json);
    }
  };

  const handleUpdateVenue = async (
    stockCode: string,
    venueKey: string,
    payload: Record<string, unknown>
  ) => {
    const res = await fetch(
      `/api/stocks/${encodeURIComponent(stockCode)}/venues/${encodeURIComponent(
        venueKey
      )}`,
      {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }
    );
    if (res.ok) {
      const json: DashboardResponse = await res.json();
      setData(json);
    }
  };

  const selectedStock: StockItem | null =
    data?.stocks.find((s) => s.stock_code === selectedCode) ?? null;

  return (
    <div className="min-h-screen w-full max-w-full overflow-x-hidden bg-slate-950 text-slate-100">
      {/* Top War-Room Header */}
      <header className="border-b border-slate-800 bg-slate-900/95">
        <div className="mx-auto max-w-7xl px-3 py-3.5 sm:px-6">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <Shield className="h-5 w-5 shrink-0 text-amber-400" />
                <h1 className="text-base font-bold tracking-tight text-white sm:text-xl">
                  港股六大解禁半新股深度監控系統
                </h1>
              </div>
              <p className="mt-1 text-xs text-slate-400">
                2026-12-30 至 2027-01-08 解禁窗口 ｜ 參考日：
                <span
                  data-testid="as-of-date-label"
                  className="font-semibold text-sky-300"
                >
                  {data?.as_of_date ?? "-"}
                </span>{" "}
                ｜ 最後更新：{data?.settings.last_refresh_at ?? "-"}
              </p>
            </div>

            {/* Compact Responsive Controls */}
            <div className="grid grid-cols-2 gap-2 sm:flex sm:flex-wrap sm:items-center">
              <div className="flex items-center justify-between gap-1.5 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5">
                <span className="text-[11px] text-slate-400">美元/港元</span>
                <input
                  type="number"
                  step="0.01"
                  aria-label="美元兌港元匯率"
                  value={usdInput}
                  onChange={(e) => setUsdInput(e.target.value)}
                  onBlur={() => {
                    const v = parseFloat(usdInput);
                    if (!Number.isNaN(v) && v > 0) {
                      handleSaveSettings({ fx_usd_hkd: v });
                    }
                  }}
                  className="w-14 bg-transparent text-right text-xs font-bold text-white focus:outline-none"
                />
              </div>

              <div className="flex items-center justify-between gap-1.5 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5">
                <span className="text-[11px] text-slate-400">人民幣/港元</span>
                <input
                  type="number"
                  step="0.01"
                  aria-label="人民幣兌港元匯率"
                  value={rmbInput}
                  onChange={(e) => setRmbInput(e.target.value)}
                  onBlur={() => {
                    const v = parseFloat(rmbInput);
                    if (!Number.isNaN(v) && v > 0) {
                      handleSaveSettings({ fx_rmb_hkd: v });
                    }
                  }}
                  className="w-14 bg-transparent text-right text-xs font-bold text-white focus:outline-none"
                />
              </div>

              <button
                type="button"
                data-testid="toggle-guardrail-preview-btn"
                onClick={() =>
                  handleSaveSettings({
                    simulated_date:
                      data?.settings.simulated_date === "2027-01-06"
                        ? ""
                        : "2027-01-06",
                  })
                }
                className={`inline-flex items-center justify-center gap-1.5 rounded-lg border px-2.5 py-2 text-xs font-semibold transition ${
                  data?.settings.simulated_date === "2027-01-06"
                    ? "border-red-500 bg-red-600 text-white"
                    : "border-slate-700 bg-slate-800 text-slate-200 hover:bg-slate-700"
                }`}
              >
                <Calendar className="h-3.5 w-3.5 shrink-0" />
                <span className="truncate">
                  {data?.settings.simulated_date === "2027-01-06"
                    ? "恢復實時日期"
                    : "預覽 01-06 護欄"}
                </span>
              </button>

              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  data-testid="refresh-btn"
                  onClick={handleRefresh}
                  disabled={refreshing}
                  className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg bg-sky-600 px-2.5 py-2 text-xs font-semibold text-white hover:bg-sky-500 disabled:opacity-50"
                >
                  <RefreshCw
                    className={`h-3.5 w-3.5 shrink-0 ${
                      refreshing ? "animate-spin" : ""
                    }`}
                  />
                  <span>{refreshing ? "刷新中" : "即時刷新"}</span>
                </button>

                <a
                  href="/api/export/excel"
                  data-testid="export-excel-link"
                  className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg bg-emerald-600 px-2.5 py-2 text-xs font-semibold text-white hover:bg-emerald-500"
                >
                  <Download className="h-3.5 w-3.5 shrink-0" />
                  <span>匯出 Excel</span>
                </a>
              </div>
            </div>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-4 px-3 py-4 sm:px-6">
        {/* Global Calendar Guardrail Banner (2027-01-06 to 2027-01-08) */}
        {data?.global_banners && data.global_banners.length > 0 && (
          <div className="space-y-2" data-testid="global-guardrail-banners">
            {data.global_banners.map((b, i) => (
              <div
                key={i}
                className="flex items-start gap-2.5 rounded-xl border border-red-500 bg-red-950/80 p-3.5 text-red-100 shadow-lg"
              >
                <AlertOctagon className="mt-0.5 h-5 w-5 shrink-0 text-red-400" />
                <div className="text-xs font-bold leading-relaxed sm:text-sm break-words">
                  {b.message}
                </div>
              </div>
            ))}
          </div>
        )}

        {errorMsg && (
          <div className="rounded-xl border border-rose-500/60 bg-rose-950/60 p-3 text-xs text-rose-200">
            {errorMsg}
          </div>
        )}

        {/* Source Status Strip */}
        {data && (
          <div className="grid grid-cols-1 gap-2 rounded-xl border border-slate-800 bg-slate-900/60 p-3 text-[11px] text-slate-300 sm:grid-cols-2 lg:grid-cols-5">
            <div className="break-words">
              <span className="font-semibold text-slate-400">行情報價：</span>
              {data.settings.yahoo_source_status}
            </div>
            <div className="break-words">
              <span className="font-semibold text-slate-400">SFC 淡倉：</span>
              {data.settings.sfc_source_status}
            </div>
            <div className="break-words">
              <span className="font-semibold text-slate-400">披露易：</span>
              {data.settings.hkexnews_source_status}
            </div>
            <div className="break-words">
              <span className="font-semibold text-slate-400">CCASS：</span>
              {data.settings.ccass_source_status}
            </div>
            <div className="break-words">
              <span className="font-semibold text-slate-400">沽空借貨池：</span>
              {data.settings.borrow_pool_source_status}
            </div>
          </div>
        )}

        {/* Borrow Pool & Where-to-Borrow Radar */}
        {data && data.stocks.length > 0 && (
          <BorrowPoolMatrix
            stocks={data.stocks}
            summary={data.borrow_summary}
            onSelectStock={(code) => setSelectedCode(code)}
          />
        )}

        {/* Main 6-Stock Grid */}
        {loading ? (
          <div className="py-16 text-center text-sm text-slate-400">
            正在載入六大解禁股份數據...
          </div>
        ) : (
          <section className="grid grid-cols-1 gap-4 lg:grid-cols-2 xl:grid-cols-3">
            {data?.stocks.map((stock) => (
              <StockCard
                key={stock.stock_code}
                stock={stock}
                onOpenDrawer={(s) => setSelectedCode(s.stock_code)}
                onUpdateInputs={handleUpdateStockInputs}
              />
            ))}
          </section>
        )}
      </main>

      <StockDrawer
        stock={selectedStock}
        fxUsdHkd={data?.settings.fx_usd_hkd ?? 7.78}
        fxRmbHkd={data?.settings.fx_rmb_hkd ?? 1.09}
        onClose={() => setSelectedCode(null)}
        onUpdateInputs={handleUpdateStockInputs}
        onSaveRounds={handleSaveRounds}
        onUpdateVenue={handleUpdateVenue}
      />
    </div>
  );
}
