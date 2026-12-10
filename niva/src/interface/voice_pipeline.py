"""
================================================================================
 NIVA  ·  src/interface/voice_pipeline.py  ·  READY-MADE COMPONENT: Pipecat
================================================================================
 Owner        : @Aashish  (Part 4 · interface)  -- wires in the ready-made component
 Responsibility: Plug the open-source Pipecat voice pipeline in front of OUR
                engine: browser mic -> WebRTC -> streaming STT -> NivaBrain
                (our engine) -> streaming TTS -> browser speaker.
 Inputs       : WebRTC SDP offer from the browser (POST /api/offer)
 Outputs      : SDP answer; then live audio both ways
 Depends on   : src.contracts, src.interface.app.Container, pipecat-ai
 Status       : SKELETON. Implement handle_offer() and NivaBrain.process_frame().

 WHAT WE TAKE FROM PIPECAT vs WHAT WE BUILD (the "Build Your Own X" line)
   Pipecat (ready-made): WebRTC transport, audio frames, VAD + barge-in,
                         streaming STT/TTS service adapters.
   We build           : everything that decides what Niva SAYS: safety rules,
                         state machine, tools, persistence. Pipecat's own LLM
                         service is deliberately NOT used; NivaBrain replaces it,
                         so the emergency path never waits for an LLM.

   transport.input() -> stt -> NivaBrain -> tts -> transport.output()
          audio        TranscriptionFrame   TTSSpeakFrame     audio

 VERSION WARNING: Pipecat moves fast and import paths have changed between
 releases. Pin the version in requirements.txt on Day 1, then check every
 import below against docs.pipecat.ai for THAT version. Imports are inside
 functions so the rest of the repo works without pipecat installed.
================================================================================
"""
from __future__ import annotations

import asyncio
from typing import Any

from src.contracts import Lang, Utterance
from src.interface.app import Container


def make_brain(container: Container, journey_id: str, lang: Lang) -> Any:
    """Build the custom FrameProcessor that hands final transcripts to our engine."""
    from pipecat.frames.frames import EndFrame, TranscriptionFrame, TTSSpeakFrame
    from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

    class NivaBrain(FrameProcessor):
        async def process_frame(self, frame: Any, direction: FrameDirection) -> None:
            """TODO(Part4):
              await super().process_frame(frame, direction)      # REQUIRED first line
              if isinstance(frame, TranscriptionFrame) and frame.text.strip():
                  utt = Utterance(journey_id=journey_id, text=frame.text, lang=lang,
                                  ts_ms=container.clock.now_ms(), source="voice")
                  reply = await asyncio.to_thread(container.engine.handle, utt)
                  #           ^ engine is sync; never block the audio event loop
                  await self.push_frame(TTSSpeakFrame(reply.say))
                  if reply.end_call: await self.push_frame(EndFrame())
              else:
                  await self.push_frame(frame, direction)        # pass everything else through
            Edge cases: interim transcripts (InterimTranscriptionFrame) are
            ignored; only finals drive turns. If engine.handle raises, speak the
            "handoff" line rather than going silent."""
            _ = (asyncio, EndFrame, TranscriptionFrame, TTSSpeakFrame)
            raise NotImplementedError("Part 4 @Aashish: NivaBrain.process_frame")

    return NivaBrain()


async def handle_offer(container: Container, offer: dict[str, Any]) -> dict[str, Any]:
    """Answer a browser's WebRTC offer and start a pipeline for that call.

    TODO(Part4), following the Pipecat SmallWebRTC example for your pinned version:
      1. conn = SmallWebRTCConnection(ice_servers=[...]); await conn.initialize(sdp=offer["sdp"], type=offer["type"])
      2. transport = SmallWebRTCTransport(webrtc_connection=conn, params=TransportParams(
             audio_in_enabled=True, audio_out_enabled=True, vad_analyzer=SileroVADAnalyzer()))
      3. stt = <Indic-capable streaming STT service>, tts = <TTS service>
         (keys from env; pick per the perk credits; see ARCHITECTURE.md "Stack")
      4. first = container.engine.start_journey(lang)
      5. pipeline = Pipeline([transport.input(), stt, make_brain(container, first.journey_id, lang),
                              tts, transport.output()])
         task = PipelineTask(pipeline, params=PipelineParams(allow_interruptions=True))
      6. on client connected: await task.queue_frames([TTSSpeakFrame(first.say)])
      7. asyncio.create_task(PipelineRunner().run(task)); return conn.get_answer()
    Failure modes: STT/TTS key missing -> fail fast with a clear 500 message;
    caller hangs up -> pipeline ends -> append JOURNEY_ENDED via the engine.
    """
    raise NotImplementedError("Part 4 @Aashish: voice_pipeline.handle_offer")

# ──────────────────────────────────────────────────────────────────────────────
# AI CODING AGENT PROMPT  (paste this file + src/contracts.py + src/interface/app.py)
# ──────────────────────────────────────────────────────────────────────────────
# You are helping @Aashish wire the Pipecat voice framework into Niva in
# src/interface/voice_pipeline.py. My installed version is pipecat-ai==<X.Y.Z>;
# use import paths valid for exactly that version (check docs.pipecat.ai).
# Implement NivaBrain.process_frame() and handle_offer() per their TODOs.
# Hard rules: do NOT add Pipecat's LLM service or context aggregators; our
# engine (container.engine.handle) is the only brain. Call it with
# asyncio.to_thread. Always call super().process_frame first and forward
# non-transcript frames. Enable interruptions (barge-in) with Silero VAD.
# Use SmallWebRTCTransport for the browser demo. Import only src.contracts,
# src.interface.app and pipecat. Then list the env vars I need and a 5-step
# manual test with the browser.
