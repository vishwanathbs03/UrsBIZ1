"use client";

import React, { useMemo, useState } from "react";
import {
  Upload,
  FileSpreadsheet,
  CheckCircle2,
  AlertTriangle,
  AlertCircle,
  ArrowRight,
  ArrowLeft,
  Loader2,
  RefreshCw,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  salesService,
  type ColumnMapping,
  type DateFormatConvention,
  type FilePreviewResponse,
  type SalesUploadResponse,
} from "@/services/sales-service";

interface SalesUploadWizardProps {
  onSuccess: () => void;
  onCancel: () => void;
}

export function SalesUploadWizard({ onSuccess }: SalesUploadWizardProps) {
  const [step, setStep] = useState<"select" | "mapping" | "quality">("select");
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<FilePreviewResponse | null>(null);
  const [previewSignature, setPreviewSignature] = useState<string>("");
  const [mapping, setMapping] = useState<ColumnMapping>({
    transaction_date: "",
    product_name: "",
    quantity: "",
    unit_price: "",
    customer_name: "",
    customer_id: "",
    product_id: "",
    total_amount: "",
    invoice_id: "",
    line_item_id: "",
    date_format: "AUTO",
    mapping_version: 1,
  });
  const [uploadResult, setUploadResult] = useState<SalesUploadResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isRefreshingPreview, setIsRefreshingPreview] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const computeMappingSignature = (f: File, m: ColumnMapping): string =>
    `${f.name}:${f.size}:${f.lastModified}:${m.transaction_date}:${m.product_name}:${m.quantity}:${m.unit_price}:${m.total_amount || ""}:${m.customer_name || ""}:${m.customer_id || ""}:${m.product_id || ""}:${m.invoice_id || ""}:${m.line_item_id || ""}:${m.date_format || "AUTO"}`;

  const mappingConflicts = useMemo(() => {
    const entries: Array<[string, string | undefined]> = [
      ["Transaction Date", mapping.transaction_date],
      ["Product Name", mapping.product_name],
      ["Quantity", mapping.quantity],
      ["Unit Price", mapping.unit_price],
      ["Total Revenue", mapping.total_amount],
      ["Customer Name", mapping.customer_name],
      ["Customer ID", mapping.customer_id],
      ["Product ID", mapping.product_id],
      ["Invoice ID", mapping.invoice_id],
      ["Line Item ID", mapping.line_item_id],
    ];
    const seen = new Map<string, string>();
    const conflicts: string[] = [];
    for (const [label, hdr] of entries) {
      const clean = (hdr || "").trim();
      if (!clean) continue;
      const key = clean.toLowerCase();
      const prev = seen.get(key);
      if (prev) {
        conflicts.push(`Header "${clean}" cannot be mapped to both ${prev} and ${label}.`);
      } else {
        seen.set(key, label);
      }
    }
    return conflicts;
  }, [mapping]);

  const currentSignature = file ? computeMappingSignature(file, mapping) : "";
  const isPreviewFresh = Boolean(file && preview && currentSignature === previewSignature);

  const runPreviewRequest = async (
    targetFile: File,
    dateColOverride?: string,
    dateFormatOverride?: DateFormatConvention,
    preserveUserMapping?: ColumnMapping
  ) => {
    setError(null);
    setIsRefreshingPreview(true);
    try {
      const res = await salesService.previewUpload(targetFile, {
        transactionDateCol: dateColOverride,
        dateFormat: dateFormatOverride,
      });
      setPreview(res);

      const nextMapping: ColumnMapping = preserveUserMapping
        ? {
            ...preserveUserMapping,
            date_format: dateFormatOverride || preserveUserMapping.date_format || "AUTO",
            preview_hash: res.file_hash || "",
          }
        : {
            transaction_date: res.suggested_mapping.transaction_date || "",
            product_name: res.suggested_mapping.product_name || "",
            quantity: res.suggested_mapping.quantity || "",
            unit_price: res.suggested_mapping.unit_price || "",
            customer_name: res.suggested_mapping.customer_name || "",
            customer_id: res.suggested_mapping.customer_id || "",
            product_id: res.suggested_mapping.product_id || "",
            total_amount: res.suggested_mapping.total_amount || "",
            invoice_id: res.suggested_mapping.invoice_id || "",
            line_item_id: res.suggested_mapping.line_item_id || "",
            date_format: dateFormatOverride || "AUTO",
            preview_hash: res.file_hash || "",
            mapping_version: 1,
          };

      setMapping(nextMapping);
      setPreviewSignature(computeMappingSignature(targetFile, nextMapping));
      setStep("mapping");
    } catch (err: any) {
      setError(err.message || "Failed to parse file preview.");
    } finally {
      setIsRefreshingPreview(false);
      setIsLoading(false);
    }
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const selected = e.target.files?.[0];
    if (!selected) return;

    if (selected.size > 10 * 1024 * 1024) {
      setError("File size exceeds 10 MB limit.");
      return;
    }

    setFile(selected);
    setUploadResult(null);
    setPreviewSignature("");
    setIsLoading(true);
    await runPreviewRequest(selected, undefined, "AUTO");
  };

  const updateMappingField = async (patch: Partial<ColumnMapping>, refreshDates = false) => {
    if (!file) return;
    const nextMapping: ColumnMapping = {
      ...mapping,
      ...patch,
      preview_hash: preview?.file_hash || mapping.preview_hash,
    };
    setMapping(nextMapping);
    setError(null);

    if (refreshDates) {
      await runPreviewRequest(
        file,
        nextMapping.transaction_date || undefined,
        (nextMapping.date_format || "AUTO") as DateFormatConvention,
        nextMapping
      );
    }
  };

  const handleRefreshPreview = async () => {
    if (!file) return;
    await runPreviewRequest(
      file,
      mapping.transaction_date || undefined,
      (mapping.date_format || "AUTO") as DateFormatConvention,
      mapping
    );
  };

  const handleConfirmMapping = async () => {
    if (!file) return;
    if (!mapping.transaction_date || !mapping.product_name || !mapping.quantity || !mapping.unit_price) {
      setError("Transaction Date, Product Name, Quantity, and Unit Price are required mappings.");
      return;
    }
    if (mappingConflicts.length > 0) {
      setError(mappingConflicts[0]);
      return;
    }
    if (!isPreviewFresh) {
      setError("Mapping or file changed. Refresh preview before confirming import.");
      return;
    }
    if (preview?.date_format_required && (!mapping.date_format || mapping.date_format === "AUTO")) {
      setError("Ambiguous dates detected (e.g. 02/04/2026). Confirm DD/MM/YYYY or MM/DD/YYYY before importing.");
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const res = await salesService.confirmUpload(file, {
        ...mapping,
        preview_hash: preview?.file_hash || mapping.preview_hash,
      });
      setUploadResult(res);
      setStep("quality");
    } catch (err: any) {
      setError(err.message || "Failed to process and ingest sales data.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="rounded-xl border border-dark-border bg-dark-card p-6 shadow-2xl backdrop-blur-md">
      {/* Wizard Step Indicator */}
      <div className="mb-6 flex items-center justify-between border-b border-dark-border pb-4">
        <div>
          <h2 className="text-xl font-bold text-dark-text-primary">Sales Data Ingestion Wizard</h2>
          <p className="text-xs text-dark-text-muted">
            Upload CSV or Excel transactions, verify column mappings &amp; date format, and review held records.
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <span
            className={`rounded-full px-2.5 py-1 ${
              step === "select"
                ? "bg-neon-cyan/20 text-neon-cyan border border-neon-cyan/40"
                : "bg-dark-bg text-dark-text-muted"
            }`}
          >
            1. Upload
          </span>
          <span className="text-dark-text-muted">→</span>
          <span
            className={`rounded-full px-2.5 py-1 ${
              step === "mapping"
                ? "bg-neon-cyan/20 text-neon-cyan border border-neon-cyan/40"
                : "bg-dark-bg text-dark-text-muted"
            }`}
          >
            2. Map &amp; Preview Dates
          </span>
          <span className="text-dark-text-muted">→</span>
          <span
            className={`rounded-full px-2.5 py-1 ${
              step === "quality"
                ? "bg-neon-emerald/20 text-neon-emerald border border-neon-emerald/40"
                : "bg-dark-bg text-dark-text-muted"
            }`}
          >
            3. Quality &amp; Holds
          </span>
        </div>
      </div>

      {error && (
        <div className="mb-4 flex items-center gap-2 rounded-lg border border-neon-rose/40 bg-neon-rose/10 p-3 text-xs text-neon-rose">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* STEP 1: Select File */}
      {step === "select" && (
        <div className="flex flex-col items-center justify-center rounded-lg border-2 border-dashed border-dark-border py-12 text-center transition-colors hover:border-neon-cyan/50">
          <FileSpreadsheet className="mb-4 h-12 w-12 text-neon-cyan animate-pulse" />
          <h3 className="text-base font-semibold text-dark-text-primary">
            Upload Sales Records (.csv or .xlsx)
          </h3>
          <p className="mt-1 max-w-sm text-xs text-dark-text-muted">
            Maximum file size: 10 MB | Maximum rows: 100,000. Structural mismatches and ambiguous dates are flagged before import.
          </p>

          <label className="mt-6 cursor-pointer">
            <Button
              type="button"
              disabled={isLoading}
              className="bg-neon-cyan font-medium text-black hover:bg-neon-cyan/90 pointer-events-none"
            >
              {isLoading ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Inspecting File...
                </>
              ) : (
                <>
                  <Upload className="mr-2 h-4 w-4" />
                  Browse Sales File
                </>
              )}
            </Button>
            <input
              type="file"
              accept=".csv,.xlsx,.xls"
              onChange={handleFileChange}
              disabled={isLoading}
              className="hidden"
            />
          </label>
        </div>
      )}

      {/* STEP 2: Map Columns & Preview Raw vs Parsed Dates */}
      {step === "mapping" && preview && (
        <div className="space-y-6">
          <div className="rounded-lg border border-dark-border bg-dark-bg p-4 text-xs text-dark-text-muted">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-dark-text-primary">
                File: {preview.filename} ({preview.total_rows_estimate.toLocaleString()} source rows detected)
              </span>
              <span className="uppercase text-neon-cyan">{preview.file_format}</span>
            </div>
          </div>

          {((preview.structural_warnings && preview.structural_warnings.length > 0) ||
            (preview.mapping_conflicts && preview.mapping_conflicts.length > 0) ||
            mappingConflicts.length > 0) && (
            <div className="rounded-lg border border-neon-amber/40 bg-neon-amber/10 p-3 text-xs text-neon-amber space-y-1">
              <div className="font-semibold flex items-center gap-1.5">
                <AlertTriangle className="h-4 w-4 shrink-0" /> Structural &amp; Header Warnings
              </div>
              {preview.structural_warnings?.map((w, idx) => (
                <p key={`sw-${idx}`}>• {w}</p>
              ))}
              {preview.mapping_conflicts?.map((c, idx) => (
                <p key={`mc-${idx}`}>• {c}</p>
              ))}
              {mappingConflicts.map((c, idx) => (
                <p key={`lc-${idx}`}>• {c}</p>
              ))}
            </div>
          )}

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div>
              <label className="text-xs font-semibold text-dark-text-primary">
                Transaction Date <span className="text-neon-rose">*</span>
              </label>
              <select
                value={mapping.transaction_date}
                onChange={(e) => void updateMappingField({ transaction_date: e.target.value }, true)}
                className="mt-1 w-full rounded-md border border-dark-border bg-dark-bg px-3 py-2 text-xs text-dark-text-primary focus:border-neon-cyan focus:outline-none"
              >
                <option value="">Select header...</option>
                {preview.detected_headers.map((h) => (
                  <option key={h} value={h}>
                    {h}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold text-dark-text-primary">
                Source Date Convention {preview.date_format_required && <span className="text-neon-amber">(Confirmation Required)</span>}
              </label>
              <select
                aria-label="Source Date Convention"
                value={mapping.date_format || "AUTO"}
                onChange={(e) =>
                  void updateMappingField({ date_format: e.target.value as DateFormatConvention }, true)
                }
                className="mt-1 w-full rounded-md border border-dark-border bg-dark-bg px-3 py-2 text-xs text-dark-text-primary focus:border-neon-cyan focus:outline-none"
              >
                <option value="AUTO">Auto (Unambiguous ISO / Named Month Only)</option>
                <option value="DD/MM/YYYY">DD/MM/YYYY (Indian Standard; ISO Preserved)</option>
                <option value="MM/DD/YYYY">MM/DD/YYYY (US Format; ISO Preserved)</option>
                <option value="YYYY-MM-DD">YYYY-MM-DD (Strict ISO Only)</option>
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold text-dark-text-primary">
                Product / Item Name <span className="text-neon-rose">*</span>
              </label>
              <select
                value={mapping.product_name}
                onChange={(e) => void updateMappingField({ product_name: e.target.value })}
                className="mt-1 w-full rounded-md border border-dark-border bg-dark-bg px-3 py-2 text-xs text-dark-text-primary focus:border-neon-cyan focus:outline-none"
              >
                <option value="">Select header...</option>
                {preview.detected_headers.map((h) => (
                  <option key={h} value={h}>
                    {h}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold text-dark-text-primary">
                Quantity Sold <span className="text-neon-rose">*</span>
              </label>
              <select
                value={mapping.quantity}
                onChange={(e) => void updateMappingField({ quantity: e.target.value })}
                className="mt-1 w-full rounded-md border border-dark-border bg-dark-bg px-3 py-2 text-xs text-dark-text-primary focus:border-neon-cyan focus:outline-none"
              >
                <option value="">Select header...</option>
                {preview.detected_headers.map((h) => (
                  <option key={h} value={h}>
                    {h}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold text-dark-text-primary">
                Unit Price <span className="text-neon-rose">*</span>
              </label>
              <select
                value={mapping.unit_price}
                onChange={(e) => void updateMappingField({ unit_price: e.target.value })}
                className="mt-1 w-full rounded-md border border-dark-border bg-dark-bg px-3 py-2 text-xs text-dark-text-primary focus:border-neon-cyan focus:outline-none"
              >
                <option value="">Select header...</option>
                {preview.detected_headers.map((h) => (
                  <option key={h} value={h}>
                    {h}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-medium text-dark-text-muted">Customer Name (Optional)</label>
              <select
                value={mapping.customer_name || ""}
                onChange={(e) => void updateMappingField({ customer_name: e.target.value })}
                className="mt-1 w-full rounded-md border border-dark-border bg-dark-bg px-3 py-2 text-xs text-dark-text-primary focus:border-neon-cyan focus:outline-none"
              >
                <option value="">None / Not in file</option>
                {preview.detected_headers.map((h) => (
                  <option key={h} value={h}>
                    {h}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-medium text-dark-text-muted">
                Total Revenue / Amount (Optional, computed if missing)
              </label>
              <select
                value={mapping.total_amount || ""}
                onChange={(e) => void updateMappingField({ total_amount: e.target.value })}
                className="mt-1 w-full rounded-md border border-dark-border bg-dark-bg px-3 py-2 text-xs text-dark-text-primary focus:border-neon-cyan focus:outline-none"
              >
                <option value="">None (Auto-calculate from Qty × Price)</option>
                {preview.detected_headers.map((h) => (
                  <option key={h} value={h}>
                    {h}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-medium text-dark-text-muted">Customer ID (Optional)</label>
              <select
                data-testid="map-customer-id"
                value={mapping.customer_id || ""}
                onChange={(e) => void updateMappingField({ customer_id: e.target.value })}
                className="mt-1 w-full rounded-md border border-dark-border bg-dark-bg px-3 py-2 text-xs text-dark-text-primary focus:border-neon-cyan focus:outline-none"
              >
                <option value="">None / Not in file</option>
                {preview.detected_headers.map((h) => (
                  <option key={h} value={h}>
                    {h}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-medium text-dark-text-muted">Product ID (Optional)</label>
              <select
                data-testid="map-product-id"
                value={mapping.product_id || ""}
                onChange={(e) => void updateMappingField({ product_id: e.target.value })}
                className="mt-1 w-full rounded-md border border-dark-border bg-dark-bg px-3 py-2 text-xs text-dark-text-primary focus:border-neon-cyan focus:outline-none"
              >
                <option value="">None / Not in file</option>
                {preview.detected_headers.map((h) => (
                  <option key={h} value={h}>
                    {h}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-medium text-dark-text-muted">Invoice / Bill Number (Optional)</label>
              <select
                value={mapping.invoice_id || ""}
                onChange={(e) => void updateMappingField({ invoice_id: e.target.value })}
                className="mt-1 w-full rounded-md border border-dark-border bg-dark-bg px-3 py-2 text-xs text-dark-text-primary focus:border-neon-cyan focus:outline-none"
              >
                <option value="">None / Not in file</option>
                {preview.detected_headers.map((h) => (
                  <option key={h} value={h}>
                    {h}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Side-by-side Raw vs Parsed Date Preview */}
          {preview.date_preview_samples && preview.date_preview_samples.length > 0 && (
            <div>
              <h4 className="mb-2 text-xs font-semibold text-dark-text-muted uppercase tracking-wider">
                Raw vs Parsed Date Preview
              </h4>
              <div className="overflow-x-auto rounded-lg border border-dark-border">
                <table className="w-full text-left text-xs">
                  <thead className="bg-dark-bg text-dark-text-muted">
                    <tr>
                      <th className="border-b border-dark-border p-2">Source Row</th>
                      <th className="border-b border-dark-border p-2">Raw Value</th>
                      <th className="border-b border-dark-border p-2">Parsed ISO Date</th>
                      <th className="border-b border-dark-border p-2">Interpretation Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-dark-border">
                    {preview.date_preview_samples.map((ds) => (
                      <tr key={ds.row_index} className="hover:bg-dark-border/20">
                        <td className="p-2 font-mono text-dark-text-muted">#{ds.source_row}</td>
                        <td className="p-2 font-mono text-dark-text-primary">{ds.raw_value || "(empty)"}</td>
                        <td className="p-2 font-mono text-neon-cyan">
                          {ds.parsed_iso || "Requires convention confirmation"}
                        </td>
                        <td className="p-2 text-dark-text-muted">
                          {ds.status === "ambiguous" && ds.interpretations
                            ? `Ambiguous (DD/MM: ${ds.interpretations["DD/MM/YYYY"] || "?"} vs MM/DD: ${ds.interpretations["MM/DD/YYYY"] || "?"})`
                            : ds.status}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Transparency Callout */}
          <div className="rounded-lg border border-neon-cyan/20 bg-neon-cyan/5 p-3 text-xs text-dark-text-muted space-y-1.5">
            <div className="font-semibold text-neon-cyan flex items-center gap-1.5">
              <AlertCircle className="h-4 w-4" /> Data Ingestion &amp; Quality Protection Rules
            </div>
            <p>
              • <strong>Credit notes &amp; negative entries:</strong> Negative amounts are held visibly for credit-note review and are never netted against sales or flipped positive.
            </p>
            <p>
              • <strong>Fiscal-year invoice identity:</strong> Reused invoice numbers across different financial years remain distinct; exact repeats are excluded from revenue totals.
            </p>
            <p>
              • <strong>Formula protection:</strong> Spreadsheet formulas are never executed during import.
            </p>
          </div>

          {/* Sample Rows Preview */}
          <div>
            <h4 className="mb-2 text-xs font-semibold text-dark-text-muted uppercase tracking-wider">
              Source Records Preview (Showing {preview.sample_rows.length} of {preview.total_rows_estimate})
            </h4>
            <div className="overflow-x-auto rounded-lg border border-dark-border">
              <table className="w-full text-left text-xs">
                <thead className="bg-dark-bg text-dark-text-muted">
                  <tr>
                    <th className="border-b border-dark-border p-2">Row</th>
                    {preview.detected_headers.map((h) => (
                      <th key={h} className="border-b border-dark-border p-2">
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-dark-border">
                  {preview.sample_rows.map((r, i) => (
                    <tr key={i} className="hover:bg-dark-border/20">
                      <td className="p-2 font-mono text-dark-text-muted">
                        #{preview.source_row_numbers?.[i] ?? i + 1}
                      </td>
                      {preview.detected_headers.map((h) => (
                        <td key={h} className="p-2 text-dark-text-primary">
                          {r[h] !== undefined ? String(r[h]) : ""}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => setStep("select")}
              disabled={isLoading || isRefreshingPreview}
              className="text-xs"
            >
              <ArrowLeft className="mr-1 h-3.5 w-3.5" /> Back
            </Button>
            <div className="flex items-center gap-2">
              {!isPreviewFresh && (
                <Button
                  type="button"
                  variant="outline"
                  onClick={handleRefreshPreview}
                  disabled={isRefreshingPreview || isLoading}
                  className="text-xs border-neon-amber/50 text-neon-amber"
                >
                  <RefreshCw className={`mr-1 h-3.5 w-3.5 ${isRefreshingPreview ? "animate-spin" : ""}`} />
                  Refresh Preview Required
                </Button>
              )}
              <Button
                type="button"
                onClick={handleConfirmMapping}
                disabled={isLoading || isRefreshingPreview || !isPreviewFresh || mappingConflicts.length > 0}
                className="bg-neon-cyan text-xs font-semibold text-black hover:bg-neon-cyan/90"
              >
                {isLoading ? (
                  <>
                    <Loader2 className="mr-1 h-3.5 w-3.5 animate-spin" />
                    Validating Records...
                  </>
                ) : (
                  <>
                    Process &amp; Validate <ArrowRight className="ml-1 h-3.5 w-3.5" />
                  </>
                )}
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* STEP 3: Quality Audit & Non-Overlapping Reconciliation */}
      {step === "quality" && uploadResult && (
        <div className="space-y-6">
          <div
            className={`rounded-xl border p-5 text-center ${
              uploadResult.is_complete_batch
                ? "border-neon-emerald/30 bg-neon-emerald/10"
                : "border-neon-amber/40 bg-neon-amber/10"
            }`}
          >
            {uploadResult.is_complete_batch ? (
              <CheckCircle2 className="mx-auto h-10 w-10 text-neon-emerald" />
            ) : (
              <AlertTriangle className="mx-auto h-10 w-10 text-neon-amber" />
            )}
            <h3 className="mt-2 text-lg font-bold text-dark-text-primary">
              {uploadResult.status === "failed"
                ? "Batch Stopped / No Accepted Rows"
                : uploadResult.is_complete_batch
                ? "Ingestion Completed"
                : "Partial / Quarantined Batch — Review Required"}
            </h3>
            <p className="text-xs text-dark-text-muted" data-testid="sales-reconciliation-summary">
              {(uploadResult.quality_summary.accepted_rows ?? uploadResult.valid_row_count).toLocaleString()} accepted +{" "}
              {uploadResult.quality_summary.duplicate_transactions.toLocaleString()} duplicate +{" "}
              {(uploadResult.quality_summary.held_rows ?? 0).toLocaleString()} held +{" "}
              {(uploadResult.quality_summary.rejected_rows ?? uploadResult.invalid_row_count).toLocaleString()} rejected ={" "}
              {uploadResult.row_count.toLocaleString()} source rows.
            </p>
            {(uploadResult.quality_summary.malformed_quality_note || uploadResult.quality_summary.duplicate_handling_note) && (
              <div className="mt-2 space-y-0.5 text-[11px] text-dark-text-muted">
                {uploadResult.quality_summary.malformed_quality_note && (
                  <p data-testid="sales-malformed-quality-note">{uploadResult.quality_summary.malformed_quality_note}</p>
                )}
                {uploadResult.quality_summary.duplicate_handling_note && (
                  <p data-testid="sales-duplicate-note">{uploadResult.quality_summary.duplicate_handling_note}</p>
                )}
              </div>
            )}
            {uploadResult.completeness_warning && (
              <p className="mt-2 text-xs font-medium text-neon-amber">
                {uploadResult.completeness_warning}
              </p>
            )}
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
            <div className="rounded-lg border border-dark-border bg-dark-bg p-3">
              <span className="text-xs text-dark-text-muted">Data Quality (Non-Dup)</span>
              <p className="text-xl font-bold text-neon-cyan">
                {uploadResult.quality_summary.malformed_data_quality_pct ?? uploadResult.quality_summary.quality_score}%
              </p>
            </div>
            <div className="rounded-lg border border-dark-border bg-dark-bg p-3">
              <span className="text-xs text-dark-text-muted">Accepted (Counted)</span>
              <p className="text-xl font-bold text-neon-emerald">
                {uploadResult.quality_summary.accepted_rows ?? uploadResult.quality_summary.valid_rows}
              </p>
            </div>
            <div className="rounded-lg border border-dark-border bg-dark-bg p-3">
              <span className="text-xs text-dark-text-muted">Held (For Review)</span>
              <p className="text-xl font-bold text-neon-amber">
                {uploadResult.quality_summary.held_rows ?? 0}
              </p>
            </div>
            <div className="rounded-lg border border-dark-border bg-dark-bg p-3">
              <span className="text-xs text-dark-text-muted">Rejected Rows</span>
              <p className="text-xl font-bold text-neon-rose">
                {uploadResult.quality_summary.rejected_rows ?? uploadResult.quality_summary.invalid_rows}
              </p>
            </div>
            <div className="rounded-lg border border-dark-border bg-dark-bg p-3">
              <span className="text-xs text-dark-text-muted">Duplicates (Audit Only)</span>
              <p className="text-xl font-bold text-dark-text-muted">
                {uploadResult.quality_summary.duplicate_transactions}
              </p>
            </div>
          </div>

          {uploadResult.quality_summary.held_records && uploadResult.quality_summary.held_records.length > 0 && (
            <div>
              <h4 className="mb-2 text-xs font-semibold text-neon-amber uppercase tracking-wider">
                Held Records Requiring Review (Excluded From Totals)
              </h4>
              <div className="max-h-48 overflow-y-auto rounded-lg border border-neon-amber/30">
                <table className="w-full text-left text-xs">
                  <thead className="bg-dark-bg text-dark-text-muted">
                    <tr>
                      <th className="p-2 border-b border-dark-border">Source Row</th>
                      <th className="p-2 border-b border-dark-border">Type</th>
                      <th className="p-2 border-b border-dark-border">Reference</th>
                      <th className="p-2 border-b border-dark-border">Amount</th>
                      <th className="p-2 border-b border-dark-border">Reason</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-dark-border">
                    {uploadResult.quality_summary.held_records.map((hr, i) => (
                      <tr key={i} className="hover:bg-dark-border/20">
                        <td className="p-2 font-mono text-dark-text-muted">#{hr.source_row ?? hr.row_index}</td>
                        <td className="p-2 text-neon-amber">{hr.issue_type}</td>
                        <td className="p-2 text-dark-text-primary">{hr.invoice_id || hr.product_name || "—"}</td>
                        <td className="p-2 font-mono text-dark-text-primary">
                          {hr.total_amount !== undefined && hr.total_amount !== null ? hr.total_amount : "—"}
                        </td>
                        <td className="p-2 text-dark-text-muted">{hr.reason}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {uploadResult.quality_summary.issues.length > 0 && (
            <div>
              <h4 className="mb-2 text-xs font-semibold text-dark-text-muted uppercase tracking-wider">
                Audit Trail (Flagged Warnings &amp; Rejections)
              </h4>
              <div className="max-h-48 overflow-y-auto rounded-lg border border-dark-border">
                <table className="w-full text-left text-xs">
                  <thead className="bg-dark-bg text-dark-text-muted">
                    <tr>
                      <th className="p-2 border-b border-dark-border">Row</th>
                      <th className="p-2 border-b border-dark-border">Type</th>
                      <th className="p-2 border-b border-dark-border">Severity</th>
                      <th className="p-2 border-b border-dark-border">Detail</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-dark-border">
                    {uploadResult.quality_summary.issues.map((iss, i) => (
                      <tr key={i} className="hover:bg-dark-border/20">
                        <td className="p-2 font-mono text-dark-text-muted">#{iss.source_row ?? iss.row_index}</td>
                        <td className="p-2 text-dark-text-primary">{iss.issue_type}</td>
                        <td className="p-2">
                          <span
                            className={`rounded px-1.5 py-0.5 text-[10px] uppercase font-semibold ${
                              iss.severity === "error"
                                ? "bg-neon-rose/20 text-neon-rose"
                                : "bg-neon-amber/20 text-neon-amber"
                            }`}
                          >
                            {iss.severity}
                          </span>
                        </td>
                        <td className="p-2 text-dark-text-muted">{iss.message}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <div className="flex justify-end gap-3 pt-4">
            <Button
              type="button"
              onClick={onSuccess}
              className="bg-neon-emerald text-xs font-semibold text-black hover:bg-neon-emerald/90"
            >
              Done &amp; View Sales Intelligence
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
