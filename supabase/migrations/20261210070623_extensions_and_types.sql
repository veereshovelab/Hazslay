-- PostGIS is kept outside the exposed public schema.
create schema if not exists extensions;
create extension if not exists postgis with schema extensions;

create type public.facility_kind as enum (
  'relief_depot', 'relief_camp', 'hospital', 'fuel_station', 'staging'
);
create type public.population_group_kind as enum (
  'adult', 'child', 'infant', 'elderly', 'pregnant', 'medically_dependent', 'disabled'
);
create type public.vehicle_kind as enum (
  'mini_truck', 'light_truck', 'heavy_truck', 'high_clearance_4x4',
  'water_tanker', 'refrigerated_van', 'ambulance'
);
create type public.vehicle_status as enum (
  'idle', 'assigned', 'loading', 'en_route', 'delayed', 'broken_down', 'maintenance'
);
create type public.hazard_type as enum (
  'flood', 'cyclone', 'heatwave', 'cold_wave', 'thunderstorm', 'road_closure', 'other'
);
create type public.hazard_source as enum (
  'weather_model', 'flood_model', 'manual', 'closure'
);
create type public.weather_source as enum ('live', 'scenario', 'cache');
create type public.threat_level as enum ('NORMAL', 'WATCH', 'WARNING', 'EMERGENCY');
create type public.threat_trend as enum ('improving', 'steady', 'worsening');
create type public.needs_mode as enum ('pre_position', 'respond');
create type public.allocation_decision as enum (
  'DISPATCH_NOW', 'DISPATCH_WITH_SUBSTITUTE', 'DEFER', 'SKIP'
);
create type public.dispatch_status as enum (
  'ASSIGNED', 'LOADING', 'EN_ROUTE', 'REROUTED', 'DELAYED', 'DELIVERED', 'FAILED'
);
create type public.agent_run_status as enum ('success', 'fallback', 'invalid', 'error');
