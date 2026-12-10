/* ============================================================================
 * NIVA · src/interface/web/app/page.tsx · STAFF DASHBOARD (route "/")
 * ----------------------------------------------------------------------------
 * Owner     : @Aashish (Part 4) · screen design by @Adiraj (docs/design/SCREENS.md)
 * Inputs    : GET /journeys/active on load + live events from /ws/dashboard
 * Outputs   : a live list of calls; emergency banner with "I'm on it" button
 * Status    : SKELETON
 *
 * WHAT TO BUILD (in this order, each step demo-able):
 *  1. Table of active journeys: state, kind, tier badge, phone (masked: last 4
 *     digits), turns, "updated 3s ago". Sort: EMERGENCY first, then newest.
 *  2. Live updates: on each WS event, re-fetch that journey's row (simple and
 *     correct) rather than patching state by hand.
 *  3. Emergency banner: full-width red bar for any journey with alert_id and no
 *     alert_acknowledged_by. Shows the caller's own words + category + location
 *     (never a diagnosis). Button "I'm on it" -> acknowledgeAlert(jid, staffName).
 *     Play a short sound once per new alert (browsers need one user click on the
 *     page first before audio can play: add a "Start shift" button).
 *  4. Click a row -> side panel with the event timeline (GET /journeys/{jid}/events).
 * Edge cases: WS drops (show "reconnecting..." pill), empty state ("No active calls").
 * ==========================================================================*/
"use client";

export default function Dashboard() {
  // TODO(Part4): useEffect -> fetchActive(); connectDashboard(...); render steps 1-4.
  return <main style={{ padding: 24 }}><h1>Niva · Reception dashboard</h1><p>TODO(Part4)</p></main>;
}

/* AI CODING AGENT PROMPT: implement this page per the numbered list above using
 * React hooks and lib/api.ts only (no UI library needed; inline styles or one CSS
 * module). Keep the emergency banner rules exactly: caller's words + category +
 * location, never a condition. Make it keyboard-accessible and readable at 1 m. */
