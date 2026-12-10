create table public.areas (
  id uuid primary key default gen_random_uuid(),
  name text not null unique,
  kind text not null,
  geom extensions.geometry(Polygon, 4326) not null,
  centroid extensions.geometry(Point, 4326) not null,
  mean_elevation_m numeric(7, 2) not null,
  flood_susceptibility numeric(4, 3) not null check (flood_susceptibility between 0 and 1),
  population bigint not null check (population >= 0),
  vulnerable_share numeric(4, 3) not null check (vulnerable_share between 0 and 1),
  created_at timestamptz not null default now(),
  check (extensions.ST_SRID(geom) = 4326),
  check (extensions.ST_SRID(centroid) = 4326)
);
create index areas_geom_gix on public.areas using gist (geom);
create index areas_centroid_gix on public.areas using gist (centroid);

create table public.facilities (
  id uuid primary key default gen_random_uuid(),
  name text not null unique,
  kind public.facility_kind not null,
  geom extensions.geometry(Point, 4326) not null,
  area_id uuid references public.areas(id) on delete restrict,
  storage_capacity_m3 numeric(12, 3) not null default 0 check (storage_capacity_m3 >= 0),
  operating_hours jsonb not null default '{}'::jsonb,
  reliability_score numeric(4, 3) not null check (reliability_score between 0 and 1),
  is_in_flood_zone boolean not null default false,
  is_synthetic boolean not null default true,
  created_at timestamptz not null default now(),
  check (extensions.ST_SRID(geom) = 4326)
);
create index facilities_geom_gix on public.facilities using gist (geom);
create index facilities_area_id_idx on public.facilities (area_id);
create index facilities_kind_idx on public.facilities (kind);

create table public.items (
  id uuid primary key default gen_random_uuid(),
  code text not null unique,
  name text not null,
  category text not null,
  unit text not null,
  weight_kg numeric(12, 4) not null check (weight_kg >= 0),
  volume_m3 numeric(12, 6) not null check (volume_m3 >= 0),
  criticality smallint not null check (criticality between 1 and 5),
  shelf_life_days integer check (shelf_life_days is null or shelf_life_days >= 0),
  needs_cold_chain boolean not null default false,
  created_at timestamptz not null default now()
);
create index items_category_idx on public.items (category);

create table public.item_substitutions (
  id uuid primary key default gen_random_uuid(),
  item_id uuid not null references public.items(id) on delete cascade,
  substitute_item_id uuid not null references public.items(id) on delete restrict,
  ratio numeric(10, 4) not null check (ratio > 0),
  quality_penalty numeric(4, 3) not null check (quality_penalty between 0 and 1),
  created_at timestamptz not null default now(),
  unique (item_id, substitute_item_id),
  check (item_id <> substitute_item_id)
);
create index item_substitutions_substitute_item_id_idx on public.item_substitutions (substitute_item_id);

create table public.inventory (
  id uuid primary key default gen_random_uuid(),
  facility_id uuid not null references public.facilities(id) on delete cascade,
  item_id uuid not null references public.items(id) on delete restrict,
  qty_on_hand numeric(14, 3) not null default 0 check (qty_on_hand >= 0),
  qty_reserved numeric(14, 3) not null default 0 check (qty_reserved >= 0 and qty_reserved <= qty_on_hand),
  min_reserve_pct numeric(4, 3) not null default 0 check (min_reserve_pct between 0 and 1),
  batch_expiry_date date,
  unit_cost numeric(14, 4) not null default 0 check (unit_cost >= 0),
  updated_at timestamptz not null default now(),
  unique (facility_id, item_id, batch_expiry_date)
);
create index inventory_item_id_idx on public.inventory (item_id);

create table public.population_groups (
  id uuid primary key default gen_random_uuid(),
  facility_id uuid not null references public.facilities(id) on delete cascade,
  group_kind public.population_group_kind not null,
  headcount integer not null check (headcount >= 0),
  created_at timestamptz not null default now(),
  unique (facility_id, group_kind)
);
