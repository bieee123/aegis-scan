export type ScanProfile = "quick" | "standard";

export type ThemeMode = "light" | "dark" | "system";

export type LocaleCode = "en" | "id" | "zh";

export type ScanStatus =
  | "QUEUED"
  | "INITIALIZING"
  | "RECON"
  | "SCANNING"
  | "ANALYZING"
  | "GENERATING_REPORT"
  | "COMPLETED"
  | "COMPLETED_WITH_WARNINGS"
  | "FAILED"
  | "CANCELLED";

export const TERMINAL_STATUSES: ScanStatus[] = [
  "COMPLETED",
  "COMPLETED_WITH_WARNINGS",
  "FAILED",
  "CANCELLED",
];

export interface ReconTeaser {
  url?: string;
  final_url?: string;
  status_code?: number;
  server?: string;
  title?: string;
  content_type?: string;
  response_time_ms?: number;
  technologies?: string[];
}

export interface ScanPreview {
  id: number;
  target_id: number;
  profile: ScanProfile;
  status: ScanStatus;
  security_score: number | null;
  ai_mode: string | null;
  recon_teaser: ReconTeaser | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface ScanOut {
  id: number;
  target_id: number;
  user_id: number | null;
  anonymous_session_id: string | null;
  profile: ScanProfile;
  status: ScanStatus;
  security_score: number | null;
  ai_mode: string | null;
  ai_model_requested: string | null;
  ai_provider_requested: string | null;
  ai_key_source: string | null;
  recon: Record<string, unknown> | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface FindingPreview {
  id: number;
  scan_id: number;
  fingerprint: string;
  title: string;
  category: string;
  severity: string;
  confidence: string;
  source: string;
  cvss_score: number | null;
  cvss_vector: string | null;
  created_at: string;
}

export interface FindingOut extends FindingPreview {
  description: string | null;
  impact: string | null;
  evidence: Record<string, unknown> | null;
  remediation: string | null;
}

export interface StageEntry {
  stage: string;
  status: "done" | "running" | "pending";
}

export interface ScanJobOut {
  id: number;
  scan_id: number;
  status: string;
  progress: number;
  current_stage: string | null;
  stages: StageEntry[] | null;
  message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface UserOut {
  id: number;
  email: string;
  name: string | null;
  role: string;
  theme: ThemeMode;
  locale: LocaleCode;
  created_at: string;
}

export interface TokenOut {
  access_token: string;
  token_type: string;
  user: UserOut;
}

export interface ClaimResult {
  claimed_scan_ids: number[];
  remaining_anonymous: number;
}

export type ChatRole = "user" | "assistant" | "error" | "result";

export interface ChatMessage {
  id: number;
  role: ChatRole;
  text: string | null;
  status: string | null;
  scan_id: number | null;
  created_at: string;
}

export interface TargetOut {
  id: number;
  project_id: number;
  url: string;
  hostname: string;
  authorization_confirmed: boolean;
  created_at: string;
  updated_at: string;
}

export interface AiStatusOut {
  scan_id: number;
  status: string | null;
  findings_analyzed: number;
  summary: boolean;
  providers: string[];
}

export interface AiAnalysisOut {
  id: number;
  scan_id: number | null;
  finding_id: number | null;
  analysis_type: string;
  provider: string;
  model: string | null;
  prompt_version: string;
  summary: string | null;
  impact: string | null;
  technical_analysis: string | null;
  remediation: string | null;
  priority: string | null;
  created_at: string;
}

export interface FullReport {
  scan_id: number;
  status: ScanStatus;
  security_score: number | null;
  recon: Record<string, unknown> | null;
  ai: AiStatusOut;
  ai_analyses: AiAnalysisOut[];
  findings: FindingOut[];
}

export interface PreviewReport {
  scan: ScanPreview;
  findings: FindingPreview[];
}

export interface AiConfigStatus {
  enabled: boolean;
  provider_order: string[];
  max_retries: number;
  timeout_seconds: number;
  max_tokens: number;
  prompt_versions: string;
}

export interface ProviderUsageOut {
  id: number;
  provider: string;
  model: string | null;
  requests: number;
  successes: number;
  failures: number;
  rate_limit_hits: number;
  tokens_used: number;
  date: string;
}

export interface FreeModelOption {
  provider: string;
  model: string;
}

export interface ByokProviderModels {
  provider: string;
  models: string[];
}

export interface AiModelCatalog {
  free: FreeModelOption[];
  byok: ByokProviderModels[];
  free_quota: { used: number; limit: number };
  my_keys?: string[];
}
