# Niva web (Part 4 · @Aashish)

Thin Next.js app with two routes:

| Route   | Who uses it        | What it does                                   |
|---------|--------------------|------------------------------------------------|
| `/`     | Reception staff    | Live journeys, emergency banner, "I'm on it"   |
| `/call` | Patient (demo)     | Talk to Niva in the browser via Pipecat WebRTC |

```bash
cd src/interface/web
npm install
npm run dev            # http://localhost:3000, expects the API on :8000 (make run)
```

Only `lib/api.ts` talks to the backend. Its types mirror `src/contracts.py`.
