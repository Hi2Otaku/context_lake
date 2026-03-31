import { useQuery } from "@tanstack/react-query";
import { listBlueprints } from "@/lib/api/blueprints";

export function useBlueprints() {
  return useQuery({
    queryKey: ["blueprints"],
    queryFn: () => listBlueprints(),
  });
}
