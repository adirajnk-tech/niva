"""
================================================================================
 NIVA  ·  src/interface/text_cli.py  ·  Terminal harness (talk to Niva by typing)
================================================================================
 Owner        : @Aashish  (Part 4 · interface)
 Responsibility: Drive the real engine + real storage with typed text, no
                audio, no browser. Every teammate uses this daily.
 Inputs       : stdin lines · Outputs: Niva's replies + state/tier/timings
 Depends on   : src.contracts, src.interface.app
 Status       : COMPLETE.   Run:  make cli   (or: python -m src.interface.text_cli --lang hi)
================================================================================
"""
from __future__ import annotations

import argparse

from src.contracts import Lang, Utterance
from src.interface.app import build


def main() -> None:
    ap = argparse.ArgumentParser(description="Talk to Niva in the terminal")
    ap.add_argument("--lang", default="en", choices=[l.value for l in Lang])
    ap.add_argument("--data", default="data")
    args = ap.parse_args()
    lang = Lang(args.lang)

    c = build(args.data)
    reply = c.engine.start_journey(lang)
    print(f"\nNIVA  ▸ {reply.say}\n       [{reply.state} · tier {reply.tier.name} · {reply.journey_id}]")
    while not reply.end_call:
        try:
            text = input("YOU   ▸ ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not text:
            continue
        reply = c.engine.handle(Utterance(journey_id=reply.journey_id, text=text, lang=lang,
                                          ts_ms=c.clock.now_ms(), source="text"))
        timings = " ".join(f"{k}={v:.1f}ms" for k, v in reply.timings_ms.items())
        print(f"NIVA  ▸ {reply.say}\n       [{reply.state} · tier {reply.tier.name} · {timings}]")


if __name__ == "__main__":
    main()
