do $seed$
begin
  insert into public.areas (
    id, name, kind, geom, centroid, mean_elevation_m,
    flood_susceptibility, population, vulnerable_share
  ) values (
    '10000000-0000-4000-8000-000000000001',
    'Synthetic RR Nagar demo area', 'locality',
    extensions.ST_GeomFromText(
      'POLYGON((77.40 12.84,77.60 12.84,77.60 13.00,77.40 13.00,77.40 12.84))', 4326
    ),
    extensions.ST_SetSRID(extensions.ST_MakePoint(77.519, 12.927), 4326),
    875, 0.62, 420000, 0.21
  ) on conflict (id) do update set
    name = excluded.name,
    geom = excluded.geom,
    centroid = excluded.centroid,
    mean_elevation_m = excluded.mean_elevation_m,
    flood_susceptibility = excluded.flood_susceptibility,
    population = excluded.population,
    vulnerable_share = excluded.vulnerable_share;

  insert into public.facilities (
    id, name, kind, geom, area_id, storage_capacity_m3,
    reliability_score, is_in_flood_zone, is_synthetic
  ) values
    ('20000000-0000-4000-8000-000000000001','Demo Relief Depot - Kengeri North','relief_depot',extensions.ST_SetSRID(extensions.ST_MakePoint(77.483,12.915),4326),'10000000-0000-4000-8000-000000000001',180,0.92,false,true),
    ('20000000-0000-4000-8000-000000000002','Demo Relief Depot - Nayandahalli','relief_depot',extensions.ST_SetSRID(extensions.ST_MakePoint(77.521,12.943),4326),'10000000-0000-4000-8000-000000000001',240,0.86,true,true),
    ('20000000-0000-4000-8000-000000000003','Demo Relief Depot - Nagarbhavi','relief_depot',extensions.ST_SetSRID(extensions.ST_MakePoint(77.512,12.960),4326),'10000000-0000-4000-8000-000000000001',160,0.78,false,true),
    ('20000000-0000-4000-8000-000000000004','Demo Relief Depot - Banashankari','relief_depot',extensions.ST_SetSRID(extensions.ST_MakePoint(77.547,12.926),4326),'10000000-0000-4000-8000-000000000001',210,0.89,false,true),
    ('20000000-0000-4000-8000-000000000005','Demo Relief Depot - Kumbalgodu Far Store','relief_depot',extensions.ST_SetSRID(extensions.ST_MakePoint(77.440,12.863),4326),'10000000-0000-4000-8000-000000000001',300,0.96,false,true),
    ('20000000-0000-4000-8000-000000000006','Demo Relief Camp - RR Nagar East','relief_camp',extensions.ST_SetSRID(extensions.ST_MakePoint(77.523,12.927),4326),'10000000-0000-4000-8000-000000000001',22,0.82,false,true),
    ('20000000-0000-4000-8000-000000000007','Demo Relief Camp - Jnana Bharathi','relief_camp',extensions.ST_SetSRID(extensions.ST_MakePoint(77.502,12.945),4326),'10000000-0000-4000-8000-000000000001',18,0.76,false,true),
    ('20000000-0000-4000-8000-000000000008','Demo Relief Camp - Vijayanagar','relief_camp',extensions.ST_SetSRID(extensions.ST_MakePoint(77.530,12.965),4326),'10000000-0000-4000-8000-000000000001',14,0.91,false,true),
    ('20000000-0000-4000-8000-000000000009','Demo Relief Camp - Mysore Road South','relief_camp',extensions.ST_SetSRID(extensions.ST_MakePoint(77.507,12.917),4326),'10000000-0000-4000-8000-000000000001',12,0.69,true,true),
    ('20000000-0000-4000-8000-000000000010','Demo Relief Camp - Nagarbhavi West','relief_camp',extensions.ST_SetSRID(extensions.ST_MakePoint(77.494,12.961),4326),'10000000-0000-4000-8000-000000000001',16,0.84,false,true),
    ('20000000-0000-4000-8000-000000000011','Demo Relief Camp - Banashankari Edge','relief_camp',extensions.ST_SetSRID(extensions.ST_MakePoint(77.545,12.932),4326),'10000000-0000-4000-8000-000000000001',20,0.88,false,true)
  on conflict (id) do update set
    name = excluded.name, kind = excluded.kind, geom = excluded.geom,
    area_id = excluded.area_id, storage_capacity_m3 = excluded.storage_capacity_m3,
    reliability_score = excluded.reliability_score,
    is_in_flood_zone = excluded.is_in_flood_zone, is_synthetic = true;

  insert into public.items (
    id, code, name, category, unit, weight_kg, volume_m3,
    criticality, shelf_life_days, needs_cold_chain
  ) values
    ('30000000-0000-4000-8000-000000000001','WATER','Drinking water','water','litre',1,0.001,5,365,false),
    ('30000000-0000-4000-8000-000000000002','PURIFY','Water purification tablets','water','tablet',0.002,0.00001,4,730,false),
    ('30000000-0000-4000-8000-000000000003','ORS','ORS sachets','medical','sachet',0.02,0.00004,5,365,false),
    ('30000000-0000-4000-8000-000000000004','RATION','Dry ration kits','food','kit',4,0.012,4,180,false),
    ('30000000-0000-4000-8000-000000000005','RTE','Ready-to-eat meals','food','meal',0.6,0.002,4,365,false),
    ('30000000-0000-4000-8000-000000000006','FORMULA','Infant formula','food','tin',0.8,0.0015,5,540,false),
    ('30000000-0000-4000-8000-000000000007','SANITARY','Sanitary kits','hygiene','kit',0.7,0.004,3,1095,false),
    ('30000000-0000-4000-8000-000000000008','BLANKET','Blankets','shelter','blanket',1.2,0.01,3,null,false),
    ('30000000-0000-4000-8000-000000000009','TARP','Tarpaulins','shelter','sheet',2.5,0.008,3,null,false),
    ('30000000-0000-4000-8000-000000000010','FIRSTAID','First-aid kits','medical','kit',1,0.003,4,1095,false),
    ('30000000-0000-4000-8000-000000000011','MEDS','Essential medicines','medical','pack',0.3,0.0005,5,730,false),
    ('30000000-0000-4000-8000-000000000012','INSULIN','Insulin cold-chain packs','medical','pack',0.25,0.0004,5,180,true)
  on conflict (id) do update set
    code = excluded.code, name = excluded.name, category = excluded.category,
    unit = excluded.unit, weight_kg = excluded.weight_kg,
    volume_m3 = excluded.volume_m3, criticality = excluded.criticality,
    shelf_life_days = excluded.shelf_life_days,
    needs_cold_chain = excluded.needs_cold_chain;

  insert into public.item_substitutions (item_id, substitute_item_id, ratio, quality_penalty)
  values
    ('30000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000002',0.25,0.18),
    ('30000000-0000-4000-8000-000000000004','30000000-0000-4000-8000-000000000005',1.0,0.12)
  on conflict (item_id, substitute_item_id) do update set
    ratio = excluded.ratio, quality_penalty = excluded.quality_penalty;

  insert into public.population_groups (facility_id, group_kind, headcount)
  values
    ('20000000-0000-4000-8000-000000000006','adult',720),('20000000-0000-4000-8000-000000000006','child',210),('20000000-0000-4000-8000-000000000006','infant',42),('20000000-0000-4000-8000-000000000006','elderly',86),('20000000-0000-4000-8000-000000000006','pregnant',21),('20000000-0000-4000-8000-000000000006','medically_dependent',18),('20000000-0000-4000-8000-000000000006','disabled',12),
    ('20000000-0000-4000-8000-000000000007','adult',480),('20000000-0000-4000-8000-000000000007','child',180),('20000000-0000-4000-8000-000000000007','infant',35),('20000000-0000-4000-8000-000000000007','elderly',61),('20000000-0000-4000-8000-000000000007','pregnant',16),('20000000-0000-4000-8000-000000000007','medically_dependent',10),('20000000-0000-4000-8000-000000000007','disabled',9),
    ('20000000-0000-4000-8000-000000000008','adult',390),('20000000-0000-4000-8000-000000000008','child',120),('20000000-0000-4000-8000-000000000008','infant',18),('20000000-0000-4000-8000-000000000008','elderly',58),('20000000-0000-4000-8000-000000000008','pregnant',12),('20000000-0000-4000-8000-000000000008','medically_dependent',8),('20000000-0000-4000-8000-000000000008','disabled',7),
    ('20000000-0000-4000-8000-000000000009','adult',610),('20000000-0000-4000-8000-000000000009','child',245),('20000000-0000-4000-8000-000000000009','infant',51),('20000000-0000-4000-8000-000000000009','elderly',79),('20000000-0000-4000-8000-000000000009','pregnant',19),('20000000-0000-4000-8000-000000000009','medically_dependent',22),('20000000-0000-4000-8000-000000000009','disabled',14),
    ('20000000-0000-4000-8000-000000000010','adult',330),('20000000-0000-4000-8000-000000000010','child',140),('20000000-0000-4000-8000-000000000010','infant',24),('20000000-0000-4000-8000-000000000010','elderly',46),('20000000-0000-4000-8000-000000000010','pregnant',10),('20000000-0000-4000-8000-000000000010','medically_dependent',6),('20000000-0000-4000-8000-000000000010','disabled',6),
    ('20000000-0000-4000-8000-000000000011','adult',540),('20000000-0000-4000-8000-000000000011','child',205),('20000000-0000-4000-8000-000000000011','infant',38),('20000000-0000-4000-8000-000000000011','elderly',72),('20000000-0000-4000-8000-000000000011','pregnant',18),('20000000-0000-4000-8000-000000000011','medically_dependent',14),('20000000-0000-4000-8000-000000000011','disabled',11)
  on conflict (facility_id, group_kind) do update set headcount = excluded.headcount;

  insert into public.vehicles (
    id, plate, kind, capacity_kg, capacity_m3, max_wading_depth_cm,
    fuel_range_km, has_cold_chain, status, home_facility_id,
    last_position, driver_hours_left, reliability_score, is_synthetic
  ) values
    ('40000000-0000-4000-8000-000000000001','KA-00-DEMO-0001','mini_truck',900,5,15,180,false,'idle','20000000-0000-4000-8000-000000000001',extensions.ST_SetSRID(extensions.ST_MakePoint(77.483,12.915),4326),8,0.88,true),
    ('40000000-0000-4000-8000-000000000002','KA-00-DEMO-0002','light_truck',2500,14,20,260,false,'idle','20000000-0000-4000-8000-000000000002',extensions.ST_SetSRID(extensions.ST_MakePoint(77.521,12.943),4326),7,0.82,true),
    ('40000000-0000-4000-8000-000000000003','KA-00-DEMO-0003','heavy_truck',7000,34,25,340,false,'idle','20000000-0000-4000-8000-000000000003',extensions.ST_SetSRID(extensions.ST_MakePoint(77.512,12.960),4326),9,0.91,true),
    ('40000000-0000-4000-8000-000000000004','KA-00-DEMO-0004','high_clearance_4x4',1200,7,65,420,false,'idle','20000000-0000-4000-8000-000000000001',extensions.ST_SetSRID(extensions.ST_MakePoint(77.483,12.915),4326),10,0.94,true),
    ('40000000-0000-4000-8000-000000000005','KA-00-DEMO-0005','water_tanker',6000,8,30,300,false,'idle','20000000-0000-4000-8000-000000000004',extensions.ST_SetSRID(extensions.ST_MakePoint(77.547,12.926),4326),7,0.86,true),
    ('40000000-0000-4000-8000-000000000006','KA-00-DEMO-0006','refrigerated_van',1800,11,20,360,true,'idle','20000000-0000-4000-8000-000000000005',extensions.ST_SetSRID(extensions.ST_MakePoint(77.440,12.863),4326),8,0.96,true),
    ('40000000-0000-4000-8000-000000000007','KA-00-DEMO-0007','high_clearance_4x4',1400,8,70,400,false,'idle','20000000-0000-4000-8000-000000000003',extensions.ST_SetSRID(extensions.ST_MakePoint(77.512,12.960),4326),6,0.79,true),
    ('40000000-0000-4000-8000-000000000008','KA-00-DEMO-0008','ambulance',900,6,18,280,true,'idle','20000000-0000-4000-8000-000000000005',extensions.ST_SetSRID(extensions.ST_MakePoint(77.440,12.863),4326),9,0.98,true)
  on conflict (id) do update set
    plate = excluded.plate, kind = excluded.kind,
    capacity_kg = excluded.capacity_kg, capacity_m3 = excluded.capacity_m3,
    max_wading_depth_cm = excluded.max_wading_depth_cm,
    fuel_range_km = excluded.fuel_range_km,
    has_cold_chain = excluded.has_cold_chain, status = 'idle',
    home_facility_id = excluded.home_facility_id,
    last_position = excluded.last_position,
    driver_hours_left = excluded.driver_hours_left,
    reliability_score = excluded.reliability_score, is_synthetic = true;

  insert into public.inventory (
    id, facility_id, item_id, qty_on_hand, qty_reserved,
    min_reserve_pct, batch_expiry_date, unit_cost
  ) values
    ('50000000-0000-4000-8000-000000000001','20000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000001',240,0,0.15,'2027-06-30',1),
    ('50000000-0000-4000-8000-000000000002','20000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000002',800,20,0.1,'2028-06-30',0.5),
    ('50000000-0000-4000-8000-000000000003','20000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000003',900,50,0.15,'2027-01-15',2),
    ('50000000-0000-4000-8000-000000000004','20000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000004',300,30,0.15,'2027-06-30',12),
    ('50000000-0000-4000-8000-000000000005','20000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000005',90,10,0.1,'2027-01-20',8),
    ('50000000-0000-4000-8000-000000000006','20000000-0000-4000-8000-000000000002','30000000-0000-4000-8000-000000000001',12000,1200,0.2,'2027-08-31',1),
    ('50000000-0000-4000-8000-000000000007','20000000-0000-4000-8000-000000000002','30000000-0000-4000-8000-000000000003',1800,180,0.2,'2027-07-31',2),
    ('50000000-0000-4000-8000-000000000008','20000000-0000-4000-8000-000000000002','30000000-0000-4000-8000-000000000005',700,70,0.15,'2027-01-12',8),
    ('50000000-0000-4000-8000-000000000009','20000000-0000-4000-8000-000000000002','30000000-0000-4000-8000-000000000006',100,10,0.1,'2027-08-31',16),
    ('50000000-0000-4000-8000-000000000010','20000000-0000-4000-8000-000000000003','30000000-0000-4000-8000-000000000001',9000,900,0.2,'2027-09-30',1),
    ('50000000-0000-4000-8000-000000000011','20000000-0000-4000-8000-000000000003','30000000-0000-4000-8000-000000000004',850,100,0.2,'2027-08-31',12),
    ('50000000-0000-4000-8000-000000000012','20000000-0000-4000-8000-000000000003','30000000-0000-4000-8000-000000000009',160,20,0.1,'2028-08-31',6),
    ('50000000-0000-4000-8000-000000000013','20000000-0000-4000-8000-000000000004','30000000-0000-4000-8000-000000000001',11000,1000,0.2,'2027-10-31',1),
    ('50000000-0000-4000-8000-000000000014','20000000-0000-4000-8000-000000000004','30000000-0000-4000-8000-000000000007',430,40,0.15,'2028-08-31',5),
    ('50000000-0000-4000-8000-000000000015','20000000-0000-4000-8000-000000000004','30000000-0000-4000-8000-000000000008',380,30,0.1,'2030-01-01',9),
    ('50000000-0000-4000-8000-000000000016','20000000-0000-4000-8000-000000000005','30000000-0000-4000-8000-000000000006',600,30,0.1,'2027-11-30',16),
    ('50000000-0000-4000-8000-000000000017','20000000-0000-4000-8000-000000000005','30000000-0000-4000-8000-000000000010',240,20,0.1,'2029-01-01',20),
    ('50000000-0000-4000-8000-000000000018','20000000-0000-4000-8000-000000000005','30000000-0000-4000-8000-000000000011',520,20,0.1,'2027-12-31',18),
    ('50000000-0000-4000-8000-000000000019','20000000-0000-4000-8000-000000000005','30000000-0000-4000-8000-000000000012',360,20,0.1,'2027-04-30',28),
    ('50000000-0000-4000-8000-000000000020','20000000-0000-4000-8000-000000000006','30000000-0000-4000-8000-000000000001',180,20,0.1,'2027-07-31',1),
    ('50000000-0000-4000-8000-000000000021','20000000-0000-4000-8000-000000000006','30000000-0000-4000-8000-000000000004',45,5,0.1,'2027-06-30',12),
    ('50000000-0000-4000-8000-000000000022','20000000-0000-4000-8000-000000000007','30000000-0000-4000-8000-000000000003',120,10,0.1,'2027-09-30',2),
    ('50000000-0000-4000-8000-000000000023','20000000-0000-4000-8000-000000000010','30000000-0000-4000-8000-000000000005',35,5,0.1,'2027-08-31',8)
  on conflict (facility_id, item_id, batch_expiry_date) do update set
    qty_on_hand = excluded.qty_on_hand,
    qty_reserved = excluded.qty_reserved,
    min_reserve_pct = excluded.min_reserve_pct,
    unit_cost = excluded.unit_cost;

  insert into public.flood_prone_spots (id, name, geom, kind, historical_depth_cm, notes)
  values
    ('60000000-0000-4000-8000-000000000001','Demo Mysore Road underpass',extensions.ST_SetSRID(extensions.ST_MakePoint(77.515,12.929),4326),'underpass',72,'Synthetic low-point hazard for route testing.'),
    ('60000000-0000-4000-8000-000000000002','Demo Nayandahalli low bridge',extensions.ST_SetSRID(extensions.ST_MakePoint(77.521,12.943),4326),'low_bridge',58,'Synthetic crossing; depth estimate is heuristic.'),
    ('60000000-0000-4000-8000-000000000003','Demo Kengeri lake bund junction',extensions.ST_SetSRID(extensions.ST_MakePoint(77.483,12.915),4326),'lake_bund',44,'Synthetic lake-bund road hazard.'),
    ('60000000-0000-4000-8000-000000000004','Demo Vrishabhavathi crossing',extensions.ST_SetSRID(extensions.ST_MakePoint(77.500,12.930),4326),'junction',86,'Synthetic valley crossing hazard.')
  on conflict (id) do update set
    name = excluded.name, geom = excluded.geom, kind = excluded.kind,
    historical_depth_cm = excluded.historical_depth_cm, notes = excluded.notes;
end;
$seed$;
