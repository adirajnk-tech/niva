/* ============================================================================
 * NIVA · src/interface/web/lib/api.ts · Typed client for the FastAPI backend
 * ----------------------------------------------------------------------------
 * Owner     : @Aashish (Part 4 · interface)
 * Inputs    : NEXT_PUBLIC_API_URL (default http://localhost:8000)
 * Outputs   : typed fetch helpers + a reconnecting dashboard WebSocket
 * Contract  : these TS types MIRROR src/contracts.py. When contracts.py changes,
 *             regenerate them (see PROMPTS.md, "Sync TS types") in the same PR.
 * Status    : SKELETON (types complete, functions TODO(Part4))
 * ==========================================================================*/

export const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Tier = 0 | 1 | 2 | 3; // ROUTINE, PRIORITY, URGENT, EMERGENCY
export type JourneyState =
  | "greeting" | "identifying" | "collecting" | "offering_slots" | "confirming"
  | "booked" | "rescheduled" | "fast_track" | "handed_off" | "ended";

export interface JourneySnapshot {
  journey_id: string;
  kind: "unknown" | "new_booking" | "reschedule" | "emergency";
  state: JourneyState;
  tier: Tier;
  lang: "en" | "hi" | "kn";
  collected: Record<string, string>;
  alert_id: string | null;
  alert_acknowledged_by: string | null;
  last_seq: number;
  updated_ts_ms: number;
  turns: number;
}

export interface JourneyEvent {
  seq: number; journey_id: string; ts_ms: number;
  type: string; actor: "caller" | "niva" | "staff" | "system";
  payload: Record<string, unknown>;
}

/** TODO(Part4): GET /journeys/active. Throw on non-2xx with the {error,message} body. */
export async function fetchActive(): Promise<JourneySnapshot[]> {
  throw new Error("Part 4 @Aashish: fetchActive");
}

/** TODO(Part4): POST /journeys/{jid}/alert/ack {staff_name}. */
export async function acknowledgeAlert(jid: string, staffName: string): Promise<JourneySnapshot> {
  throw new Error("Part 4 @Aashish: acknowledgeAlert");
}

/** TODO(Part4): open ws(s)://.../ws/dashboard; call onEvent for each message;
 *  on close, wait 1s, 2s, 4s (max 10s) and reconnect, then call onReconnect so
 *  the page re-fetches /journeys/active (messages sent while offline are lost:
 *  the REST snapshot is the source of truth, the socket is only a live feed). */
export function connectDashboard(onEvent: (e: JourneyEvent) => void, onReconnect: () => void): () => void {
  throw new Error("Part 4 @Aashish: connectDashboard");
}

/* AI CODING AGENT PROMPT: implement the three TODO(Part4) functions with plain
 * fetch/WebSocket (no extra libraries), keeping these exact signatures and the
 * types mirrored from src/contracts.py. Add exponential backoff as described. */
