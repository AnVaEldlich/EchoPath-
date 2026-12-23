import { useMutation } from "@tanstack/react-query";

import { api, unwrap, type Schemas } from "@/lib/api";

export type AccountExport = Schemas["AccountExportOut"];

export function exportFilename(exportedAt: string): string {
  return `echopath-data-${exportedAt.slice(0, 10)}.json`;
}

/** Fetches the export and hands it to the browser as a JSON file. */
export function useExportData() {
  return useMutation({
    mutationFn: () => unwrap(api.GET("/api/v1/me/export")),
    onSuccess: (data) => {
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = exportFilename(data.exported_at);
      link.click();
      URL.revokeObjectURL(url);
    },
  });
}
