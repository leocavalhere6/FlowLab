export type Role = "OWNER" | "ADMIN" | "OPERATOR" | "VIEWER" | "GUEST";
export type ChannelStatus = "CONNECTED" | "DISCONNECTED" | "DEGRADED" | "ERROR";
export type ConsentAction = "GRANTED" | "REVOKED";
export type TemplateStatus = "DRAFT" | "ACTIVE" | "ARCHIVED";
export type CampaignStatus = "DRAFT" | "SCHEDULED" | "QUEUED" | "PROCESSING" | "COMPLETED" | "PARTIALLY_COMPLETED" | "FAILED" | "CANCELLED";

export interface User {
  id: string;
  email: string;
  display_name: string;
  created_at: string;
}

export interface WorkspaceSummary {
  id: string;
  name: string;
  role: Role;
}

export interface Workspace extends WorkspaceSummary {
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
  workspace: WorkspaceSummary;
}

export interface MeResponse {
  user: User;
  workspaces: WorkspaceSummary[];
}

export interface SessionView {
  user: User;
  workspace: WorkspaceSummary;
  workspaces: WorkspaceSummary[];
}

export interface Channel {
  id: string;
  workspace_id: string;
  name: string;
  provider: "SANDBOX";
  external_reference: string;
  status: ChannelStatus;
  is_active: boolean;
  last_health_check_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface Contact {
  id: string;
  workspace_id: string;
  display_name: string;
  contact_reference: string;
  tags: string[];
  metadata: Record<string, string | number | boolean | null>;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Template {
  id: string;
  workspace_id: string;
  name: string;
  purpose: string;
  body: string;
  allowed_variables: string[];
  status: TemplateStatus;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface CampaignRecipient {
  contact_id: string;
  contact_name: string;
  eligibility_status: "ELIGIBLE" | "EXCLUDED_NO_CONSENT" | "EXCLUDED_INACTIVE";
  message_status: string | null;
}

export interface Campaign {
  id: string;
  workspace_id: string;
  name: string;
  channel_id: string;
  template_id: string;
  status: CampaignStatus;
  selected_count: number;
  eligible_count: number;
  excluded_count: number;
  created_at: string;
  dispatched_at: string | null;
  cancelled_at: string | null;
  recipients?: CampaignRecipient[];
}

export interface ConsentEvent {
  id: string;
  contact_id: string;
  channel_type: string;
  purpose: string;
  action: ConsentAction;
  source: string;
  evidence_reference: string | null;
  occurred_at: string;
}

export interface ConsentStatusItem {
  channel_type: string;
  purpose: string;
  action: ConsentAction;
  occurred_at: string;
  valid: boolean;
}

export interface ConsentHistory {
  events: ConsentEvent[];
  current: ConsentStatusItem[];
}

export interface DashboardSummary {
  simulation: boolean;
  workspace_id: string;
  workspace_name: string;
  role: Role;
  channels: Record<ChannelStatus, number>;
  channels_total: number;
  contacts_total: number;
  contacts_active: number;
  consents_valid: number;
  jobs: { waiting: number; active: number; completed: number; failed: number };
  worker_available: boolean;
  recent_failures: { message_id: string; attempt_number: number; error_code: string | null; occurred_at: string }[];
}
