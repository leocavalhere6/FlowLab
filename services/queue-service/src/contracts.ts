// Internal event and message job contracts.

export interface CampaignDispatchEvent {
  event_id: string;
  event_type: "campaign.dispatch_requested.v1";
  workspace_id: string;
  aggregate_id: string;
  correlation_id: string;
  occurred_at: string;
  payload: {
    campaign_id: string;
    workspace_id: string;
    message_ids: string[];
  };
}

export interface MessageJob {
  job_id: string;
  workspace_id: string;
  campaign_id: string;
  message_id: string;
  correlation_id: string;
}

const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

export function isUuid(value: unknown): value is string {
  return typeof value === "string" && UUID_PATTERN.test(value);
}

export function parseCampaignDispatchEvent(value: unknown): CampaignDispatchEvent | null {
  if (!isRecord(value) || !isRecord(value.payload)) return null;
  const payload = value.payload;
  if (
    value.event_type !== "campaign.dispatch_requested.v1" ||
    !isUuid(value.event_id) ||
    !isUuid(value.workspace_id) ||
    !isUuid(value.aggregate_id) ||
    !isUuid(value.correlation_id) ||
    typeof value.occurred_at !== "string" ||
    Number.isNaN(Date.parse(value.occurred_at)) ||
    !isUuid(payload.campaign_id) ||
    payload.campaign_id !== value.aggregate_id ||
    payload.workspace_id !== value.workspace_id ||
    !Array.isArray(payload.message_ids) ||
    payload.message_ids.length === 0 ||
    payload.message_ids.length > 1000 ||
    !payload.message_ids.every(isUuid) ||
    new Set(payload.message_ids).size !== payload.message_ids.length
  ) {
    return null;
  }
  return value as unknown as CampaignDispatchEvent;
}
