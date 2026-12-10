# RR Nagar Emergency Coordination MVP

Synthetic emergency-response demo for RR Nagar, Bengaluru. It includes a Supabase/PostGIS schema and seed, scenario weather, a rules-backed Sentinel with replay output, greedy supply decisions, hazard buffers, a FastAPI control API, and a Leaflet dashboard.

## Live demo

The Render Free deployment is live at **https://hazslay.onrender.com/**. Health check: [https://hazslay.onrender.com/healthz](https://hazslay.onrender.com/healthz). After opening the app, use **Play**, **Advance 1 hour**, **Inject hazard**, and **Reset** to walk through the demo. Free instances sleep when idle, so the first request may take about a minute to wake.

## Run locally

Requirements: Python 3.11+ and the Supabase CLI via `npx`.

```sh
make setup
make test
make demo
```

Open `http://localhost:10000`. For auto-reload, run `make dev` and open `http://127.0.0.1:8000`.

The committed migrations and synthetic seed were applied to the Supabase project. To reseed idempotently, ensure `SUPABASE_DB_URL` is exported or available in the ignored local `.env`, then run `make seed`. Do not commit `.env`.

## Deploy one service on Render Free without a Blueprint

1. Push this repository to a GitHub repo.
2. In Render, choose **New + → Web Service** and connect the repository.
3. Choose **Docker** as the runtime, use `./Dockerfile`, and select the **Free** instance type.
4. Set the health check path to `/healthz`.
5. Set `LLM_MODE=replay` and `WEATHER_MODE=scenario` for the offline-safe demo. Add `SUPABASE_DB_URL`, `GOOGLE_WEATHER_API_KEY`, `NVIDIA_API_KEY_LIGHTNING`, and `NVIDIA_API_KEY_SUPER` as secrets only if needed for database maintenance or future live integrations. The deployed MVP dashboard serves its scenario/seed snapshot in process; it does not open a database connection at runtime.
6. Deploy and verify `https://<your-service>.onrender.com/healthz` returns `{"status":"ok",...}`. The current deployment is https://hazslay.onrender.com/.

`render.yaml` is an optional Free-plan Blueprint. Render's current Free Docker hosting docs say a credit card isn't required; if the Blueprint flow blocks on billing, use the manual flow above and confirm that the selected instance type is Free. [Render Free Docker hosting](https://render.com/hosting/docker)

Free-tier behavior: Render spins the service down after 15 minutes without inbound requests; waking it can take about a minute. It has a shared 750 free-instance-hour monthly allowance per workspace and an ephemeral filesystem. The MVP's simulation is in memory, so a restart or spin-down resets it. This is suitable for a hackathon demo, not continuous production availability. [Render free-instance limits](https://render.com/docs/free)

Render runs the container command from [Dockerfile](./Dockerfile):

```sh
uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-10000}
```

The service serves the built static dashboard and WebSocket from the same FastAPI process. Render web services must bind to `0.0.0.0` and the injected `PORT`; the default is `10000`. [Render web-service documentation](https://render.com/docs/web-services)

## MVP notes

- All facilities, vehicles, hazards, and populations are synthetic.
- The Google integration probe is recorded once in `weather_snapshots`; scenario mode drives the dashboard.
- Route selection and reroute logic are implemented and tested, but the public OSRM probe failed TLS in this environment. Dashboard routes are clearly labelled schematic.
- Evaluation numbers are computed from the demo broker output and representative route geometry, not a full scenario evaluation suite.
- Full production database-backed runtime, live fleet GPS, and evaluation suite are outside this time-boxed MVP.
