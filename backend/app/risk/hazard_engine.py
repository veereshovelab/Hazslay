"""PostGIS-backed circular hazard buffers for the synthetic demo spots."""

from __future__ import annotations


BUILD_DEMO_BUFFERS_SQL = r"""
do $hazards$
declare
  next_version bigint;
begin
  delete from public.hazard_zones
  where source = 'flood_model' and meta @> '{"demo_buffer": true}'::jsonb;

  select coalesce(max(version), 0) + 1
  into next_version
  from public.hazard_zones;

  insert into public.hazard_zones (
    hazard_type, severity, geom, valid_from, valid_to, source, meta, version
  )
  select
    'flood'::public.hazard_type,
    case
      when spot.historical_depth_cm >= 75 then 5
      when spot.historical_depth_cm >= 55 then 4
      else 3
    end,
    extensions.ST_Buffer(spot.geom::extensions.geography, 180)::extensions.geometry(Polygon, 4326),
    now(),
    now() + interval '24 hours',
    'flood_model'::public.hazard_source,
    jsonb_build_object(
      'demo_buffer', true,
      'spot_id', spot.id,
      'spot_name', spot.name,
      'historical_depth_cm', spot.historical_depth_cm,
      'method', '180m circular PostGIS buffer; severity uses seeded historical depth'
    ),
    next_version
  from public.flood_prone_spots spot
  order by spot.name;
end
$hazards$;
"""
