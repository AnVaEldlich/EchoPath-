import { useQuery } from "@tanstack/react-query";

import { api, unwrap } from "@/lib/api";

export function useHealth() {
  return useQuery({
    queryKey: ["system", "health"],
    queryFn: () => unwrap(api.GET("/api/v1/health")),
    refetchInterval: 10_000,
  });
}
