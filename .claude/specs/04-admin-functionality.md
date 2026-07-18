# Spec: Admin Functionality

## Overview
Admin is the superuser role in Trek Buddy and the control center for the whole
system. **Status note (read this first):** admin functionality is *already
implemented* in the repo — `app/routes/admin.py` (blueprint `admin`,
`url_prefix="/admin"`) provides the dashboard, full trek CRUD, staff
approve/blacklist/activate, user blacklist/activate, staff-to-trek assignment,
and a bookings overview, and `app/templates/admin/*` already renders all of it
with Bootstrap. This spec therefore does **not** build the feature from scratch
— it (a) documents the existing admin surface and the server-side business
rules it enforces, and (b) surfaces the gaps found during review so the step can
be marked done. The most notable gap is that the "Assign Staff" control is
rendered but never persisted, so staff cannot actually be assigned to a trek
from the UI today. The definition of done includes a verification pass against
the running app.

## Depends on
- **01-database-setup** — `users`, `treks`, `bookings` tables, indexes, and the
  seeded admin (`admin`/`admin123`) must exist. Admin reads/writes all three.
- **02-registration** — staff/users must be able to register so the admin has
  accounts to approve, blacklist, and assign.
- **03-authentication-page** — admin login + the `admin_required` gate must work
  so only the seeded admin (role=`admin`) reaches these routes.

## Routes
The following admin routes already exist in `app/routes/admin.py`, all behind
the `@admin_required` decorator (which redirects to `auth.login` if the current
user is not an admin). They are part of the admin surface this spec covers:

- `GET /admin/dashboard` — counts (treks, users, staff, bookings, pending staff,
  open treks) + recent bookings — **admin**
- `GET /admin/treks` — list treks, searchable by name/location/ID — **admin**
- `GET|POST /admin/treks/add` — create a trek — **admin**
- `GET|POST /admin/treks/<int:trek_id>/edit` — update a trek (recomputes
  `available_slots = total_slots − booked`) — **admin**
- `POST /admin/treks/<int:trek_id>/delete` — delete a trek (cascades bookings) —
  **admin**
- `POST /admin/treks/<int:trek_id>/assign` — set `assigned_staff_id` — **admin**
  *(currently unused by any template — see Files to change)*
- `GET /admin/staff` — list staff, searchable by name/ID — **admin**
- `POST /admin/staff/<int:staff_id>/approve` — set staff `status='active'` —
  **admin**
- `POST /admin/staff/<int:staff_id>/blacklist` — set staff `status='blacklisted'`
  — **admin**
- `POST /admin/staff/<int:staff_id>/activate` — re-activate a staff member —
  **admin**
- `GET /admin/users` — list trekkers, searchable by name/ID — **admin**
- `POST /admin/users/<int:uid>/blacklist` — set user `status='blacklisted'` —
  **admin**
- `POST /admin/users/<int:uid>/activate` — re-activate a user — **admin**
- `GET /admin/bookings` — all bookings joined to user + trek — **admin**

No *new* routes are introduced by this step; these are documented/validated.

## Database changes
None required at the schema level. Admin uses the existing `users`, `treks`, and
`bookings` tables as defined in `app/models.py` (verified): it reads counts,
writes `treks` rows, flips `users.status`, and joins `bookings` to `users`/`treks`.
The `treks.assigned_staff_id` column already exists (FK to `users` with `ON DELETE
SET NULL`), so staff assignment needs only the route to persist it — no migration.

## Templates
- **Create:** None — all admin templates already exist and extend `base.html`:
  `admin/dashboard.html`, `admin/treks.html`, `admin/trek_form.html`,
  `admin/staff.html`, `admin/users.html`, `admin/bookings.html`.
- **Modify:** (optional hardening to close the assignment gap — see Files to change)
  - `admin/trek_form.html` — the "Assign Staff" `<select name="staff_id">` is
    already rendered; ensure `add_trek`/`edit_trek` actually persist the chosen
    value (or remove the control if assignment moves to the treks list).
  - `admin/treks.html` — optionally wire a small assignment control/form to the
    existing `assign_staff` route so staff can be assigned from the trek list.

## Files to change
- `app/routes/admin.py` — **close the staff-assignment gap:**
  1. `add_trek()` POST should read `staff_id` (optional, may be empty) and pass it
     into the `INSERT INTO treks (... assigned_staff_id ...)`.
  2. `edit_trek()` POST should read `staff_id` and `UPDATE treks SET
     assigned_staff_id = ?` alongside the other columns.
  3. Confirm the standalone `assign_staff` route stays (used if assignment is
     exposed on the treks list) or is removed if assignment moves into the form.
- `app/templates/admin/trek_form.html` (optional) — keep the "Assign Staff"
  dropdown and ensure it posts `staff_id` through the same form.
- `app/templates/admin/treks.html` (optional) — if assignment is exposed on the
  list, add a minimal POST form per row hitting `assign_staff`.
- No other files *must* change for correctness — the admin surface works today
  for everything except staff assignment.

## Files to create
None.

## New dependencies
No new dependencies. Project already pins `Flask`, `Flask-Login`, `Flask-WTF`,
`Werkzeug`.

## Rules for implementation
- No SQLAlchemy or ORMs — `app/models.py` uses raw `sqlite3`; keep it that way.
- Parameterised queries only (`?` placeholders) — already true throughout
  `admin.py`; never string-format SQL. The search handlers already use
  `LIKE ?` with `%{q}%` and `id = ?` for ID search — keep this pattern.
- Passwords hashed with Werkzeug `generate_password_hash` / `check_password_hash`;
  the admin never touches password creation (it only flips `status`), so the
  hashing scheme is untouched by this step.
- Use CSS variables / Bootstrap classes only — every admin template extends
  `base.html`, uses Bootstrap utility/component classes, and references only the
  `--tb-*` CSS variables (no hardcoded hex in markup). Keep it that way.
- All templates extend `base.html` — already true; keep it.
- No JavaScript for core business logic — access control, slot recomputation, and
  status flips all stay server-side. (HTML5 `required` on the trek form and a
  Bootstrap `confirm()` on delete are acceptable enhancement only; note the
  `onclick="return confirm(...)"` in `treks.html` is a native browser confirm, not
  app logic — fine, but core deletion still requires the POST + `@admin_required`.)
- Keep the `@admin_required` gate on every admin route — never relax it.
- Enforce business rules server-side: only an admin may change trek `status`
  (the booking gate keys off `Open`); `available_slots` recompute on edit must
  never drop below `0` or above `total_slots` (DB `CHECK` already backs this).

## Definition of done
A testable checklist — verify by running the app at `http://localhost:5000` as
the seeded admin (`admin` / `admin123`):
- [ ] Logged in as admin, `/admin/dashboard` shows correct counts (treks, users,
      staff, bookings, pending staff, open treks) and up to 5 recent bookings.
- [ ] `/admin/treks` lists all treks; searching by name, location, or numeric ID
      returns the matching row(s); clearing the search restores the full list.
- [ ] `Add Trek` creates a trek; `available_slots` equals `total_slots` on create;
      invalid input (missing name/location) flashes danger and re-renders.
- [ ] `Edit Trek` persists changes and recomputes `available_slots = total_slots −
      booked` (never negative, never above `total_slots`).
- [ ] `Delete Trek` removes the trek and its bookings (CASCADE verified).
- [ ] **Staff assignment works:** choosing a staff member on the trek form (or via
      the list control) sets `treks.assigned_staff_id`, and the treks list shows
      the assigned staff; a staff member can thereafter see that trek on their
      dashboard.
- [ ] `/admin/staff` lists staff; a `pending` staff member can be **approved**
      (status→`active`) and later **blacklisted** / **re-activated**; each action
      flashes and redirects back to the staff list.
- [ ] `/admin/users` lists trekkers; a user can be **blacklisted** and
      **re-activated**; the change is reflected on their next login (blacklisted
      users are blocked at login per spec 03).
- [ ] `/admin/bookings` shows every booking joined to its user and trek, newest
      first.
- [ ] A non-admin (staff/user, or a logged-out visitor) hitting any `/admin/*`
      URL is redirected to `auth.login` with an "Access denied" flash.
- [ ] All six admin templates extend `base.html`, render flashed messages, use
      Bootstrap classes, and reference only `--tb-*` CSS variables (no hardcoded
      hex); no client-side JS drives core admin logic.
- [ ] `PRAGMA foreign_key_check` returns no violations; app boots with no new pip
      dependencies.
