/**
 * Sales Service — API client integration for Phase 3 Sales Intelligence & Phase 5 Resilience.
 */

import { apiClient } from "@/services/api-client";

export type DateFormatConvention = "AUTO" | "DD/MM/YYYY" | "MM/DD/YYYY" | "YYYY-MM-DD";

export interface ColumnMapping {
  transaction_date: string;
  product_name: string;
  quantity: string;
  unit_price: string;
  customer_name?: string;
  customer_id?: string;
  product_id?: string;
  total_amount?: string;
  invoice_id?: string;
  line_item_id?: string;
  date_format?: DateFormatConvention;
  source_system?: string;
  currency?: string;
  preview_hash?: string;
  mapping_version?: number;
}

export interface DatePreviewItem {
  row_index: number;
  source_row: number;
  raw_value: string;
  parsed_iso?: string | null;
  status: string;
  interpretations?: Record<string, string>;
}

export interface FilePreviewResponse {
  filename: string;
  file_format: string;
  file_size_bytes: number;
  total_rows_estimate: number;
  detected_headers: string[];
  suggested_mapping: Record<string, string | null>;
  sample_rows: Record<string, any>[];
  confidence_scores: Record<string, number>;
  file_hash?: string;
  source_row_numbers?: number[];
  malformed_rows?: Array<{
    source_row: number;
    source_file_line?: number;
    expected_columns: number;
    actual_columns: number;
    reason: string;
  }>;
  structural_warnings?: string[];
  ambiguous_headers?: string[];
  mapping_conflicts?: string[];
  detected_date_format?: string;
  date_format_required?: boolean;
  date_preview_samples?: DatePreviewItem[];
}

export interface QualityIssue {
  row_index: number;
  issue_type: string;
  severity: "error" | "warning";
  message: string;
  field?: string;
  value?: any;
  source_row?: number;
  source_file_line?: number;
}

export interface HeldRecordItem {
  row_index: number;
  source_row?: number;
  issue_type: string;
  reason: string;
  invoice_id?: string;
  customer_name?: string;
  product_name?: string;
  total_amount?: number;
  raw_date?: string;
}

export interface DataQualitySummary {
  total_rows_received: number;
  valid_rows: number;
  invalid_rows: number;
  flagged_rows: number;
  accepted_rows?: number;
  held_rows?: number;
  rejected_rows?: number;
  missing_dates: number;
  missing_customer_or_product: number;
  invalid_quantities: number;
  invalid_or_missing_prices: number;
  duplicate_transactions: number;
  calculated_revenues: number;
  formula_cells_neutralized?: number;
  quality_score: number;
  malformed_data_quality_pct?: number | null;
  non_duplicate_rows?: number;
  malformed_quality_note?: string | null;
  duplicate_handling_note?: string | null;
  issues: QualityIssue[];
  held_records?: HeldRecordItem[];
  reconciliation?: Record<string, number>;
}

export interface SalesUploadResponse {
  upload_id: number;
  business_id: number;
  filename: string;
  file_format: string;
  status: string;
  row_count: number;
  valid_row_count: number;
  invalid_row_count: number;
  quality_summary: DataQualitySummary;
  is_complete_batch?: boolean;
  completeness_warning?: string | null;
  mapping_version?: number;
  date_format?: string;
  file_hash?: string;
}

export interface SalesUploadListItem {
  id: number;
  filename: string;
  file_format: string;
  file_size_bytes: number;
  row_count: number;
  valid_row_count: number;
  invalid_row_count: number;
  status: string;
  quality_score: number;
  created_at: string;
}

export interface SalesSummaryResponse {
  has_sales_data: boolean;
  total_transactions: number;
  total_revenue: number;
  total_quantity: number;
  unique_customers: number;
  unique_products: number;
  first_transaction_date?: string;
  latest_transaction_date?: string;
  date_range_days: number;
  elapsed_days?: number;
  inclusive_calendar_days?: number;
  latest_upload_id?: number;
  latest_upload_filename?: string;
  duplicate_transactions_excluded?: number;
  incomplete_upload_count?: number;
  held_or_rejected_rows_count?: number;
  completeness_notice?: string | null;
}

export interface CustomerMetricItem {
  customer_name: string;
  customer_id?: string;
  total_revenue: number;
  total_orders: number;
  distinct_invoices?: number;
  line_items_count?: number;
  total_units?: number;
  first_purchase_date: string;
  latest_purchase_date: string;
  average_order_value: number;
  invoice_aov?: number | null;
  average_line_value?: number;
  order_basis?: string;
  is_repeat: boolean;
  status: "Active" | "Declining" | "New";
}

export interface CustomerInsightsResponse {
  total_customers: number;
  eligible_buyers?: number;
  new_customers: number;
  repeat_customers: number;
  repeat_rate_pct: number | null;
  repeat_rate_unavailable_reason?: string | null;
  order_identity_warning?: string | null;
  total_revenue?: number;
  average_order_value: number;
  purchase_frequency: number;
  distinct_invoices?: number;
  total_line_items?: number;
  total_units_sold?: number;
  invoice_aov?: number | null;
  average_line_value?: number;
  uninvoiced_line_count?: number;
  uninvoiced_revenue?: number;
  anonymous_walkin_transactions?: number;
  anonymous_walkin_revenue?: number;
  order_basis?: string;
  period_start?: string | null;
  period_end?: string | null;
  top_customers_by_revenue: CustomerMetricItem[];
  declining_customers: CustomerMetricItem[];
  history_span_days: number;
  declining_threshold_days: number;
  dataset_reference_date?: string;
  inactivity_definition: string;
}

export interface ProductMetricItem {
  product_name: string;
  product_id?: string;
  total_revenue: number;
  total_quantity_sold: number;
  average_unit_price: number;
  total_transactions: number;
  first_sale_date: string;
  latest_sale_date: string;
  trend: "Increasing" | "Stable" | "Decreasing" | "Insufficient History";
  quantity_delta_pct?: number;
}

export interface ProductInsightsResponse {
  total_products: number;
  total_quantity_sold: number;
  top_products_by_revenue: ProductMetricItem[];
  fast_moving_products_by_volume: ProductMetricItem[];
  increasing_sales_products: ProductMetricItem[];
  decreasing_sales_products: ProductMetricItem[];
  insufficient_history_products: ProductMetricItem[];
}

export interface TimeSeriesPoint {
  period: string;
  revenue: number;
  quantity: number;
  transaction_count: number;
  unique_customers: number;
  has_data: boolean;
}

export interface SalesTimeSeriesResponse {
  granularity: "monthly" | "weekly" | "daily";
  points: TimeSeriesPoint[];
  total_periods: number;
  active_periods: number;
  start_date?: string;
  end_date?: string;
}

export const salesService = {
  async previewUpload(
    file: File,
    options?: {
      transactionDateCol?: string;
      dateFormat?: DateFormatConvention;
    }
  ): Promise<FilePreviewResponse> {
    const formData = new FormData();
    formData.append("file", file);
    if (options?.transactionDateCol) {
      formData.append("transaction_date_col", options.transactionDateCol);
    }
    if (options?.dateFormat) {
      formData.append("date_format", options.dateFormat);
    }

    const res = await fetch("/api/v1/sales/upload/preview", {
      method: "POST",
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Preview failed" }));
      throw new Error(err.safe_message || err.detail || `Upload preview failed with status ${res.status}`);
    }
    return res.json();
  },

  async confirmUpload(file: File, mapping: ColumnMapping): Promise<SalesUploadResponse> {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("mapping", JSON.stringify(mapping));

    const idempotencyKey = `upload_${file.name}_${file.size}_${file.lastModified}`;
    const res = await fetch("/api/v1/sales/upload/confirm", {
      method: "POST",
      headers: {
        "Idempotency-Key": idempotencyKey,
      },
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Ingestion failed" }));
      throw new Error(err.safe_message || err.detail || `Ingestion failed with status ${res.status}`);
    }
    return res.json();
  },

  async getSummary(): Promise<SalesSummaryResponse> {
    return apiClient.get<SalesSummaryResponse>("/api/v1/sales/summary");
  },

  async getCustomerInsights(params?: { startDate?: string; endDate?: string }): Promise<CustomerInsightsResponse> {
    const query: Record<string, string> = {};
    if (params?.startDate) query.start_date = params.startDate;
    if (params?.endDate) query.end_date = params.endDate;
    return apiClient.get<CustomerInsightsResponse>("/api/v1/sales/customer-insights", {
      query: Object.keys(query).length ? query : undefined,
    });
  },

  async getProductInsights(): Promise<ProductInsightsResponse> {
    return apiClient.get<ProductInsightsResponse>("/api/v1/sales/product-insights");
  },

  async getTimeSeries(granularity: "monthly" | "weekly" | "daily" = "monthly"): Promise<SalesTimeSeriesResponse> {
    return apiClient.get<SalesTimeSeriesResponse>("/api/v1/sales/time-series", {
      query: { granularity },
    });
  },

  async listUploads(): Promise<SalesUploadListItem[]> {
    return apiClient.get<SalesUploadListItem[]>("/api/v1/sales/uploads");
  },

  async deleteUpload(uploadId: number): Promise<{ status: string; upload_id: number }> {
    return apiClient.delete<{ status: string; upload_id: number }>(`/api/v1/sales/uploads/${uploadId}`);
  },
};
