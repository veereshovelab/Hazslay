create table public.vehicles (
  id uuid primary key default gen_random_uuid(),
  plate text not null unique,
  kind public.vehicle_kind not null,
  capacity_kg numeric(12, 3) not null check (capacity_kg > 0),
  capacity_m3 numeric(12, 3) not null check (capacity_m3 > 0),
  max_wading_depth_cm numeric(8, 2) not null default 0 check (max_wading_depth_cm >= 0),
  fuel_range_km numeric(10, 2) not null check (fuel_range_km >= 0),
  has_cold_chain boolean not null default false,
  status public.vehicle_status not null default 'idle',
  home_facility_id uuid references public.facilities(id) on delete set null,
  last_position extensions.geometry(Point, 4326),
  driver_hours_left numeric(5, 2) not null check (driver_hours_left between 0 and 24),
  reliability_score numeric(4, 3) not null check (reliability_score between 0 and 1),
  is_synthetic boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (last_position is null or extensions.ST_SRID(last_position) = 4326)
);
create index vehicles_home_facility_id_idx on public.vehicles (home_facility_id);
create index vehicles_status_idx on public.vehicles (status);
create index vehicles_position_gix on public.vehicles using gist (last_position);

create table public.flood_prone_spots (
  id uuid primary key default gen_random_uuid(),
  name text not null unique,
  geom extensions.geometry(Point, 4326) not null,
  kind text not null check (kind in ('underpass', 'low_bridge', 'lake_bund', 'junction')),
  historical_depth_cm numeric(8, 2) not null check (historical_depth_cm >= 0),
  notes text not null default '',
  created_at timestamptz not null default now(),
  check (extensions.ST_SRID(geom) = 4326)
);
create index flood_prone_spots_geom_gix on public.flood_prone_spots using gist (geom);

create table public.hazard_zones (
  id uuid primary key default gen_random_uuid(),
  hazard_type public.hazard_type not null,
  severity smallint not null check (severity between 1 and 5),
  geom extensions.geometry(Polygon, 4326) not null,
  valid_from timestamptz not null,
  valid_to timestamptz not null,
  source public.hazard_source not null,
  meta jsonb not null default '{}'::jsonb,
  version bigint not null check (version > 0),
  created_at timestamptz not null default now(),
  check (valid_to > valid_from),
  check (extensions.ST_SRID(geom) = 4326)
);
create index hazard_zones_geom_gix on public.hazard_zones using gist (geom);
create index hazard_zones_validity_idx on public.hazard_zones (valid_from, valid_to);
create index hazard_zones_version_idx on public.hazard_zones (version);

create table public.weather_snapshots (
  id uuid primary key default gen_random_uuid(),
  fetched_at timestamptz not null default now(),
  source public.weather_source not null,
  location extensions.geography(Point, 4326) not null,
  raw jsonb not null,
  features jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index weather_snapshots_location_gix on public.weather_snapshots using gist (location);
create index weather_snapshots_fetched_at_idx on public.weather_snapshots (fetched_at desc);

create table public.threat_assessments (
  id uuid primary key default gen_random_uuid(),
  snapshot_id uuid references public.weather_snapshots(id) on delete set null,
  level public.threat_level not null,
  threat_type public.hazard_type not null,
  trend public.threat_trend not null,
  onset_at timestamptz,
  peak_at timestamptz,
  clears_at timestamptz,
  confidence numeric(4, 3) not null check (confidence between 0 and 1),
  rule_level public.threat_level not null,
  llm_level public.threat_level,
  fallback_used boolean not null default false,
  payload jsonb not null default '{}'::jsonb,
  model text,
  latency_ms integer check (latency_ms is null or latency_ms >= 0),
  created_at timestamptz not null default now(),
  check (onset_at is null or peak_at is null or peak_at >= onset_at),
  check (peak_at is null or clears_at is null or clears_at >= peak_at)
);
create index threat_assessments_snapshot_id_idx on public.threat_assessments (snapshot_id);
create index threat_assessments_created_at_idx on public.threat_assessments (created_at desc);

create table public.needs_assessments (
  id uuid primary key default gen_random_uuid(),
  facility_id uuid not null references public.facilities(id) on delete cascade,
  threat_assessment_id uuid references public.threat_assessments(id) on delete set null,
  mode public.needs_mode not null,
  horizon_days numeric(8, 3) not null check (horizon_days >= 0),
  confidence numeric(4, 3) not null check (confidence between 0 and 1),
  rationale jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index needs_assessments_facility_id_idx on public.needs_assessments (facility_id);
create index needs_assessments_threat_id_idx on public.needs_assessments (threat_assessment_id);
create index needs_assessments_created_at_idx on public.needs_assessments (created_at desc);

create table public.needs_lines (
  id uuid primary key default gen_random_uuid(),
  needs_assessment_id uuid not null references public.needs_assessments(id) on delete cascade,
  facility_id uuid not null references public.facilities(id) on delete cascade,
  item_id uuid not null references public.items(id) on delete restrict,
  required numeric(14, 3) not null check (required >= 0),
  on_hand numeric(14, 3) not null check (on_hand >= 0),
  inbound numeric(14, 3) not null default 0 check (inbound >= 0),
  shortfall numeric(14, 3) not null check (shortfall >= 0),
  time_to_stockout_h numeric(10, 3) check (time_to_stockout_h is null or time_to_stockout_h >= 0),
  rationale jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  unique (needs_assessment_id, item_id)
);
create index needs_lines_facility_id_idx on public.needs_lines (facility_id);
create index needs_lines_item_id_idx on public.needs_lines (item_id);

create table public.allocations (
  id uuid primary key default gen_random_uuid(),
  source_facility_id uuid references public.facilities(id) on delete set null,
  destination_facility_id uuid not null references public.facilities(id) on delete cascade,
  needs_line_id uuid references public.needs_lines(id) on delete set null,
  decision public.allocation_decision not null,
  reason_codes text[] not null default '{}',
  score_breakdown jsonb not null default '{}'::jsonb,
  rationale text not null default '',
  scheduled_departure_at timestamptz,
  created_at timestamptz not null default now()
);
create index allocations_source_facility_id_idx on public.allocations (source_facility_id);
create index allocations_destination_facility_id_idx on public.allocations (destination_facility_id);
create index allocations_needs_line_id_idx on public.allocations (needs_line_id);
create index allocations_decision_idx on public.allocations (decision);

create table public.allocation_lines (
  id uuid primary key default gen_random_uuid(),
  allocation_id uuid not null references public.allocations(id) on delete cascade,
  item_id uuid not null references public.items(id) on delete restrict,
  quantity numeric(14, 3) not null check (quantity > 0),
  decision public.allocation_decision not null,
  reason_codes text[] not null default '{}',
  score_breakdown jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index allocation_lines_allocation_id_idx on public.allocation_lines (allocation_id);
create index allocation_lines_item_id_idx on public.allocation_lines (item_id);

create table public.route_plans (
  id uuid primary key default gen_random_uuid(),
  origin_facility_id uuid references public.facilities(id) on delete set null,
  destination_facility_id uuid references public.facilities(id) on delete set null,
  geom extensions.geometry(LineString, 4326) not null,
  distance_m numeric(14, 2) not null check (distance_m >= 0),
  duration_s numeric(14, 2) not null check (duration_s >= 0),
  risk_score numeric(10, 4) not null check (risk_score >= 0),
  risk_breakdown jsonb not null default '{}'::jsonb,
  is_baseline boolean not null default false,
  alternatives jsonb not null default '[]'::jsonb,
  hazard_version bigint not null default 0 check (hazard_version >= 0),
  created_at timestamptz not null default now(),
  check (extensions.ST_SRID(geom) = 4326)
);
create index route_plans_geom_gix on public.route_plans using gist (geom);
create index route_plans_lookup_idx on public.route_plans (
  origin_facility_id, destination_facility_id, hazard_version
);
create index route_plans_destination_facility_id_idx on public.route_plans (destination_facility_id);

create table public.dispatches (
  id uuid primary key default gen_random_uuid(),
  vehicle_id uuid not null references public.vehicles(id) on delete restrict,
  allocation_ids uuid[] not null default '{}',
  route_plan_id uuid references public.route_plans(id) on delete set null,
  status public.dispatch_status not null default 'ASSIGNED',
  depart_at timestamptz,
  eta timestamptz,
  delivered_at timestamptz,
  created_at timestamptz not null default now(),
  check (eta is null or depart_at is null or eta >= depart_at),
  check (delivered_at is null or depart_at is null or delivered_at >= depart_at)
);
create index dispatches_vehicle_id_idx on public.dispatches (vehicle_id);
create index dispatches_route_plan_id_idx on public.dispatches (route_plan_id);
create index dispatches_status_idx on public.dispatches (status);

create table public.truck_positions (
  id uuid primary key default gen_random_uuid(),
  vehicle_id uuid not null references public.vehicles(id) on delete cascade,
  ts timestamptz not null default now(),
  geom extensions.geometry(Point, 4326) not null,
  speed_kmh numeric(8, 2) not null default 0 check (speed_kmh >= 0),
  heading numeric(6, 2) check (heading is null or heading between 0 and 360),
  check (extensions.ST_SRID(geom) = 4326)
);
create index truck_positions_vehicle_ts_idx on public.truck_positions (vehicle_id, ts desc);
create index truck_positions_geom_gix on public.truck_positions using gist (geom);

create table public.agent_runs (
  id uuid primary key default gen_random_uuid(),
  agent text not null,
  model text,
  input_hash text not null,
  input jsonb not null,
  output jsonb,
  tokens integer check (tokens is null or tokens >= 0),
  latency_ms integer check (latency_ms is null or latency_ms >= 0),
  status public.agent_run_status not null,
  fallback_used boolean not null default false,
  created_at timestamptz not null default now()
);
create index agent_runs_input_hash_idx on public.agent_runs (input_hash);
create index agent_runs_agent_created_idx on public.agent_runs (agent, created_at desc);

create table public.decision_trace (
  id uuid primary key default gen_random_uuid(),
  entity_type text not null,
  entity_id uuid not null,
  step text not null,
  factors jsonb not null default '{}'::jsonb,
  explanation text not null,
  created_at timestamptz not null default now()
);
create index decision_trace_entity_idx on public.decision_trace (entity_type, entity_id, created_at);

create table public.sim_state (
  id uuid primary key default gen_random_uuid(),
  singleton boolean not null unique default true check (singleton),
  clock_utc timestamptz not null default now(),
  speed_multiplier numeric(8, 3) not null default 1 check (speed_multiplier > 0),
  scenario text not null default 'calm',
  running boolean not null default false,
  updated_at timestamptz not null default now()
);

create table public.api_usage (
  id uuid primary key default gen_random_uuid(),
  provider text not null,
  day date not null,
  count integer not null default 0 check (count >= 0),
  updated_at timestamptz not null default now(),
  unique (provider, day)
);
