## PostgreSQL review

Apply these checks to PostgreSQL statements and storage paths. Confirm the
dialect first. Do not assume Supabase hosting or PostgreSQL behavior for SQLite.

- Walk the migration with existing rows and mixed application versions.
  Check defaults, constraints, backfills, index creation and transaction
  boundaries for blocking locks, incompatible writes and partial upgrades.
- For concurrent readers and writers, trace two transactions performing
  the same operation. Check isolation assumptions, unique constraints, lock
  order, conflict handling, rollback and retry effects on counters or jobs.
- Match filters, joins, ordering and pagination to visible indexes. Check
  for unbounded result sets, repeated per-row queries, or connections held
  while waiting for external calls. Avoid inventing query plans or row counts.
- Check tenant scoping, changes in row visibility and role assumptions where
  applicable. Identify which caller or existing row would see a changed result.
