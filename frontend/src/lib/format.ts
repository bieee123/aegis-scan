import type { ScanPreview } from "@/lib/types";

const SEVERITY_STYLES: Record<string, string> = {
  critical: "bg-red-100 text-red-800 border-red-200 dark:bg-red-500/15 dark:text-red-300 dark:border-red-500/30",
  high: "bg-orange-100 text-orange-800 border-orange-200 dark:bg-orange-500/15 dark:text-orange-300 dark:border-orange-500/30",
  medium: "bg-amber-100 text-amber-800 border-amber-200 dark:bg-amber-500/15 dark:text-amber-300 dark:border-amber-500/30",
  low: "bg-yellow-100 text-yellow-800 border-yellow-200 dark:bg-yellow-500/15 dark:text-yellow-300 dark:border-yellow-500/30",
  info: "bg-sky-100 text-sky-800 border-sky-200 dark:bg-sky-500/15 dark:text-sky-300 dark:border-sky-500/30",
};

export function severityClass(severity: string): string {
  return (
    SEVERITY_STYLES[severity.toLowerCase()] ||
    "bg-gray-100 text-gray-800 border-gray-200 dark:bg-muted dark:text-muted-foreground dark:border-border"
  );
}

export function severityColor(severity: string): string {
  switch (severity.toLowerCase()) {
    case "critical":
      return "#ef4444";
    case "high":
      return "#f97316";
    case "medium":
      return "#f59e0b";
    case "low":
      return "#eab308";
    case "info":
      return "#0ea5e9";
    default:
      return "#64748b";
  }
}

export function scoreColor(score: number | null | undefined): string {
  if (score == null) return "#64748b";
  if (score >= 80) return "#22c55e";
  if (score >= 60) return "#84cc16";
  if (score >= 40) return "#f59e0b";
  return "#ef4444";
}

export function scoreLabel(score: number | null | undefined): string {
  if (score == null) return "N/A";
  if (score >= 80) return "Good";
  if (score >= 60) return "Fair";
  if (score >= 40) return "Weak";
  return "Critical";
}

export function parseApiDate(dateIso: string | null): Date | null {
  if (!dateIso) return null;
  const hasZone = /(?:Z|[+-]\d{2}:?\d{2})$/.test(dateIso);
  return new Date(hasZone ? dateIso : `${dateIso}Z`);
}

export function formatRelative(dateIso: string | null): string {
  if (!dateIso) return "—";
  const date = parseApiDate(dateIso);
  if (!date || Number.isNaN(date.getTime())) return "—";
  const diffMs = Date.now() - date.getTime();
  const mins = Math.floor(diffMs / 60_000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  if (days < 7) return `${days}d ago`;
  return date.toLocaleDateString();
}

export function formatDateTime(dateIso: string | null): string {
  if (!dateIso) return "—";
  const date = parseApiDate(dateIso);
  if (!date || Number.isNaN(date.getTime())) return "—";
  return date.toLocaleString();
}

export function formatUrlPreview(url: string | undefined): string {
  if (!url) return "unknown target";
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

export function groupByDate(scans: ScanPreview[]) {
  const now = new Date();
  const startToday = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const start7 = new Date(startToday);
  start7.setDate(start7.getDate() - 7);

  const today: ScanPreview[] = [];
  const week: ScanPreview[] = [];
  const older: ScanPreview[] = [];

  for (const s of scans) {
    const created = parseApiDate(s.created_at);
    if (!created) continue;
    if (created >= startToday) today.push(s);
    else if (created >= start7) week.push(s);
    else older.push(s);
  }
  return [
    { label: "Today", items: today },
    { label: "Previous 7 Days", items: week },
    { label: "Older", items: older },
  ];
}

export const STAGE_LABELS: Record<string, string> = {
  target_validation: "Validating target",
  recon: "Running reconnaissance",
  scanning: "Scanning for vulnerabilities",
  analyzing: "Analyzing findings",
  report_generation: "Generating report",
};

export const PROGRESS_BY_STAGE: Record<string, number> = {
  target_validation: 5,
  recon: 25,
  scanning: 60,
  analyzing: 85,
  report_generation: 95,
};

export function stageLabel(stage: string): string {
  return STAGE_LABELS[stage] || stage.replace(/_/g, " ");
}
