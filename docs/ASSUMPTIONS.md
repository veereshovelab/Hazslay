# Assumptions and decisions

- The target is a synthetic RR Nagar emergency-coordination demo. The expected primary users are response coordinators; their main job is to understand threat timing and coordinate safe supply deliveries from one control-room dashboard.
- The dashboard should use the supplied design direction in `MD-files/design.md` and animation/accessibility rules in `MD-files/animations.md`. Tone is calm and utilitarian, inferred from the emergency-operations setting.
- No real organization, emergency contact, or live incident data will be introduced. Seed data will be fictional and visibly synthetic.
- The local `.env` now contains non-empty required credential entries; values were not printed or read into chat. `Makefile` sources it for `check-env`. The current process still does not export those variables. `node`, `npm`, `psql`, and the Supabase CLI remain unavailable.
- The macOS Git shim currently errors because the configured Command Line Tools path is missing. Git status/commit verification is therefore unavailable until the local toolchain is repaired.
- The project folder has no root `AGENTS.md` or `SKILLS.md`; repository conventions are recorded in the new root files.
- The `supabase-postgres-best-practices` skill is now available and was reviewed with its schema, security, and index references. Current Supabase guidance was consulted for the PostGIS extension schema, RLS, and migration workflow. Schema source has been authored, but no database migration has been generated or applied yet because the active shell cannot resolve the Supabase CLI.
