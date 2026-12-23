"use client";

import React, { useState, useEffect } from "react";
import {
  ShoppingBag,
  Upload,
  Users,
  Package,
  TrendingUp,
  History,
  DollarSign,
  Layers,
  UserCheck,
  Calendar,
  AlertCircle,
  Plus,
  BarChart3,
} from "lucide-react";
import { PageContainer } from "@/components/layout/PageContainer";
import { PageHeader } from "@/components/common/PageHeader";
import { MetricCard } from "@/components/common/MetricCard";
import { Button } from "@/components/ui/button";
import { LoadingSkeleton } from "@/components/common/LoadingSkeleton";
import { EmptyState } from "@/components/common/EmptyState";
import { useLanguage } from "@/context/language-context";
import {
  salesService,
  type SalesSummaryResponse,
  type CustomerInsightsResponse,
  type ProductInsightsResponse,
  type SalesTimeSeriesResponse,
  type SalesUploadListItem,
} from "@/services/sales-service";

import { SalesUploadWizard } from "./SalesUploadWizard";
import { CustomerInsightsTab } from "./CustomerInsightsTab";
import { ProductInsightsTab } from "./ProductInsightsTab";
import { SalesTrendsTab } from "./SalesTrendsTab";
import { UploadHistoryTab } from "./UploadHistoryTab";
import { DemandForecastTab } from "./DemandForecastTab";

type ActiveTab = "overview" | "customers" | "products" | "trends" | "forecasting" | "history";

export function SalesView() {
  const { dictionary: t } = useLanguage();
  const [activeTab, setActiveTab] = useState<ActiveTab>("overview");
  const [showWizard, setShowWizard] = useState(false);
  const [loading, setLoading] = useState(true);

  const [summary, setSummary] = useState<SalesSummaryResponse | null>(null);
  const [customerInsights, setCustomerInsights] = useState<CustomerInsightsResponse | null>(null);
  const [productInsights, setProductInsights] = useState<ProductInsightsResponse | null>(null);
  const [timeSeries, setTimeSeries] = useState<SalesTimeSeriesResponse | null>(null);
  const [uploads, setUploads] = useState<SalesUploadListItem[]>([]);
  const [custStartDate, setCustStartDate] = useState("");
  const [custEndDate, setCustEndDate] = useState("");
  const [custFilterLoading, setCustFilterLoading] = useState(false);
  const scopeEpochRef = React.useRef(0);

  const loadData = async () => {
    const reqEpoch = scopeEpochRef.current;
    setLoading(true);
    try {
      const [sum, cust, prod, ts, upl] = await Promise.all([
        salesService.getSummary().catch(() => null),
        salesService.getCustomerInsights().catch(() => null),
        salesService.getProductInsights().catch(() => null),
        salesService.getTimeSeries("monthly").catch(() => null),
        salesService.listUploads().catch(() => []),
      ]);
      if (reqEpoch !== scopeEpochRef.current) return;

      setSummary(sum);
      setCustomerInsights(cust);
      setCustStartDate("");
      setCustEndDate("");
      setProductInsights(prod);
      setTimeSeries(ts);
      setUploads(upl || []);
    } catch (err) {
      if (reqEpoch !== scopeEpochRef.current) return;
      console.error("Failed to load sales data:", err);
    } finally {
      if (reqEpoch === scopeEpochRef.current) {
        setLoading(false);
      }
    }
  };

  const applyCustomerDateFilter = async (nextStart: string, nextEnd: string) => {
    const reqEpoch = scopeEpochRef.current;
    setCustStartDate(nextStart);
    setCustEndDate(nextEnd);
    setCustFilterLoading(true);
    try {
      const cust = await salesService.getCustomerInsights({
        startDate: nextStart || undefined,
        endDate: nextEnd || undefined,
      });
      if (reqEpoch !== scopeEpochRef.current) return;
      setCustomerInsights(cust);
    } catch (err) {
      if (reqEpoch !== scopeEpochRef.current) return;
      console.error("Failed to filter customer insights:", err);
    } finally {
      if (reqEpoch === scopeEpochRef.current) {
        setCustFilterLoading(false);
      }
    }
  };

  useEffect(() => {
    void loadData();
    const onBusinessChanged = () => {
      scopeEpochRef.current += 1;
      setSummary(null);
      setCustomerInsights(null);
      setProductInsights(null);
      setTimeSeries(null);
      setUploads([]);
      void loadData();
    };
    window.addEventListener("ursbiz:business-changed", onBusinessChanged);
    return () => window.removeEventListener("ursbiz:business-changed", onBusinessChanged);
  }, []);

  const handleUploadSuccess = () => {
    setShowWizard(false);
    loadData();
  };

  return (
    <PageContainer>
      <PageHeader
        title="Sales Intelligence & Customer Demand"
        description="Upload historical MSME sales records to uncover customer behavior, product velocity, and validated revenue patterns."
        actions={
          <Button
            onClick={() => setShowWizard(true)}
            className="bg-neon-cyan text-xs font-semibold text-black hover:bg-neon-cyan/90 shadow-[0_0_15px_rgba(6,182,212,0.3)]"
          >
            <Upload className="mr-2 h-4 w-4" /> Upload Sales Data
          </Button>
        }
      />

      {/* Upload Wizard Modal */}
      {showWizard && (
        <div className="mb-8">
          <SalesUploadWizard
            onSuccess={handleUploadSuccess}
            onCancel={() => setShowWizard(false)}
          />
        </div>
      )}

      {loading ? (
        <div className="space-y-6">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
            <LoadingSkeleton variant="metric" />
            <LoadingSkeleton variant="metric" />
            <LoadingSkeleton variant="metric" />
            <LoadingSkeleton variant="metric" />
          </div>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <LoadingSkeleton variant="card" />
            <LoadingSkeleton variant="card" />
          </div>
        </div>
      ) : !summary || !summary.has_sales_data ? (
        <div className="rounded-xl border border-dark-border bg-dark-card p-12 text-center">
          <ShoppingBag className="mx-auto h-16 w-16 text-neon-cyan/60 animate-pulse" />
          <h3 className="mt-4 text-lg font-bold text-dark-text-primary">
            No Historical Sales Data Uploaded Yet
          </h3>
          <p className="mx-auto mt-2 max-w-md text-xs text-dark-text-muted">
            Upload your historical invoices, transaction CSVs, or Excel billing ledgers.
            UrsBiz will map columns, validate data quality, and compute authentic customer and product metrics.
          </p>
          <div className="mt-6 flex justify-center">
            <Button
              onClick={() => setShowWizard(true)}
              className="bg-neon-cyan text-xs font-semibold text-black hover:bg-neon-cyan/90"
            >
              <Plus className="mr-1.5 h-4 w-4" /> Ingest Your First Sales File
            </Button>
          </div>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Navigation Sub-Tabs */}
          <div className="flex border-b border-dark-border space-x-2 overflow-x-auto text-xs">
            <button
              onClick={() => setActiveTab("overview")}
              className={`flex items-center gap-1.5 border-b-2 px-4 py-2.5 font-medium transition-colors ${
                activeTab === "overview"
                  ? "border-neon-cyan text-neon-cyan"
                  : "border-transparent text-dark-text-muted hover:text-dark-text-primary"
              }`}
            >
              <ShoppingBag className="h-4 w-4" /> Overview
            </button>
            <button
              onClick={() => setActiveTab("customers")}
              className={`flex items-center gap-1.5 border-b-2 px-4 py-2.5 font-medium transition-colors ${
                activeTab === "customers"
                  ? "border-neon-cyan text-neon-cyan"
                  : "border-transparent text-dark-text-muted hover:text-dark-text-primary"
              }`}
            >
              <Users className="h-4 w-4" /> Customer Intelligence
            </button>
            <button
              onClick={() => setActiveTab("products")}
              className={`flex items-center gap-1.5 border-b-2 px-4 py-2.5 font-medium transition-colors ${
                activeTab === "products"
                  ? "border-neon-cyan text-neon-cyan"
                  : "border-transparent text-dark-text-muted hover:text-dark-text-primary"
              }`}
            >
              <Package className="h-4 w-4" /> Product Insights
            </button>
            <button
              onClick={() => setActiveTab("trends")}
              className={`flex items-center gap-1.5 border-b-2 px-4 py-2.5 font-medium transition-colors ${
                activeTab === "trends"
                  ? "border-neon-cyan text-neon-cyan"
                  : "border-transparent text-dark-text-muted hover:text-dark-text-primary"
              }`}
            >
              <TrendingUp className="h-4 w-4" /> Sales Trends
            </button>
            <button
              onClick={() => setActiveTab("forecasting")}
              className={`flex items-center gap-1.5 border-b-2 px-4 py-2.5 font-medium transition-colors ${
                activeTab === "forecasting"
                  ? "border-neon-cyan text-neon-cyan"
                  : "border-transparent text-dark-text-muted hover:text-dark-text-primary"
              }`}
            >
              <BarChart3 className="h-4 w-4" /> Demand Forecasting
            </button>
            <button
              onClick={() => setActiveTab("history")}
              className={`flex items-center gap-1.5 border-b-2 px-4 py-2.5 font-medium transition-colors ${
                activeTab === "history"
                  ? "border-neon-cyan text-neon-cyan"
                  : "border-transparent text-dark-text-muted hover:text-dark-text-primary"
              }`}
            >
              <History className="h-4 w-4" /> Ingestion History ({uploads.length})
            </button>
          </div>

          {/* TAB 1: Overview */}
          {activeTab === "overview" && (
            <div className="space-y-6">
              {Boolean((summary.duplicate_transactions_excluded ?? 0) > 0) && (
                <div className="rounded-xl border border-neon-cyan/30 bg-neon-cyan/5 p-4 flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2.5 text-dark-text-primary">
                    <span className="flex h-2 w-2 rounded-full bg-neon-cyan animate-ping" />
                    <span>
                      <strong className="text-neon-cyan">{summary.duplicate_transactions_excluded} duplicate transaction{(summary.duplicate_transactions_excluded ?? 0) > 1 ? "s" : ""}</strong> excluded from analytics to prevent revenue and volume inflation.
                    </span>
                  </div>
                  <span className="rounded bg-neon-cyan/20 px-2 py-0.5 text-[10px] font-mono text-neon-cyan uppercase">
                    Audit Protected
                  </span>
                </div>
              )}

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <MetricCard
                  title="Historical Sales Revenue"
                  value={`₹${summary.total_revenue.toLocaleString()}`}
                  icon={<DollarSign className="h-5 w-5 text-neon-emerald" />}
                  accentColor="emerald"
                  caption={`${summary.total_transactions.toLocaleString()} transactions`}
                />
                <MetricCard
                  title="Total Units Sold"
                  value={summary.total_quantity.toLocaleString()}
                  icon={<Layers className="h-5 w-5 text-neon-cyan" />}
                  accentColor="cyan"
                  caption={`${summary.unique_products} unique SKUs`}
                />
                <MetricCard
                  title="Total Customers"
                  value={summary.unique_customers.toLocaleString()}
                  icon={<Users className="h-5 w-5 text-neon-blue" />}
                  accentColor="blue"
                  caption={`${customerInsights?.repeat_customers || 0} repeat buyers`}
                />
                <div data-testid="sales-overview-repeat-rate">
                  <MetricCard
                    title={t.salesInsights.repeatRateOverviewTitle}
                    value={
                      typeof customerInsights?.repeat_rate_pct === "number" &&
                      Number.isFinite(customerInsights.repeat_rate_pct)
                        ? `${customerInsights.repeat_rate_pct}%`
                        : t.salesInsights.unavailable
                    }
                    icon={<UserCheck className="h-5 w-5 text-neon-amber" />}
                    accentColor="amber"
                    caption={
                      typeof customerInsights?.repeat_rate_pct === "number" &&
                      Number.isFinite(customerInsights.repeat_rate_pct)
                        ? customerInsights.repeat_rate_pct === 0
                          ? t.salesInsights.zeroRepeatCaption.replace(
                              "{eligible}",
                              String(customerInsights.eligible_buyers ?? customerInsights.total_customers),
                            )
                          : t.salesInsights.eligibleCaption
                              .replace("{repeat}", String(customerInsights.repeat_customers))
                              .replace(
                                "{eligible}",
                                String(customerInsights.eligible_buyers ?? customerInsights.total_customers),
                              )
                        : customerInsights?.repeat_rate_unavailable_reason === "insufficient_order_identity"
                        ? t.salesInsights.reasonNoInvoice
                        : t.salesInsights.reasonNoEligible
                    }
                  />
                </div>
              </div>

              {/* Quick Summary Grid */}
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                <div className="rounded-xl border border-dark-border bg-dark-card p-6 shadow-md">
                  <h3 className="mb-3 text-sm font-bold text-dark-text-primary uppercase tracking-wider">
                    Sales Dataset Details
                  </h3>
                  <div className="space-y-2.5 text-xs">
                    <div className="flex justify-between border-b border-dark-border/50 pb-2">
                      <span className="text-dark-text-muted">Date Range Span</span>
                      <span className="font-mono text-dark-text-primary">
                        {summary.first_transaction_date} to {summary.latest_transaction_date} (
                        {summary.date_range_days} days)
                      </span>
                    </div>
                    <div className="flex justify-between border-b border-dark-border/50 pb-2">
                      <span className="text-dark-text-muted">Total Transactions Logged</span>
                      <span className="font-mono text-neon-cyan">
                        {summary.total_transactions.toLocaleString()}
                      </span>
                    </div>
                    <div className="flex justify-between border-b border-dark-border/50 pb-2">
                      <span className="text-dark-text-muted">Latest Uploaded File</span>
                      <span className="text-dark-text-primary">
                        {summary.latest_upload_filename || "N/A"}
                      </span>
                    </div>
                    <div className="flex justify-between pt-1">
                      <span className="text-dark-text-muted">Average Order Value</span>
                      <span className="font-mono text-neon-emerald">
                        ₹{customerInsights?.average_order_value.toLocaleString() || "0"}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="rounded-xl border border-dark-border bg-dark-card p-6 shadow-md">
                  <h3 className="mb-3 text-sm font-bold text-dark-text-primary uppercase tracking-wider">
                    Top Demand Drivers
                  </h3>
                  <div className="space-y-2 text-xs">
                    {productInsights?.top_products_by_revenue.slice(0, 4).map((p, i) => (
                      <div key={i} className="flex items-center justify-between border-b border-dark-border/40 pb-2">
                        <span className="font-medium text-dark-text-primary truncate max-w-[200px]">
                          {i + 1}. {p.product_name}
                        </span>
                        <span className="font-mono text-neon-emerald">
                          ₹{p.total_revenue.toLocaleString()}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* Demand Forecasting CTA Banner */}
              <div className="rounded-xl border border-dark-border bg-dark-card p-4 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
                <div>
                  <h4 className="text-xs font-bold text-dark-text-primary uppercase tracking-wider flex items-center gap-1.5">
                    <BarChart3 className="h-3.5 w-3.5 text-neon-cyan" /> Ready for Predictive Demand Intelligence?
                  </h4>
                  <p className="text-[11px] text-dark-text-muted mt-0.5">
                    Project product demand for the next 4, 8, or 12 periods using holdout-verified time-series models.
                  </p>
                </div>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => setActiveTab("forecasting")}
                  className="h-8 border-neon-cyan/40 text-neon-cyan hover:bg-neon-cyan/10 text-xs font-medium"
                >
                  View Demand Forecasts
                </Button>
              </div>
            </div>
          )}

          {/* TAB 2: Customer Intelligence */}
          {activeTab === "customers" && (
            <div className="space-y-4">
              <div
                data-testid="customer-date-filter"
                className="flex flex-wrap items-end gap-3 rounded-xl border border-dark-border bg-dark-card p-3 text-xs"
              >
                <div className="flex flex-col gap-1">
                  <label htmlFor="cust-start-date" className="text-[11px] font-medium text-dark-text-muted">
                    Start Date
                  </label>
                  <input
                    id="cust-start-date"
                    data-testid="customer-filter-start"
                    type="date"
                    value={custStartDate}
                    onChange={(e) => setCustStartDate(e.target.value)}
                    className="rounded-md border border-dark-border bg-dark-bg px-2.5 py-1.5 text-xs text-dark-text-primary focus:border-neon-cyan focus:outline-none"
                  />
                </div>
                <div className="flex flex-col gap-1">
                  <label htmlFor="cust-end-date" className="text-[11px] font-medium text-dark-text-muted">
                    End Date
                  </label>
                  <input
                    id="cust-end-date"
                    data-testid="customer-filter-end"
                    type="date"
                    value={custEndDate}
                    onChange={(e) => setCustEndDate(e.target.value)}
                    className="rounded-md border border-dark-border bg-dark-bg px-2.5 py-1.5 text-xs text-dark-text-primary focus:border-neon-cyan focus:outline-none"
                  />
                </div>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={custFilterLoading}
                  data-testid="customer-filter-apply"
                  onClick={() => void applyCustomerDateFilter(custStartDate, custEndDate)}
                  className="h-8 border-neon-cyan/40 text-xs text-neon-cyan hover:bg-neon-cyan/10"
                >
                  Apply Period
                </Button>
                <Button
                  type="button"
                  size="sm"
                  variant="ghost"
                  disabled={custFilterLoading || (!custStartDate && !custEndDate)}
                  data-testid="customer-filter-reset"
                  onClick={() => void applyCustomerDateFilter("", "")}
                  className="h-8 text-xs text-dark-text-muted hover:text-dark-text-primary"
                >
                  All Dates
                </Button>
              </div>
              <CustomerInsightsTab insights={customerInsights} />
            </div>
          )}

          {/* TAB 3: Product Insights */}
          {activeTab === "products" && <ProductInsightsTab insights={productInsights} />}

          {/* TAB 4: Sales Trends */}
          {activeTab === "trends" && <SalesTrendsTab initialData={timeSeries} />}

          {/* TAB 5: Demand Forecasting */}
          {activeTab === "forecasting" && (
            <DemandForecastTab onUploadClick={() => setShowWizard(true)} />
          )}

          {/* TAB 6: Upload History */}
          {activeTab === "history" && (
            <UploadHistoryTab uploads={uploads} onUploadDeleted={loadData} />
          )}
        </div>
      )}
    </PageContainer>
  );
}
