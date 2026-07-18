# Spec: Database Setup

## Overview
The Trek Buddy database is already implemented and functional: `app/models.py`
provides `db_init()` which creates the `users`, `treks`, and `bookings` tables
programmatically (SQLite) and seeds the Admin user (`admin`/`admin123`), and
`app/__init__.py` calls `db_init()` on app startup so the schema is created and
seeded on first run. This step therefore does not introduce the database — it
hardens the *existing* schema so the core business rules from `CLAUDE.md` are
enforced at the database layer rather than relying solely on application code.
Concretely it adds slot-bounds checks, referential-integrity delete behaviour,
and search indexes needed for the name/ID search that Admin, Staff, and Users
all depend on.

## Depends on
None — this is the foundational step (step 01).

## Routes
No new routes. Database hardening is internal; no URL surface is added.

## Database changes
All changes are made inside `db_init()` in `app/models.py` using
`CREATE TABLE IF NOT EXISTS` (idempotent — safe to re-run on an existing DB;
note SQLite cannot `ADD CHECK`/`ADD CONSTRAINT` to an existing table via ALTER,
so structural changes require a one-time DB reset/recreate — see Definition of Done).

1. **Slot bounds (no-overbooking at DB level).** Add `CHECK` constraints to `treks`:
   - `available_slots >= 0`
   - `available_slots <= total_slots`
   This backs the "No overbooking" business rule with a hard DB guarantee.

2. **Booking party size.** Add `CHECK (num_people >= 1)` to `bookings`.

3. **Referential integrity on delete.** Define explicit `ON DELETE` behaviour:
   - `treks.assigned_staff_id` → `FOREIGN KEY ... REFERENCES users(id) ON DELETE SET NULL`
     (deleting a staff member unassigns their treks instead of failing/orphaning).
   - `bookings.user_id` → `FOREIGN KEY ... REFERENCES users(id) ON DELETE CASCADE`
   - `bookings.trek_id` → `FOREIGN KEY ... REFERENCES treks(id) ON DELETE CASCADE`
     (deleting a trek/user removes their bookings rather than leaving orphans).

4. **Search indexes** (support "search by name or ID" from `context.txt`):
   - `CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)`
   - `CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)`
   - `CREATE INDEX IF NOT EXISTS idx_treks_name ON treks(name)`
   - `CREATE INDEX IF NOT EXISTS idx_treks_location ON treks(location)`
   - `CREATE INDEX IF NOT EXISTS idx_bookings_trek ON bookings(trek_id)`

No new tables are introduced in this step. A separate `staff_profiles` table is
**out of scope** — staff data is intentionally co-located in `users` (role=`staff`)
and assigned treks are derived via `treks.assigned_staff_id`, consistent with the
current design. Revisit only if a distinct staff-only schema is later required.

## Templates
No template changes.

## Files to change
- `app/models.py` — extend the `treks` and `bookings` `CREATE TABLE` statements
  with the `CHECK` constraints and `ON DELETE` clauses above, and add the
  `CREATE INDEX IF NOT EXISTS` statements inside `db_init()`.

## Files to create
None.

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs — raw `sqlite3` only, consistent with `app/models.py`.
- Parameterised queries only (`?` placeholders) — never string-format SQL.
- Passwords already hashed with `werkzeug` (`generate_password_hash`); do not
  alter the hashing approach in this step.
- All `CREATE TABLE` / `CREATE INDEX` statements must use `IF NOT EXISTS` so the
  function stays idempotent and safe to call on every app start.
- Keep `PRAGMA foreign_keys = ON` (already set in `get_db()`); the new `ON DELETE`
  clauses only take effect while it is enabled.
- Do not add CSS/template changes (N/A for this step); if any UI follows, it must
  extend `base.html` and use CSS variables per `CLAUDE.md`.

## Definition of done
- [ ] `app/models.py` `db_init()` contains the slot-bounds `CHECK`s, `num_people >= 1`
      check, and the three `ON DELETE` clauses.
- [ ] `db_init()` creates the five search indexes with `IF NOT EXISTS`.
- [ ] The schema recreates cleanly: deleting `instance/trekbuddy.db` and starting
      the app regenerates all tables + indexes + the seeded admin with no errors.
- [ ] `PRAGMA foreign_key_check` returns no violations after seeding.
- [ ] Manual verification: insert a trek with `available_slots > total_slots` (or a
      negative value) and confirm SQLite rejects it; delete a staff user and confirm
      their `treks.assigned_staff_id` becomes NULL; delete a trek and confirm its
      `bookings` rows are removed.
- [ ] App boots and the admin can log in at `http://localhost:5000` with
      `admin` / `admin123`.
- [ ] No new pip dependencies added.
