# RR Nagar Emergency Coordination MVP

Synthetic emergency-response demo for RR Nagar, Bengaluru. It includes a Supabase/PostGIS schema and seed, scenario weather, a rules-backed Sentinel with replay output, greedy supply decisions, hazard buffers, a FastAPI control API, and a Leaflet dashboard.

## Run locally

Requirements: Python 3.11+ and the Supabase CLI via `npx`.

```sh
make setup
make test
make demo
```

Open `http://localhost:10000`. For auto-reload, run `make dev` and open `http://127.0.0.1:8000`.

The committed migrations and synthetic seed were applied to the Supabase project. To reseed idempotently, ensure `SUPABASE_DB_URL` is exported or available in the ignored local `.env`, then run `make seed`. Do not commit `.env`.

## Live Vercel deployment

The current production app is [hazslay.vercel.app](https://hazslay.vercel.app/). Its health endpoint is [hazslay.vercel.app/healthz](https://hazslay.vercel.app/healthz). Use **Play**, **Advance 1 hour**, **Inject hazard**, and **Reset** to walk through the demo.

## Deploy on Vercel

1. Push this repository to a GitHub repo.
2. Import the repo in Vercel or, from the repo root, run `npx vercel` and follow the prompts.
3. Set `LLM_MODE=replay` and `WEATHER_MODE=scenario` in the Vercel project environment for Preview and Production.
4. Deploy with `npx vercel --prod`, then check `/healthz` and the app URL.

The FastAPI app is exported from `backend.app.main:app` in [pyproject.toml](./pyproject.toml). Vercel serves the mounted `frontend/` static assets through its CDN. WebSockets require Fluid compute; the simulation state is in memory and can reset across function instances or restarts, so this MVP is suitable for a demo rather than durable multi-instance use.

Vercel deploys the application as a Python Function. For local development, the run command remains:

```sh
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

## MVP notes

- All facilities, vehicles, hazards, and populations are synthetic.
- The Google integration probe is recorded once in `weather_snapshots`; scenario mode drives the dashboard.
- Route selection and reroute logic are implemented and tested, but the public OSRM probe failed TLS in this environment. Dashboard routes are clearly labelled schematic.
- Evaluation numbers are computed from the demo broker output and representative route geometry, not a full scenario evaluation suite.
- Full production database-backed runtime, live fleet GPS, and evaluation suite are outside this time-boxed MVP.
