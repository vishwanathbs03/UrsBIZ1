"use client";

/**
 * Frontend client service for Reports & Evidence Export Centre (Prompt 6.25).
 *
 * Connects to authoritative backend endpoints under `/api/v1/reports`:
 *   GET    /api/v1/reports/catalog
 *   POST   /api/v1/reports/preview
 *   POST   /api/v1/reports/generate
 *   GET    /api/v1/reports/history
 *   GET    /api/v1/reports/{id}
 *   GET    /api/v1/reports/{id}/download
 *   DELETE /api/v1/reports/{id}
 */

import { env } from "@/lib/env";
import { apiClient } from "./api-client";

export type ReportType =
  | "executive_summary"
  | "sales_revenue_performance"
  | "customer_performance"
  | "product_performance"
  | "decisions_summary"
  | "alerts_summary"
  | "goals_progress"
  | "data_quality_audit"
  | "scenario_comparison"
  | "what_if_scenario_comparison"
  | "weekly_cash_handover";

export type ReportCategory =
  | "executive"
  | "performance"
  | "strategy_and_governance"
  | "audit_and_quality";

export type ReportFileFormat = "pdf" | "csv" | "xlsx";

export type ReportCoverageStatus =
  | "AVAILABLE"
  | "PARTIAL"
  | "MISSING_DATA"
  | "UNVERIFIED_GAP";

export interface ReportCatalogItem {
  report_type: ReportType;
  category: ReportCategory | string;
  title: string;
  description: string;
  supported_formats: ReportFileFormat[];
  required_data_sources: string[];
  target_audience?: string;
  estimated_generation_time_sec?: number;
  parameters_schema?: Record<string, unknown>;
  is_available?: boolean;
}

export interface ReportCatalogResponse {
  items: ReportCatalogItem[];
  catalog?: ReportCatalogItem[];
  total_reports: number;
}

export interface ReportTableData {
  title: string;
  headers: string[];
  rows: (string | number)[][];
}

export interface ReportProvenance {
  metric_name: string;
  calculation_method: string;
  evidence_source: string;
  event_nature: string;
  observation_window: string;
  data_freshness?: string;
  assumptions: string[];
  limitations: string[];
  disclaimer: string;
}

export interface ReportPreviewRequest {
  report_type: ReportType;
  period_start?: string;
  period_end?: string;
  file_format?: ReportFileFormat;
  title?: string;
  parameters?: Record<string, unknown>;
}

export interface ReportPreviewResponse {
  report_type: ReportType;
  category: string;
  title: string;
  business_name?: string;
  business_id?: number;
  period_start: string;
  period_end: string;
  data_coverage_status: ReportCoverageStatus;
  findings: string[];
  summary_kpis: Record<string, string | number | boolean | null | unknown>;
  sample_tables: ReportTableData[];
  provenance: ReportProvenance;
  preview_disclaimer: string;
}

export interface ReportGenerateRequest {
  report_type: ReportType;
  file_format: ReportFileFormat;
  period_start?: string;
  period_end?: string;
  title?: string;
  include_ai_summary?: boolean;
  parameters?: Record<string, unknown>;
}

export interface ReportItemOut {
  id: number;
  report_id?: string;
  business_id: number;
  user_id?: number | null;
  report_type: ReportType;
  category: string;
  title: string;
  file_format: ReportFileFormat;
  file_size_bytes: number;
  period_start: string;
  period_end: string;
  status: "COMPLETED" | "FAILED" | "PENDING";
  data_coverage_status: ReportCoverageStatus;
  download_count: number;
  last_downloaded_at?: string | null;
  created_at: string;
  download_url: string;
}

function normalizeReportItem(raw: Record<string, unknown>): ReportItemOut {
  const numericId = typeof raw.id === "number" ? raw.id : Number(raw.id ?? 0);
  const reportId =
    typeof raw.report_id === "string" && raw.report_id.trim().length > 0
      ? raw.report_id
      : String(raw.id ?? "");
  const fmtRaw = String(raw.file_format ?? raw.format ?? "pdf").toLowerCase();
  const fmt: ReportFileFormat =
    fmtRaw === "csv" || fmtRaw === "xlsx" ? fmtRaw : "pdf";
  const periodStr = typeof raw.reporting_period === "string" ? raw.reporting_period : "";
  const [splitStart = "", splitEnd = ""] = periodStr.includes(" to ")
    ? periodStr.split(" to ")
    : ["", ""];
  const periodStart = String(raw.period_start ?? raw.start_date ?? splitStart ?? "");
  const periodEnd = String(raw.period_end ?? raw.end_date ?? splitEnd ?? "");
  return {
    id: numericId,
    report_id: reportId,
    business_id: Number(raw.business_id ?? 0),
    user_id: typeof raw.user_id === "number" ? raw.user_id : null,
    report_type: String(raw.report_type ?? "executive_summary") as ReportType,
    category: String(raw.category ?? raw.report_type ?? "executive"),
    title: String(raw.title ?? "Business Report"),
    file_format: fmt,
    file_size_bytes: Number(raw.file_size_bytes ?? 0),
    period_start: periodStart,
    period_end: periodEnd,
    status: String(raw.status ?? "COMPLETED").toUpperCase() as ReportItemOut["status"],
    data_coverage_status: String(
      raw.data_coverage_status ?? raw.coverage_status ?? "AVAILABLE",
    ) as ReportCoverageStatus,
    download_count: Number(raw.download_count ?? 0),
    last_downloaded_at: typeof raw.last_downloaded_at === "string" ? raw.last_downloaded_at : null,
    created_at: String(raw.created_at ?? ""),
    download_url: String(raw.download_url ?? `/api/v1/reports/${reportId}/download`),
  };
}

export interface ReportHistoryResponse {
  items: ReportItemOut[];
  total: number;
  page: number;
  page_size: number;
}

class ReportsService {
  /**
   * Fetch catalogue of all available report types.
   * Normalizes backend `items` (and optional `catalog`) shapes so UI components work consistently.
   */
  async getCatalog(): Promise<ReportCatalogResponse> {
    const raw = await apiClient.get<ReportCatalogResponse>("/api/v1/reports/catalog");
    const rawItems = Array.isArray(raw.items)
      ? raw.items
      : Array.isArray(raw.catalog)
      ? raw.catalog
      : [];
    const normalizedItems: ReportCatalogItem[] = rawItems.map((item) => ({
      ...item,
      supported_formats: Array.isArray(item.supported_formats)
        ? item.supported_formats.map((fmt) => fmt.toLowerCase() as ReportFileFormat)
        : ["pdf", "csv", "xlsx"],
      required_data_sources: Array.isArray(item.required_data_sources)
        ? item.required_data_sources
        : [],
      target_audience: item.target_audience || item.category || "Business Owner",
    }));
    return {
      ...raw,
      items: normalizedItems,
      catalog: normalizedItems,
      total_reports: raw.total_reports ?? normalizedItems.length,
    };
  }

  /**
   * Preview a report before generating a formal export.
   */
  async previewReport(req: ReportPreviewRequest): Promise<ReportPreviewResponse> {
    const raw = await apiClient.post<Record<string, unknown>>("/api/v1/reports/preview", {
      report_type: req.report_type,
      title: req.title,
      start_date: req.period_start,
      end_date: req.period_end,
      format: (req.file_format || "pdf").toUpperCase(),
      parameters: req.parameters,
    });
    const prov = (raw.provenance || {}) as ReportProvenance;
    const covRaw = String(raw.data_coverage_status ?? raw.coverage_status ?? "AVAILABLE").toUpperCase();
    const cov: ReportCoverageStatus =
      covRaw === "PARTIAL_DATA" || covRaw === "PARTIAL"
        ? "PARTIAL"
        : covRaw === "MISSING_DATA"
        ? "MISSING_DATA"
        : covRaw === "UNVERIFIED_GAP"
        ? "UNVERIFIED_GAP"
        : "AVAILABLE";
    return {
      report_type: String(raw.report_type ?? req.report_type) as ReportType,
      category: String(raw.category ?? raw.report_type ?? "executive"),
      title: String(raw.title ?? "Business Report"),
      business_name: typeof raw.business_name === "string" ? raw.business_name : undefined,
      business_id: typeof raw.business_id === "number" ? raw.business_id : undefined,
      period_start: String(raw.period_start ?? raw.start_date ?? req.period_start ?? ""),
      period_end: String(raw.period_end ?? raw.end_date ?? req.period_end ?? ""),
      data_coverage_status: cov,
      findings: Array.isArray(raw.findings)
        ? (raw.findings as string[])
        : Array.isArray(raw.key_findings)
        ? (raw.key_findings as string[])
        : [],
      summary_kpis: (raw.summary_kpis ?? raw.summary_metrics ?? {}) as ReportPreviewResponse["summary_kpis"],
      sample_tables: (Array.isArray(raw.sample_tables)
        ? raw.sample_tables
        : Array.isArray(raw.tables)
        ? raw.tables
        : []) as ReportTableData[],
      provenance: prov,
      preview_disclaimer: String(raw.preview_disclaimer ?? prov.disclaimer ?? ""),
    };
  }

  /**
   * Generate and persist an authoritative evidence-backed report.
   */
  async generateReport(req: ReportGenerateRequest): Promise<ReportItemOut> {
    const raw = await apiClient.post<Record<string, unknown>>("/api/v1/reports/generate", {
      report_type: req.report_type,
      title: req.title,
      start_date: req.period_start,
      end_date: req.period_end,
      format: req.file_format.toUpperCase(),
      parameters: req.parameters,
    });
    return normalizeReportItem(raw);
  }

  /**
   * Fetch historical exports for the active business.
   */
  async getHistory(page = 1, pageSize = 20): Promise<ReportHistoryResponse> {
    const raw = await apiClient.get<{
      items?: Record<string, unknown>[];
      total?: number;
      page?: number;
      page_size?: number;
    }>("/api/v1/reports/history", {
      query: { page, page_size: pageSize },
    });
    return {
      items: Array.isArray(raw.items) ? raw.items.map(normalizeReportItem) : [],
      total: Number(raw.total ?? 0),
      page: Number(raw.page ?? page),
      page_size: Number(raw.page_size ?? pageSize),
    };
  }

  /**
   * Fetch a single report details by ID.
   */
  async getReport(id: string | number): Promise<ReportItemOut> {
    const raw = await apiClient.get<Record<string, unknown>>(`/api/v1/reports/${encodeURIComponent(String(id))}`);
    return normalizeReportItem(raw);
  }

  /**
   * Soft-delete/archive a report by ID.
   */
  async deleteReport(id: string | number): Promise<Record<string, unknown>> {
    return apiClient.delete<Record<string, unknown>>(`/api/v1/reports/${encodeURIComponent(String(id))}`);
  }

  /**
   * Trigger direct file download for a generated report from the configured API origin.
   */
  async downloadReport(id: string | number, filename?: string): Promise<void> {
    const base = env.apiBaseUrl.replace(/\/+$/, "");
    const downloadUrl = `${base}/api/v1/reports/${encodeURIComponent(String(id))}/download`;

    const res = await fetch(downloadUrl, {
      method: "GET",
      credentials: "include",
    });

    if (!res.ok) {
      throw new Error(`Failed to download report (HTTP ${res.status})`);
    }

    const blob = await res.blob();
    const objectUrl = window.URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = objectUrl;
    link.download = filename || `report_${id}`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    setTimeout(() => window.URL.revokeObjectURL(objectUrl), 1000);
  }
}

export const reportsService = new ReportsService();
