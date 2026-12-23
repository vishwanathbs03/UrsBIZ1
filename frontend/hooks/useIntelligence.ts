import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@/hooks/use-auth";
import { queryKeys } from "@/lib/query-keys";
import { intelligenceService } from "@/services/intelligence-service";
import type { IntelligenceResponse } from "@/types/dashboard";

export function useIntelligence() {
  const { user } = useAuth();
  const activeBusinessId = user?.active_business_id ?? null;
  return useQuery<IntelligenceResponse, Error>({
    queryKey: queryKeys.intelligenceFull(activeBusinessId),
    queryFn: () => intelligenceService.fetchFullIntelligence(),
    enabled: Boolean(user),
    staleTime: 1000 * 60 * 5,
    retry: 1,
  });
}
