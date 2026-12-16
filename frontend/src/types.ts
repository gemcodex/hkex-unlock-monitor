export interface PreIpoRound {
  id?: number;
  stock_code?: string;
  round_order: number;
  round_name: string;
  currency: "HKD" | "RMB" | "USD" | string;
  currency_label?: string;
  cost_orig: number | null;
  is_estimated: number;
  hkd_cost?: number | null;
  discount_to_ipo_pct?: number | null;
  paper_gain_multiple?: number | null;
  net_gain_pct?: number | null;
}

export interface TriggerAlert {
  rule_type: string;
  severity: "critical" | "danger" | "ready" | "watch" | "locked";
  title: string;
  message: string;
}

export interface TriggerEval {
  primary_badge: string;
  severity: "critical" | "danger" | "ready" | "watch" | "locked";
  alerts: TriggerAlert[];
  calendar_guardrail_active: boolean;
}

export interface AnnouncementItem {
  news_id: string;
  stock_code: string;
  date_time: string;
  title: string;
  category: string;
  file_url: string;
  matched_trigger: string;
}

export interface CarryPreview {
  position_hkd: number;
  borrow_rate_pct: number;
  holding_days: number;
  carry_cost_hkd: number;
  break_even_drop_pct: number;
  break_even_target_price_hkd: number;
}

export interface SfcThreshold {
  pct_threshold_shares: number;
  pct_threshold_hkd: number;
  cap_threshold_hkd: number;
  effective_hkd: number;
  effective_hkd_10k: number;
  effective_shares: number;
  effective_shares_10k: number;
  binding_rule: string;
  position_exceeds_threshold: boolean;
}

export interface ListedDerivative {
  code: string;
  name: string;
  kind: "認沽輪" | "熊證" | string;
}

export interface BorrowVenue {
  id?: number;
  stock_code: string;
  venue_order: number;
  venue_key: string;
  venue_name: string;
  venue_type: string;
  availability_status: string;
  available_shares: number | null;
  indicative_rate_pct: number | null;
  is_auto: number;
  notes: string;
  updated_at: string;
}

export interface BorrowSummary {
  ibkr_stocked_count: number;
  ibkr_total_val_10k_hkd: number;
  ibkr_updated_at: string;
  hkex_ds_effective_date: string;
  hkex_eligible_count: number;
  hkex_daily_short_date: string;
  hkex_daily_total_short_100m_hkd: number;
  put_warrant_stock_count: number;
}

export interface StockItem {
  stock_code: string;
  yf_ticker: string;
  hkex_stock_id: number;
  sfc_code: string;
  name_zh: string;
  tier_badge: "一線首選" | "次級觀察" | string;
  ipo_date: string;
  ipo_price_hkd: number;
  unlock_date: string;
  days_remaining: number;
  unlock_shares_100m: number;
  total_shares_100m: number;
  unlock_pct_total: number;
  float_or_h_shares_100m: number;
  float_basis_label: string;
  unlock_pct_float: number;
  baseline_price_hkd: number;
  latest_price_hkd: number;
  price_source: string;
  pct_vs_ipo: number;
  implied_unlock_mcap_100m_hkd: number;
  live_market_cap_100m_hkd: number;
  fin_period_label: string;
  fin_rev_text: string;
  fin_profit_text: string;
  val_metric_type: string;
  baseline_val_multiple: number;
  live_val_multiple: number;
  pre_ipo_note: string;
  ccass_total_pct: number | null;
  ccass_total_shares_100m: number | null;
  csdc_pct: number | null;
  baseline_csdc_pct: number | null;
  ccass_broker_note: string | null;
  ccass_daily_broker_inflow_pct: number;
  ccass_free_float_expansion_pct: number;
  ccass_total_surge_pct: number;
  sfc_short_date: string | null;
  sfc_short_shares_10k: number | null;
  sfc_short_val_100m_hkd: number | null;
  sfc_short_wow_pct: number | null;
  adt_5d_100m_hkd: number | null;
  borrow_rate_pct: number;
  full_circulation_approved: number;
  buyback_exec_detected: number;
  placing_or_cb_detected: number;
  wvr_or_placing_detected: number;
  default_position_hkd: number;
  default_holding_days: number;
  hkex_short_eligible: number;
  hkex_ds_effective_date: string;
  tick_rule_exempt: number;
  ibkr_available_shares: number;
  ibkr_available_val_10k_hkd: number;
  ibkr_fee_rate_pct: number | null;
  ibkr_rebate_rate_pct: number | null;
  ibkr_updated_at: string;
  hkex_daily_short_date: string;
  hkex_daily_short_shares: number;
  hkex_daily_short_shares_10k: number;
  hkex_daily_short_hkd: number;
  hkex_daily_short_10k_hkd: number;
  hkex_daily_short_100m_hkd: number;
  hkex_daily_total_hkd: number;
  hkex_daily_short_ratio_pct: number;
  phillip_sbl_available: number;
  listed_puts: ListedDerivative[];
  put_warrant_count: number;
  bear_cbbc_count: number;
  borrow_venues: BorrowVenue[];
  borrow_pool_tier: string;
  borrow_routing_advice: string;
  rounds: PreIpoRound[];
  paper_gain_range: {
    min_multiple: number | null;
    max_multiple: number | null;
    early_multiple: number | null;
    latest_multiple: number | null;
    range_label: string;
  };
  carry_preview: CarryPreview;
  sfc_threshold: SfcThreshold;
  announcements: AnnouncementItem[];
  trigger: TriggerEval;
}

export interface GlobalBanner {
  stock_code: string;
  name_zh: string;
  severity: string;
  message: string;
}

export interface DashboardSettings {
  fx_usd_hkd: number;
  fx_rmb_hkd: number;
  simulated_date: string;
  last_refresh_at: string;
  yahoo_source_status: string;
  sfc_source_status: string;
  hkexnews_source_status: string;
  ccass_source_status: string;
  borrow_pool_source_status: string;
}

export interface DashboardResponse {
  as_of_date: string;
  settings: DashboardSettings;
  borrow_summary: BorrowSummary;
  global_banners: GlobalBanner[];
  stocks: StockItem[];
  trigger_logs: Array<{
    id: number;
    checked_at: string;
    stock_code: string;
    trigger_status: string;
    severity: string;
    detail: string;
  }>;
}
