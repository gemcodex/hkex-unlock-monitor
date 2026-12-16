import { useEffect, useState } from "react";
import {
  Calculator,
  Edit3,
  ExternalLink,
  FileText,
  Landmark,
  Layers,
  Plus,
  Save,
  ShieldCheck,
  Trash2,
  X,
} from "lucide-react";
import type { BorrowVenue, PreIpoRound, StockItem } from "../types";

interface StockDrawerProps {
  stock: StockItem | null;
  fxUsdHkd: number;
  fxRmbHkd: number;
  onClose: () => void;
  onUpdateInputs: (
    stockCode: string,
    payload: Record<string, number>
  ) => Promise<void>;
  onSaveRounds: (stockCode: string, rounds: PreIpoRound[]) => Promise<void>;
  onUpdateVenue: (
    stockCode: string,
    venueKey: string,
    payload: Record<string, unknown>
  ) => Promise<void>;
}

export function StockDrawer({
  stock,
  fxUsdHkd,
  fxRmbHkd,
  onClose,
  onUpdateInputs,
  onSaveRounds,
  onUpdateVenue,
}: StockDrawerProps) {
  const [positionHkd, setPositionHkd] = useState<string>("10000000");
  const [borrowRate, setBorrowRate] = useState<string>("10");
  const [holdingDays, setHoldingDays] = useState<string>("20");
  const [savingInputs, setSavingInputs] = useState(false);

  const [editingRounds, setEditingRounds] = useState(false);
  const [draftRounds, setDraftRounds] = useState<PreIpoRound[]>([]);
  const [savingRounds, setSavingRounds] = useState(false);

  const [editingVenueKey, setEditingVenueKey] = useState<string | null>(null);
  const [venueStatus, setVenueStatus] = useState("");
  const [venueShares, setVenueShares] = useState("");
  const [venueRate, setVenueRate] = useState("");
  const [venueNotes, setVenueNotes] = useState("");
  const [syncVenueRate, setSyncVenueRate] = useState(true);
  const [savingVenue, setSavingVenue] = useState(false);

  useEffect(() => {
    if (!stock) return;
    setPositionHkd(String(stock.default_position_hkd));
    setBorrowRate(String(stock.borrow_rate_pct));
    setHoldingDays(String(stock.default_holding_days));
    setDraftRounds(stock.rounds.map((r) => ({ ...r })));
    setEditingRounds(false);
    setEditingVenueKey(null);
  }, [stock]);

  if (!stock) return null;

  const posNum = Math.max(0, parseFloat(positionHkd) || 0);
  const rateNum = Math.max(0, parseFloat(borrowRate) || 0);
  const daysNum = Math.max(0, parseInt(holdingDays, 10) || 0);

  // ACT/365 real-time client preview matching backend calculators.py
  const carryCostHkd = posNum * (rateNum / 100) * (daysNum / 365);
  const breakEvenDropPct = posNum > 0 ? (carryCostHkd / posNum) * 100 : 0;
  const breakEvenTargetPrice =
    stock.latest_price_hkd * Math.max(0, 1 - breakEvenDropPct / 100);
  const exceedsSfcThreshold = posNum >= stock.sfc_threshold.effective_hkd;

  const handleSaveCalculatorInputs = async () => {
    setSavingInputs(true);
    try {
      await onUpdateInputs(stock.stock_code, {
        borrow_rate_pct: rateNum,
        default_position_hkd: posNum,
        default_holding_days: Math.max(1, daysNum),
      });
    } finally {
      setSavingInputs(false);
    }
  };

  const handleToggleFullCirc = async () => {
    const nextVal = stock.full_circulation_approved === 1 ? 0 : 1;
    await onUpdateInputs(stock.stock_code, {
      full_circulation_approved: nextVal,
    });
  };

  const handleRoundChange = (
    idx: number,
    field: keyof PreIpoRound,
    val: string
  ) => {
    setDraftRounds((prev) =>
      prev.map((item, i) => {
        if (i !== idx) return item;
        if (field === "cost_orig") {
          const parsed = val.trim() === "" ? null : parseFloat(val);
          return {
            ...item,
            cost_orig: parsed !== null && Number.isNaN(parsed) ? null : parsed,
          };
        }
        return { ...item, [field]: val };
      })
    );
  };

  const handleAddRound = () => {
    setDraftRounds((prev) => [
      ...prev,
      {
        round_order: prev.length + 1,
        round_name: `補充輪次 ${prev.length + 1}`,
        currency: "RMB",
        cost_orig: null,
        is_estimated: 0,
      },
    ]);
  };

  const handleRemoveRound = (idx: number) => {
    setDraftRounds((prev) => prev.filter((_, i) => i !== idx));
  };

  const handlePersistRounds = async () => {
    setSavingRounds(true);
    try {
      await onSaveRounds(
        stock.stock_code,
        draftRounds.map((r, i) => ({
          round_order: i + 1,
          round_name: r.round_name,
          currency: r.currency,
          cost_orig: r.cost_orig,
          is_estimated: r.is_estimated,
        }))
      );
      setEditingRounds(false);
    } finally {
      setSavingRounds(false);
    }
  };

  return (
    <div
      data-testid="stock-drawer-backdrop"
      className="fixed inset-0 z-50 flex justify-end bg-black/75 backdrop-blur-sm"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        data-testid="stock-drawer"
        className="h-full w-full max-w-full overflow-y-auto overflow-x-hidden border-l border-slate-800 bg-slate-900 p-4 text-slate-100 shadow-2xl sm:max-w-2xl sm:p-6"
      >
        {/* Drawer Header */}
        <div className="flex items-start justify-between gap-3 border-b border-slate-800 pb-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-sm font-bold text-amber-400">
                {stock.stock_code}
              </span>
              <h2 className="text-xl font-bold text-white">{stock.name_zh}</h2>
              <span className="rounded-full bg-slate-800 px-2 py-0.5 text-xs text-slate-300">
                {stock.tier_badge}
              </span>
            </div>
            <p className="mt-1 text-xs text-slate-400">
              現價 {stock.latest_price_hkd.toFixed(2)} 港元 ｜ 招股價{" "}
              {stock.ipo_price_hkd.toFixed(2)} 港元 ｜ 解禁日{" "}
              {stock.unlock_date}（{stock.unlock_shares_100m.toFixed(2)} 億股）
            </p>
          </div>
          <button
            type="button"
            data-testid="close-drawer-btn"
            onClick={onClose}
            className="shrink-0 rounded-lg border border-slate-700 bg-slate-800 p-2 text-slate-300 hover:bg-slate-700 hover:text-white"
            aria-label="關閉詳情面板"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-4 space-y-5">
          {/* Section A: Trigger & CCASS Diagnostics */}
          <section className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5">
            <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-1.5 text-sm font-bold text-white">
                <ShieldCheck className="h-4 w-4 text-sky-400" />
                <span>個股專屬觸發條件與 CCASS 狀態</span>
              </div>
              {stock.stock_code === "06082.HK" && (
                <button
                  type="button"
                  data-testid="toggle-full-circ-06082"
                  onClick={handleToggleFullCirc}
                  className={`rounded-lg px-2.5 py-1 text-xs font-semibold ${
                    stock.full_circulation_approved === 1
                      ? "bg-emerald-600 text-white"
                      : "bg-red-600 text-white"
                  }`}
                >
                  {stock.full_circulation_approved === 1
                    ? "全流通狀態：已獲批（點擊切換）"
                    : "全流通狀態：未落地（點擊切換）"}
                </button>
              )}
            </div>

            <div className="space-y-2">
              {stock.trigger.alerts.map((al, idx) => (
                <div
                  key={idx}
                  className="rounded-lg border border-slate-800 bg-slate-900 p-2.5 text-xs"
                >
                  <div className="font-bold text-amber-300">{al.title}</div>
                  <div className="mt-0.5 text-slate-300 break-words">
                    {al.message}
                  </div>
                </div>
              ))}
              {stock.ccass_broker_note && (
                <p className="text-xs text-slate-400 break-words">
                  席位與流動性備註：{stock.ccass_broker_note}
                </p>
              )}
            </div>
          </section>

          {/* Section A2: Short-Selling Pool & Multi-Venue Borrow Guide */}
          <section
            data-testid="drawer-borrow-pool-section"
            className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5"
          >
            <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-1.5 text-sm font-bold text-white">
                <Landmark className="h-4 w-4 text-amber-400" />
                <span>沽空池與多渠道借貨指南（哪裡有貨借）</span>
              </div>
              <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] font-semibold text-emerald-300">
                {stock.hkex_short_eligible === 1
                  ? `指定可賣空（生效 ${stock.hkex_ds_effective_date}）`
                  : "非指定可賣空名單"}
              </span>
            </div>

            {stock.borrow_routing_advice && (
              <div className="mb-3 rounded-lg border border-amber-500/40 bg-amber-950/25 p-2.5 text-xs text-amber-100 break-words">
                <span className="font-bold text-amber-300">
                  最佳執行路線：
                </span>
                {stock.borrow_routing_advice}
              </div>
            )}

            <div className="space-y-2">
              {stock.borrow_venues.map((v: BorrowVenue) => {
                const isEditing = editingVenueKey === v.venue_key;
                const openVenueEditor = () => {
                  setEditingVenueKey(v.venue_key);
                  setVenueStatus(v.availability_status);
                  setVenueShares(
                    v.available_shares !== null ? String(v.available_shares) : ""
                  );
                  setVenueRate(
                    v.indicative_rate_pct !== null
                      ? String(v.indicative_rate_pct)
                      : ""
                  );
                  setVenueNotes(v.notes);
                  setSyncVenueRate(true);
                };

                const submitVenueEdit = async () => {
                  setSavingVenue(true);
                  try {
                    const payload: Record<string, unknown> = {
                      availability_status: venueStatus.trim() || v.availability_status,
                      notes: venueNotes.trim() || v.notes,
                      sync_to_calculator: syncVenueRate,
                    };
                    if (venueShares.trim() !== "") {
                      const sh = parseInt(venueShares, 10);
                      if (!Number.isNaN(sh) && sh >= 0) payload.available_shares = sh;
                    }
                    if (venueRate.trim() !== "") {
                      const rt = parseFloat(venueRate);
                      if (!Number.isNaN(rt) && rt >= 0) payload.indicative_rate_pct = rt;
                    }
                    await onUpdateVenue(stock.stock_code, v.venue_key, payload);
                    setEditingVenueKey(null);
                  } finally {
                    setSavingVenue(false);
                  }
                };

                return (
                  <div
                    key={v.venue_key}
                    data-testid={`venue-card-${v.venue_key}`}
                    className="rounded-lg border border-slate-800 bg-slate-900/90 p-2.5 text-xs"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="min-w-0">
                        <div className="font-bold text-white break-words">
                          {v.venue_name}
                        </div>
                        <div className="text-[10px] text-slate-400">
                          {v.venue_type} ｜ {v.updated_at}
                        </div>
                      </div>
                      <span
                        className={`shrink-0 rounded px-2 py-0.5 text-[11px] font-bold ${
                          v.availability_status.includes("有貨") ||
                          v.availability_status.includes("活躍") ||
                          v.availability_status.includes("較易") ||
                          v.availability_status.includes("免借貨")
                            ? "bg-emerald-600/25 text-emerald-300 ring-1 ring-emerald-500/40"
                            : v.availability_status.includes("碎股") ||
                              v.availability_status.includes("少量") ||
                              v.availability_status.includes("詢價")
                            ? "bg-amber-600/25 text-amber-300 ring-1 ring-amber-500/40"
                            : "bg-slate-800 text-slate-300"
                        }`}
                      >
                        {v.availability_status}
                      </span>
                    </div>

                    <div className="mt-1.5 flex flex-wrap items-center gap-3 text-[11px] text-slate-300">
                      {v.available_shares !== null && (
                        <span>
                          數量參考：{" "}
                          <strong className="text-white">
                            {v.venue_key === "LISTED_DERIVATIVES"
                              ? `${v.available_shares} 隻認沽輪`
                              : `${v.available_shares.toLocaleString("en-US")} 股`}
                          </strong>
                        </span>
                      )}
                      {v.indicative_rate_pct !== null && (
                        <span>
                          指示性年息：{" "}
                          <strong className="text-amber-300">
                            {v.indicative_rate_pct.toFixed(2)}%
                          </strong>
                        </span>
                      )}
                    </div>

                    <p className="mt-1 text-[11px] leading-relaxed text-slate-300 break-words">
                      {v.notes}
                    </p>

                    {!isEditing ? (
                      <div className="mt-2 flex flex-wrap items-center gap-2">
                        {v.indicative_rate_pct !== null &&
                          v.venue_key !== "LISTED_DERIVATIVES" && (
                            <button
                              type="button"
                              onClick={async () => {
                                const rVal = v.indicative_rate_pct!;
                                setBorrowRate(String(rVal));
                                await onUpdateInputs(stock.stock_code, {
                                  borrow_rate_pct: rVal,
                                });
                              }}
                              className="rounded bg-sky-700/80 px-2 py-1 text-[11px] font-semibold text-white hover:bg-sky-600"
                            >
                              套用 {v.indicative_rate_pct.toFixed(2)}% 至計算器
                            </button>
                          )}
                        <button
                          type="button"
                          data-testid={`edit-venue-btn-${v.venue_key}`}
                          onClick={openVenueEditor}
                          className="inline-flex items-center gap-1 rounded border border-slate-700 bg-slate-800 px-2 py-1 text-[11px] text-slate-200 hover:bg-slate-700"
                        >
                          <Edit3 className="h-3 w-3" />
                          記錄詢價
                        </button>
                      </div>
                    ) : (
                      <div className="mt-2 space-y-2 rounded border border-slate-700 bg-slate-950 p-2">
                        <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-3">
                          <input
                            type="text"
                            value={venueStatus}
                            onChange={(e) => setVenueStatus(e.target.value)}
                            placeholder="貨源狀態"
                            className="rounded border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-white"
                          />
                          <input
                            type="number"
                            min="0"
                            value={venueShares}
                            onChange={(e) => setVenueShares(e.target.value)}
                            placeholder="可借股數"
                            className="rounded border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-white"
                          />
                          <input
                            type="number"
                            step="0.1"
                            min="0"
                            data-testid={`venue-rate-input-${v.venue_key}`}
                            value={venueRate}
                            onChange={(e) => setVenueRate(e.target.value)}
                            placeholder="年息(%)"
                            className="rounded border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-white"
                          />
                        </div>
                        <input
                          type="text"
                          value={venueNotes}
                          onChange={(e) => setVenueNotes(e.target.value)}
                          placeholder="詢價備註（例：高盛 PB 回覆可鎖 5 萬股）"
                          className="w-full rounded border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-white"
                        />
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <label className="flex items-center gap-1.5 text-[11px] text-slate-300">
                            <input
                              type="checkbox"
                              checked={syncVenueRate}
                              onChange={(e) =>
                                setSyncVenueRate(e.target.checked)
                              }
                            />
                            同時更新計算器借券年息
                          </label>
                          <div className="flex gap-1.5">
                            <button
                              type="button"
                              onClick={() => setEditingVenueKey(null)}
                              className="rounded bg-slate-800 px-2 py-1 text-[11px] text-slate-300"
                            >
                              取消
                            </button>
                            <button
                              type="button"
                              data-testid={`save-venue-btn-${v.venue_key}`}
                              onClick={submitVenueEdit}
                              disabled={savingVenue}
                              className="rounded bg-emerald-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
                            >
                              {savingVenue ? "儲存中" : "儲存詢價"}
                            </button>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            {stock.listed_puts.length > 0 && (
              <div
                data-testid="listed-puts-box"
                className="mt-3 rounded-lg border border-emerald-500/30 bg-emerald-950/20 p-2.5"
              >
                <div className="mb-1.5 text-xs font-bold text-emerald-300">
                  場內免借貨做空工具（聯交所上市認沽輪／熊證）
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {stock.listed_puts.map((d) => (
                    <span
                      key={d.code}
                      className={`rounded px-2 py-0.5 text-[11px] font-semibold ${
                        d.kind === "認沽輪"
                          ? "bg-emerald-600/25 text-emerald-200 ring-1 ring-emerald-500/40"
                          : "bg-amber-600/25 text-amber-200 ring-1 ring-amber-500/40"
                      }`}
                    >
                      {d.code} {d.name}（{d.kind}）
                    </span>
                  ))}
                </div>
              </div>
            )}
          </section>

          {/* Section B: Pre-IPO Cost Ladder */}
          <section className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5">
            <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
              <div>
                <div className="flex items-center gap-1.5 text-sm font-bold text-white">
                  <Layers className="h-4 w-4 text-amber-400" />
                  <span>招股書 Pre-IPO 成本階梯</span>
                </div>
                <p className="mt-0.5 text-[11px] text-slate-400">
                  動態匯率：1 美元 = {fxUsdHkd.toFixed(2)} 港元 ｜ 1 人民幣 ={" "}
                  {fxRmbHkd.toFixed(2)} 港元
                </p>
              </div>
              {!editingRounds ? (
                <button
                  type="button"
                  data-testid="edit-rounds-btn"
                  onClick={() => setEditingRounds(true)}
                  className="rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs font-semibold text-sky-300 hover:bg-slate-700"
                >
                  編輯／輸入成本
                </button>
              ) : (
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={handleAddRound}
                    className="inline-flex items-center gap-1 rounded-lg bg-slate-800 px-2 py-1 text-xs font-semibold text-emerald-300 hover:bg-slate-700"
                  >
                    <Plus className="h-3 w-3" />
                    新增輪次
                  </button>
                  <button
                    type="button"
                    data-testid="save-rounds-btn"
                    onClick={handlePersistRounds}
                    disabled={savingRounds}
                    className="inline-flex items-center gap-1 rounded-lg bg-sky-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-sky-500 disabled:opacity-50"
                  >
                    <Save className="h-3 w-3" />
                    {savingRounds ? "儲存中" : "儲存"}
                  </button>
                </div>
              )}
            </div>

            {stock.pre_ipo_note && (
              <p className="mb-2.5 text-[11px] text-slate-300 break-words">
                {stock.pre_ipo_note}
              </p>
            )}

            {!editingRounds ? (
              <div className="w-full overflow-hidden rounded-lg border border-slate-800">
                <table className="w-full table-fixed text-xs">
                  <thead className="bg-slate-900 text-slate-400">
                    <tr>
                      <th className="w-[34%] px-2.5 py-2 text-left font-medium">
                        輪次／原幣
                      </th>
                      <th className="w-[38%] px-2 py-2 text-left font-medium">
                        港元成本／較招股
                      </th>
                      <th className="w-[28%] px-2.5 py-2 text-right font-medium">
                        現價倍數
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/80 bg-slate-950/40">
                    {stock.rounds.map((rnd, idx) => (
                      <tr key={idx}>
                        <td className="px-2.5 py-2 align-top break-words">
                          <div className="font-semibold text-white">
                            {rnd.round_name}
                          </div>
                          <div className="text-[11px] text-slate-400">
                            {rnd.cost_orig !== null
                              ? `${rnd.cost_orig.toFixed(2)} ${
                                  rnd.currency_label ?? rnd.currency
                                }`
                              : `待填（${rnd.currency_label ?? rnd.currency}）`}
                          </div>
                        </td>
                        <td className="px-2 py-2 align-top break-words">
                          <div className="font-semibold text-slate-100">
                            {rnd.hkd_cost !== null && rnd.hkd_cost !== undefined
                              ? `${rnd.hkd_cost.toFixed(2)} 港元`
                              : "待輸入"}
                          </div>
                          <div className="text-[11px] text-emerald-400">
                            {rnd.discount_to_ipo_pct !== null &&
                            rnd.discount_to_ipo_pct !== undefined
                              ? `折讓 ${rnd.discount_to_ipo_pct.toFixed(2)}%`
                              : "-"}
                          </div>
                        </td>
                        <td className="px-2.5 py-2 text-right align-top">
                          <span className="font-bold text-amber-300">
                            {rnd.paper_gain_multiple !== null &&
                            rnd.paper_gain_multiple !== undefined
                              ? `${rnd.paper_gain_multiple.toFixed(2)} 倍`
                              : "-"}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="space-y-2">
                {draftRounds.map((rnd, idx) => (
                  <div
                    key={idx}
                    className="grid grid-cols-12 items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900 p-2"
                  >
                    <input
                      type="text"
                      value={rnd.round_name}
                      onChange={(e) =>
                        handleRoundChange(idx, "round_name", e.target.value)
                      }
                      className="col-span-5 rounded border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-white"
                      placeholder="輪次名稱"
                    />
                    <select
                      value={rnd.currency}
                      onChange={(e) =>
                        handleRoundChange(idx, "currency", e.target.value)
                      }
                      className="col-span-3 rounded border border-slate-700 bg-slate-950 px-1.5 py-1 text-xs text-white"
                    >
                      <option value="RMB">人民幣</option>
                      <option value="HKD">港元</option>
                      <option value="USD">美元</option>
                    </select>
                    <input
                      type="number"
                      step="0.01"
                      value={rnd.cost_orig ?? ""}
                      onChange={(e) =>
                        handleRoundChange(idx, "cost_orig", e.target.value)
                      }
                      className="col-span-3 rounded border border-slate-700 bg-slate-950 px-2 py-1 text-right text-xs text-white"
                      placeholder="成本"
                    />
                    <button
                      type="button"
                      onClick={() => handleRemoveRound(idx)}
                      className="col-span-1 flex justify-center text-slate-400 hover:text-rose-400"
                      aria-label="刪除輪次"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Section C: Short Carry & Regulatory Calculator */}
          <section className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-1.5 text-sm font-bold text-white">
                <Calculator className="h-4 w-4 text-emerald-400" />
                <span>做空執行、借券成本與申報門檻計算器</span>
              </div>
              <button
                type="button"
                data-testid="save-calc-inputs-btn"
                onClick={handleSaveCalculatorInputs}
                disabled={savingInputs}
                className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
              >
                <Save className="h-3 w-3" />
                {savingInputs ? "儲存中" : "儲存參數並重算"}
              </button>
            </div>

            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
              <div>
                <label className="block text-[11px] text-slate-400">
                  淡倉規模（港元）
                </label>
                <input
                  type="number"
                  step="100000"
                  min="0"
                  data-testid="calc-position-input"
                  value={positionHkd}
                  onChange={(e) => setPositionHkd(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-sm font-semibold text-white focus:border-sky-400 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-[11px] text-slate-400">
                  借券年息（%）
                </label>
                <input
                  type="number"
                  step="0.5"
                  min="0"
                  data-testid="calc-borrow-input"
                  value={borrowRate}
                  onChange={(e) => setBorrowRate(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-sm font-semibold text-white focus:border-sky-400 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-[11px] text-slate-400">
                  預計持倉日數（日）
                </label>
                <input
                  type="number"
                  step="1"
                  min="1"
                  data-testid="calc-days-input"
                  value={holdingDays}
                  onChange={(e) => setHoldingDays(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-sm font-semibold text-white focus:border-sky-400 focus:outline-none"
                />
              </div>
            </div>

            <div className="mt-3 grid grid-cols-2 gap-2">
              <div className="rounded-lg bg-slate-900 p-2.5">
                <div className="text-[11px] text-slate-400">
                  借券持倉成本（ACT/365）
                </div>
                <div
                  data-testid="calc-carry-cost-output"
                  className="mt-0.5 text-sm font-bold text-amber-300"
                >
                  {carryCostHkd.toLocaleString("en-US", {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2,
                  })}{" "}
                  港元
                </div>
              </div>
              <div className="rounded-lg bg-slate-900 p-2.5">
                <div className="text-[11px] text-slate-400">
                  打和所需跌幅／目標價
                </div>
                <div
                  data-testid="calc-breakeven-output"
                  className="mt-0.5 text-sm font-bold text-emerald-300"
                >
                  -{breakEvenDropPct.toFixed(2)}%（
                  {breakEvenTargetPrice.toFixed(2)} 港元）
                </div>
              </div>
            </div>

            {/* Regulatory Reminders: HKEX Tick Rule & SFC Reporting */}
            <div className="mt-3 space-y-2 rounded-lg border border-slate-800 bg-slate-900/90 p-3 text-xs">
              <div className="font-bold text-amber-300">
                港交所賣空價規則（Tick Rule 無豁免）
              </div>
              <p className="text-slate-300 leading-relaxed">
                全部六隻解禁新股均未獲豁免賣空價規則，開倉或加倉時不可低於當時最佳賣盤價（Best
                Ask）報價沽空。
              </p>
              <div className="border-t border-slate-800 pt-2 font-bold text-sky-300">
                證監會 SFC 淡倉申報門檻（0.02% 已發行股份或 3,000 萬港元較低者）
              </div>
              <p className="text-slate-300 leading-relaxed">
                本股生效門檻：{" "}
                <span className="font-bold text-white">
                  {stock.sfc_threshold.effective_hkd_10k.toLocaleString("en-US", {
                    maximumFractionDigits: 2,
                  })}{" "}
                  萬港元
                </span>{" "}
                （約 {stock.sfc_threshold.effective_shares_10k.toFixed(2)} 萬股；
                適用規則：{stock.sfc_threshold.binding_rule}）
              </p>
              {exceedsSfcThreshold ? (
                <div className="rounded bg-rose-950/70 px-2.5 py-1.5 font-semibold text-rose-200 ring-1 ring-rose-500/50">
                  注意：目前試算淡倉規模已達或超過申報門檻，須按週五收市倉位向證監會申報。
                </div>
              ) : (
                <div className="text-[11px] text-emerald-400">
                  目前試算淡倉規模低於證監會申報門檻。
                </div>
              )}
            </div>
          </section>

          {/* Section D: Recent HKEXnews Announcements */}
          <section className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5">
            <div className="mb-2.5 flex items-center gap-1.5 text-sm font-bold text-white">
              <FileText className="h-4 w-4 text-sky-400" />
              <span>近期披露易 HKEXnews 公告（近 45 日）</span>
            </div>
            {stock.announcements.length === 0 ? (
              <p className="text-xs text-slate-400">
                暫未抓取公告紀錄，請於頂部點擊「即時刷新數據」同步披露易最新文件。
              </p>
            ) : (
              <div className="space-y-2">
                {stock.announcements.slice(0, 10).map((ann) => (
                  <div
                    key={ann.news_id}
                    className="flex items-start justify-between gap-2 rounded-lg border border-slate-800 bg-slate-900 p-2.5 text-xs"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-slate-400">
                        <span>{ann.date_time}</span>
                        {ann.matched_trigger && (
                          <span className="rounded bg-rose-600/80 px-1.5 py-0.5 text-[10px] font-bold text-white">
                            {ann.matched_trigger}
                          </span>
                        )}
                      </div>
                      <div className="mt-0.5 font-medium text-slate-100 break-words">
                        {ann.title}
                      </div>
                    </div>
                    {ann.file_url && (
                      <a
                        href={ann.file_url}
                        target="_blank"
                        rel="noreferrer"
                        className="shrink-0 rounded bg-slate-800 p-1.5 text-sky-300 hover:bg-slate-700"
                        title="開啟 PDF 原文"
                      >
                        <ExternalLink className="h-3.5 w-3.5" />
                      </a>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
