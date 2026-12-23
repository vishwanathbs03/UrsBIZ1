/**
 * Centralised TanStack Query keys for the dashboard's
 * five upstream payloads plus the action-board pair.
 *
 * Why centralise: when we add mutation / invalidation
 * later ("Refresh" button → invalidate these), having one
 * source of truth prevents drift between the keys used
 * to read and the keys used to invalidate.
 */

export const queryKeys = {
  // Per-business analytical payloads (scoped by activeBusinessId).
  intelligence: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "intelligence", businessId ?? null] as const)
      : (["business", "intelligence"] as const),
  intelligenceFull: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "intelligence-full", businessId ?? null] as const)
      : (["business", "intelligence-full"] as const),
  scores: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "scores", businessId ?? null] as const)
      : (["business", "scores"] as const),
  dna: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "dna", businessId ?? null] as const)
      : (["business", "dna"] as const),
  rules: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "rules", businessId ?? null] as const)
      : (["business", "rules"] as const),
  decision: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "decision", businessId ?? null] as const)
      : (["business", "decision"] as const),
  // The bundled "dashboard" namespace — handy for the
  // "Refresh" button which invalidates everything at once.
  dashboardAll: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "dashboard", businessId ?? null] as const)
      : (["business", "dashboard"] as const),
  actionBoardAll: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "action-board", businessId ?? null] as const)
      : (["business", "action-board"] as const),
  // Analytics page payloads.
  twin: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "twin", businessId ?? null] as const)
      : (["business", "twin"] as const),
  roadmap: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "roadmap", businessId ?? null] as const)
      : (["business", "roadmap"] as const),
  recommendations: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "recommendations", businessId ?? null] as const)
      : (["business", "recommendations"] as const),
  dashboardRecommendations: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "dashboard-recommendations", businessId ?? null] as const)
      : (["business", "dashboard-recommendations"] as const),
  governmentSchemes: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "government-schemes", businessId ?? null] as const)
      : (["business", "government-schemes"] as const),
  analyticsAll: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "analytics", businessId ?? null] as const)
      : (["business", "analytics"] as const),
  // Advisor (Sprint 7 Part 5 & Sprint 12).
  advisor: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "advisor", businessId ?? null] as const)
      : (["business", "advisor"] as const),
  advisorAggregate: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "advisor-aggregate", businessId ?? null] as const)
      : (["business", "advisor-aggregate"] as const),
  // Weekly Cash Review (R22-R36).
  weeklyCashReview: (businessId?: number | null) =>
    businessId !== undefined
      ? (["weekly-cash-review", businessId ?? null] as const)
      : (["weekly-cash-review"] as const),
  weeklyCashInvoices: (businessId?: number | null) =>
    businessId !== undefined
      ? (["weekly-cash-invoices", businessId ?? null] as const)
      : (["weekly-cash-invoices"] as const),
  weeklyCashObligations: (businessId?: number | null) =>
    businessId !== undefined
      ? (["weekly-cash-obligations", businessId ?? null] as const)
      : (["weekly-cash-obligations"] as const),
  weeklyCashAllocations: (businessId?: number | null) =>
    businessId !== undefined
      ? (["weekly-cash-allocations", businessId ?? null] as const)
      : (["weekly-cash-allocations"] as const),
  weeklyCashFollowUps: (businessId?: number | null) =>
    businessId !== undefined
      ? (["weekly-cash-followups", businessId ?? null] as const)
      : (["weekly-cash-followups"] as const),
  weeklyCashOutcomes: (businessId?: number | null) =>
    businessId !== undefined
      ? (["weekly-cash-outcomes", businessId ?? null] as const)
      : (["weekly-cash-outcomes"] as const),
  weeklyCashHandover: (businessId?: number | null) =>
    businessId !== undefined
      ? (["weekly-cash-handover", businessId ?? null] as const)
      : (["weekly-cash-handover"] as const),
  // Business Digital Twin profile (Sprint 8 — business CRUD hook).
  business: (businessId?: number | null) =>
    businessId !== undefined
      ? (["business", "profile", businessId ?? null] as const)
      : (["business", "profile"] as const),
  // Sprint 23 — every business the user owns (the profile panel
  // primary data source). Invalidated on add / delete / switch
  // because the list shape and the active id both change.
  businesses: () => ["business", "list"] as const,
};
