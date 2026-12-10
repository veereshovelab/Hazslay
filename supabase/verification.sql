-- Single read-only statement so the Supabase CLI returns one result set.
select jsonb_build_object(
  'tables', coalesce((
    select jsonb_agg(
      jsonb_build_object(
        'table', c.relname,
        'rls_enabled', c.relrowsecurity,
        'rls_forced', c.relforcerowsecurity,
        'policy_count', (
          select count(*)
          from pg_policies p
          where p.schemaname = n.nspname and p.tablename = c.relname
        )
      ) order by c.relname
    )
    from pg_class c
    join pg_namespace n on n.oid = c.relnamespace
    where n.nspname = 'public' and c.relkind in ('r', 'p')
  ), '[]'::jsonb),
  'policies', coalesce((
    select jsonb_agg(
      jsonb_build_object(
        'table', tablename,
        'name', policyname,
        'roles', roles,
        'command', cmd,
        'using', qual,
        'with_check', with_check
      ) order by tablename, policyname
    )
    from pg_policies
    where schemaname = 'public'
  ), '[]'::jsonb),
  'indexes', coalesce((
    select jsonb_agg(
      jsonb_build_object(
        'table', tablename,
        'name', indexname,
        'definition', indexdef
      ) order by tablename, indexname
    )
    from pg_indexes
    where schemaname = 'public'
  ), '[]'::jsonb),
  'client_role_grants', coalesce((
    select jsonb_agg(
      jsonb_build_object(
        'table', table_name,
        'role', grantee,
        'privilege', privilege_type
      ) order by table_name, grantee, privilege_type
    )
    from information_schema.role_table_grants
    where table_schema = 'public'
      and grantee in ('anon', 'authenticated')
  ), '[]'::jsonb)
) as verification;
