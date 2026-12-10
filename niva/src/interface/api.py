"""
================================================================================
 NIVA  ·  src/interface/api.py  ·  HTTP + WebSocket API (FastAPI)
================================================================================
 Owner        : @Aashish  (Part 4 · interface)
 Responsibility: Expose the engine and store to the web app, the system test
                and (via /api/offer) the Pipecat voice pipeline.
 Inputs       : HTTP requests, WebSocket connections
 Outputs      : JSON (contracts models via .model_dump(mode="json"))
 Depends on   : src.contracts, src.interface.app (Container), fastapi
 Used by      : src/interface/web (Next.js), scripts/system_test.py, browsers
 Status       : SKELETON. Routes are declared; bodies are TODO(Part4).

 ROUTES
   POST /journeys                       {"lang":"en"}        -> EngineReply   (start a text call)
   POST /journeys/{jid}/turns           {"text":..,"lang":..} -> EngineReply  (one text turn)
   GET  /journeys/active                                      -> [JourneySnapshot]
   GET  /journeys/{jid}/events?after=N                        -> [JourneyEvent]
   POST /journeys/{jid}/alert/ack       {"staff_name":..}     -> JourneySnapshot
   WS   /ws/dashboard   server pushes every TOPIC_DASHBOARD message as JSON
   POST /api/offer      WebRTC SDP offer -> answer (voice; see voice_pipeline.py)
   GET  /healthz                                              -> {"ok":true,"contract":VERSION}

 ERROR MAPPING (contracts errors -> HTTP)
   NotFound -> 404 · InvalidInput -> 422 · SlotTaken -> 409 · anything else -> 500
   Body always {"error": e.code, "message": str(e)}.
================================================================================
"""
from __future__ import annotations

import asyncio
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from src.contracts import CONTRACT_VERSION, TOPIC_DASHBOARD, Lang
from src.interface.app import Container, build


class StartBody(BaseModel):
    lang: Lang = Lang.EN


class TurnBody(BaseModel):
    text: str
    lang: Lang = Lang.EN


class AckBody(BaseModel):
    staff_name: str


def create_app(container: Container | None = None) -> FastAPI:
    c = container or build()
    app = FastAPI(title="Niva API", version=CONTRACT_VERSION)

    @app.get("/healthz")
    def healthz() -> dict[str, Any]:
        return {"ok": True, "contract": CONTRACT_VERSION}

    @app.post("/journeys")
    def start(body: StartBody) -> dict[str, Any]:
        """TODO(Part4): return c.engine.start_journey(body.lang).model_dump(mode="json")"""
        raise NotImplementedError("Part 4 @Aashish: POST /journeys")

    @app.post("/journeys/{jid}/turns")
    def turn(jid: str, body: TurnBody) -> dict[str, Any]:
        """TODO(Part4): build contracts.Utterance(journey_id=jid, text=body.text,
        lang=body.lang, ts_ms=c.clock.now_ms(), source="text"), call
        c.engine.handle(), return the reply as JSON. Map errors per the table."""
        raise NotImplementedError("Part 4 @Aashish: POST /journeys/{jid}/turns")

    @app.get("/journeys/active")
    def active() -> list[dict[str, Any]]:
        raise NotImplementedError("Part 4 @Aashish: GET /journeys/active")

    @app.get("/journeys/{jid}/events")
    def events(jid: str, after: int = 0) -> list[dict[str, Any]]:
        raise NotImplementedError("Part 4 @Aashish: GET /journeys/{jid}/events")

    @app.post("/journeys/{jid}/alert/ack")
    def ack(jid: str, body: AckBody) -> dict[str, Any]:
        raise NotImplementedError("Part 4 @Aashish: POST /journeys/{jid}/alert/ack")

    @app.websocket("/ws/dashboard")
    async def dashboard_ws(ws: WebSocket) -> None:
        """TODO(Part4) bridge the THREAD world (bus callbacks) to the ASYNC world:
          await ws.accept()
          loop = asyncio.get_running_loop(); q: asyncio.Queue = asyncio.Queue(maxsize=1000)
          unsub = c.bus.subscribe(TOPIC_DASHBOARD,
                     lambda m: loop.call_soon_threadsafe(q.put_nowait, m))
          send a snapshot first: [s.model_dump(mode="json") for s in c.store.active()]
          then loop: await ws.send_json(await q.get())
          finally: unsub()
        Edge cases: slow browser -> queue full -> drop the connection (the page
        reconnects and re-reads /journeys/active). WebSocketDisconnect -> unsub."""
        _ = (asyncio, WebSocketDisconnect, TOPIC_DASHBOARD)
        raise NotImplementedError("Part 4 @Aashish: WS /ws/dashboard")

    @app.post("/api/offer")
    async def offer(body: dict[str, Any]) -> dict[str, Any]:
        """TODO(Part4): hand the SDP offer to voice_pipeline.handle_offer(c, body)."""
        raise NotImplementedError("Part 4 @Aashish: POST /api/offer")

    return app


# Run with the factory flag so nothing is built at import time:
#   uvicorn src.interface.api:create_app --factory --reload --port 8000

# ──────────────────────────────────────────────────────────────────────────────
# AI CODING AGENT PROMPT  (paste this file + src/contracts.py + src/interface/app.py)
# ──────────────────────────────────────────────────────────────────────────────
# You are helping @Aashish implement the FastAPI routes in
# src/interface/api.py for Niva. Keep every route path and body model exactly
# as declared. Rules: return contracts models via .model_dump(mode="json");
# add one exception handler that maps contracts errors to HTTP per the ERROR
# MAPPING table; the WebSocket must bridge thread callbacks to asyncio with
# loop.call_soon_threadsafe and always unsubscribe; engine.handle() is
# synchronous, so call it with `await asyncio.to_thread(...)` if you make a
# route async. Import only src.contracts and src.interface.*.
