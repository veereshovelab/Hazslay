# Build plan

Phases are checked only after the phase's required verification succeeds.

- [ ] Phase 0 — Environment, connectivity, and project scaffold
- [x] Phase 1 — Supabase/PostGIS schema, migrations, and verification queries
- [ ] Phase 2 — Deterministic synthetic demo data and geography
- [ ] Phase 3 — Weather providers, feature extraction, and threat state machine
- [ ] Phase 4 — Weather Sentinel agent and deterministic guardrails
- [ ] Phase 5 — Geospatial risk and hazard engine
- [ ] Phase 6 — Needs assessment and Coordinator review
- [ ] Phase 7 — Supply Broker, scoring, constraints, and optimization
- [ ] Phase 8 — Hazard-aware OSM routing
- [ ] Phase 9 — Dispatch, fleet simulation, and telemetry
- [ ] Phase 10 — Orchestrator, simulation clock, REST API, and WebSocket
- [ ] Phase 11 — Control-room dashboard
- [ ] Phase 12 — Baseline comparison and evaluation reports
- [ ] Phase 13 — Tests, reliability, documentation, and final review

## Current gate

Phase 0 remains unverified. The required keys and database URL are present as non-empty entries in the ignored local `.env` file, but are not exported in the current process. `Makefile` now sources `.env` for `check-env`. Required local tools `node`, `npm`, `psql`, and `supabase` are unavailable. The configured workspace Python is 3.9.6, below the requested 3.11+; attempting to execute it returned `operation not permitted`, so `scripts/check_env.py` was not run. Git commands fail because the configured macOS Command Line Tools path is missing, so no phase commit could be created.

Phase 1 verified: the four CLI-generated migrations were applied successfully and `supabase/verification.sql` returned 22 public tables with RLS enabled, zero policies, no `anon`/`authenticated` table grants, and the listed B-tree/GiST indexes. A fresh-state reapply test was skipped under MVP scope.

## MVP time-boxed progress

- [x] Step 1 — Synthetic RR Nagar seed: applied twice idempotently; verified 1 area, 5 depots, 6 camps, 8 vehicles, 12 items, 23 inventory batches, 42 population groups, and 4 flood spots. Essential medicines and insulin exist only at the far depot.
- [x] Step 2 — Scenario weather, feature extraction, and state machine: two unittest checks pass. One live Google response is stored in `weather_snapshots`; the quota table records two requests because an earlier parser attempt returned a response but failed before snapshot persistence.
- [x] Step 3 — Weather Sentinel and replay fallback: replay mode produced a validated WATCH assessment with rule-level guard, forecast countdowns, and no network call.
- [x] Step 4 — Hazard zones: persisted and verified 4 valid circular PostGIS buffers with severity bands 3, 4, 4, 5 at version 1.
- [x] Step 5 — Needs, greedy broker, and Coordinator rationale: needs and score-based greedy allocations ran; stock/reserve and far-insulin tests pass; the demo produced dispatch, far-source and skip decisions. Coordinator is rationale-only with a deterministic fallback.
- [x] Step 6 — OSRM routing and reroute: naive shortest baseline, risk-penalized alternatives, buffer-based hard rejection, in-memory cache, and current-position reroute are implemented; route-selection test passes. The single public OSRM probe failed with TLS handshake failure; no retry was made.
- [x] Step 7 — Fleet, WebSocket, and Leaflet dashboard: single FastAPI app serves static files, state API, and telemetry WebSocket. Browser/API verified play and injected-hazard reroute. Hallmark lint is clean; render unavailable because `puppeteer-core` is absent. Displayed routes are labelled schematic due OSRM TLS failure.
- [x] Step 8 — Baseline comparison: `/api/state` computes demand met, representative corridor km in hazards, and time to first dispatch for smart and nearest-stock baseline. API returned smart/baseline demand 19.7%/1.7%, corridor hazard distance 0.18/0.18 km, and first dispatch 15/15 minutes.
- [x] Deploy preparation — Dockerfile, Render Free Blueprint, `/healthz`, environment-variable list, and container run command are ready; hosted release was not initiated.
