/* ============================================================================
 * NIVA · src/interface/web/app/call/page.tsx · PATIENT CALL PAGE (route "/call")
 * ----------------------------------------------------------------------------
 * Owner     : @Aashish (Part 4)  ·  ready-made component: Pipecat client SDK
 * Inputs    : microphone; POST /api/offer on the backend (SmallWebRTC signalling)
 * Outputs   : two-way audio with Niva; live captions if transcripts arrive
 * Status    : SKELETON
 *
 * WHAT TO BUILD:
 *  1. Language picker (English / हिन्दी / ಕನ್ನಡ) and one big "Talk to Niva" button.
 *  2. On click: new PipecatClient({ transport: new SmallWebRTCTransport(...) }),
 *     connect to `${API}/api/offer`, enable mic. Check the exact constructor
 *     options in the docs for the version you pinned in package.json.
 *  3. States: idle -> connecting -> live (pulsing ring) -> ended. "Hang up" button.
 *  4. Mic permission denied -> plain-language message + "type instead" link
 *     that uses POST /journeys + /turns (text fallback; also the demo fallback
 *     if venue Wi-Fi blocks WebRTC).
 * ==========================================================================*/
"use client";

export default function CallPage() {
  // TODO(Part4): implement steps 1-4.
  return <main style={{ padding: 24 }}><h1>Talk to Niva</h1><p>TODO(Part4)</p></main>;
}

/* AI CODING AGENT PROMPT: implement this page with @pipecat-ai/client-js and
 * @pipecat-ai/small-webrtc-transport at the versions in package.json (check
 * docs.pipecat.ai for the matching API). Keep the text fallback working with no
 * WebRTC at all. Large touch targets; works on a phone browser. */
