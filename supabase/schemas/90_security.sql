-- These tables are backend-only. RLS is enabled with no client policies,
-- and table/sequence privileges are explicitly removed from browser roles.
revoke all on all tables in schema public from anon, authenticated;
revoke all on all sequences in schema public from anon, authenticated;
alter default privileges in schema public revoke all on tables from anon, authenticated;
alter default privileges in schema public revoke all on sequences from anon, authenticated;

alter table public.areas enable row level security;
alter table public.facilities enable row level security;
alter table public.items enable row level security;
alter table public.item_substitutions enable row level security;
alter table public.inventory enable row level security;
alter table public.population_groups enable row level security;
alter table public.vehicles enable row level security;
alter table public.flood_prone_spots enable row level security;
alter table public.hazard_zones enable row level security;
alter table public.weather_snapshots enable row level security;
alter table public.threat_assessments enable row level security;
alter table public.needs_assessments enable row level security;
alter table public.needs_lines enable row level security;
alter table public.allocations enable row level security;
alter table public.allocation_lines enable row level security;
alter table public.route_plans enable row level security;
alter table public.dispatches enable row level security;
alter table public.truck_positions enable row level security;
alter table public.agent_runs enable row level security;
alter table public.decision_trace enable row level security;
alter table public.sim_state enable row level security;
alter table public.api_usage enable row level security;
