import type { ScanPreview } from "@/lib/types";

const SEVERITY_STYLES: Record<string, string> = {
  critical: "bg-red-100 text-red-800 border-red-200",
  high: "bg-orange-100 text-orange-800 border-orange-200",
  medium: "bg-amber-100 text-amber-800 border-amber-200",
  low: "bg-yellow-100 text-yellow-800 border-yellow-200",
  info: "bg-sky-100 text-sky-800 border-sky-200",
};

export function severityClass(severity: string): string {
  return (
    SEVERITY_STYLES[severity.toLowerCase()] ||
    "bg-gray-100 text-gray-800 border-gray-200"
  );
}

export function severityColor(severity: string): string {
  switch (severity.toLowerCase()) {
    case "critical":
      return "#dc2626";
    case "high":
      return "#ea580c";
    case "medium":
      return "#d97706";
    case "low":
      return "#ca8a04";
    case "info":
      return "#0284c7";
    default:
      return "#6b7280";
  }
}

export function scoreColor(score: number | null | undefined): string {
  if (score == null) return "#6b7280";
  if (score >= 80) return "#16a34a";
  if (score >= 60) return "#65a30d";
  if (score >= 40) return "#d97706";
  return "#dc2626";
}

export function scoreLabel(score: number | null | undefined): string {
  if (score == null) return "N/A";
  if (score >= 80) return "Good";
  if (score >= 60) return "Fair";
  if (score >= 40) return "Weak";
  return "Critical";
}

export function formatRelative(dateIso: string | null): string {
  if (!dateIso) return "—";
  const date = new Date(dateIso);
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
  return new Date(dateIso).toLocaleString();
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
    const created = new Date(s.created_at);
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
