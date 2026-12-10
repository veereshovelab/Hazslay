# Repository working conventions

- Product scope and required behavior come from the user's emergency-response build prompt.
- Read `MD-files/design.md`, `MD-files/animations.md`, and `MD-files/cursor-agent.md` before UI changes; preserve their token, accessibility, responsive, and motion requirements.
- Use Python 3.11+, FastAPI, Pydantic v2, and Supabase Postgres/PostGIS for the backend; Vite, React, TypeScript, and Leaflet for the dashboard as specified in the product prompt.
- Keep deterministic quantities, constraints, routing, and allocation logic in code; LLMs only interpret and explain.
- Keep secrets in environment variables. Never print them or commit `.env`; use `.env.example` for names/defaults only.
- Keep migrations and seeding idempotent. Prefer parameterized SQL and direct backend database connections. Enable RLS on every table and do not add public-role policies.
- Use the layout `/backend`, `/frontend`, `/config`, `/supabase/migrations`, `/scenarios`, `/scripts`, `/docs`, and `/reports` from the product prompt.
- Verification commands belong in the `Makefile`. Do not mark a phase complete until its checks actually pass; report unavailable services and skipped checks honestly.
- Keep fabricated demo entities clearly labelled synthetic and fictional.
