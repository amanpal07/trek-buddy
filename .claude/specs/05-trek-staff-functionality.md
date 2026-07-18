# Spec: Trek Staff Functionality

## Overview
Trek Staff are guides who run the treks Admins create and assign to them. This
step formalizes the Staff capability set from `context.txt` Core Features §3 and
maps it to the routes already present in `app/routes/staff.py`. A staff member
must self-register (spec 02), be approved by an Admin (spec 04), and only then
reach the staff dashboard. Once active and assigned a trek, a staff member can
view their assigned treks, view the participant list, update each trek's status
(`Open`/`Closed`/`Completed`) and available slots, and mark a trek completed.
Every staff action is **scoped to treks where `assigned_staff_id` equals the
current user** — this is the "staff scoping" business rule from `CLAUDE.md` and
is already enforced server-side. Items already implemented are marked **[done]**;
hardening/completeness items are listed under Rules and Definition of done.

## Depends on
- `01-database-setup` — `users`, `treks`, `bookings` schema, slot bounds, FKs.
- `02-registration` — staff self-register with `status='pending'`.
- `03-authentication-page` — staff login via the shared auth flow.
- `04-admin-functionality` — Admin approves staff and assigns them to treks;
  without an assignment the staff dashboard is empty.

## Routes
All existing staff routes (blueprint `staff`, all `@staff_required`):
- `GET  /dashboard` — assigned treks + booked count per trek — **access: staff (active)** **[done]**
- `GET  /trek/<id>` — trek detail + Booked participant list — **access: staff (active, assigned)** **[done]**
- `POST /trek/<id>/update` — set status + available slots — **access: staff (active, assigned)** **[done]**

No new URL surface is strictly required; remaining work is validation and
consistency of the existing endpoints.

## Database changes
No new tables or columns required — the existing `treks` schema
(`status` in `Pending/Approved/Open/Closed/Completed`, `available_slots`,
`total_slots`, `assigned_staff_id`) and `bookings` (`status`, `user_id`,
`trek_id`) already support every Staff action. The DB `CHECK` already enforces
`0 <= available_slots <= total_slots`.

Note on terminology: `context.txt` says staff can "mark trek as started/completed".
There is no `Started` status in the schema; **"started" is represented by
`Open`** and **"completed" by `Completed`**. The staff update endpoint should
treat `Open` as the started/live state and `Completed` as finished.

## Templates
- **Create:** none required (templates already exist):
  - `app/templates/staff/dashboard.html`
  - `app/templates/staff/trek_detail.html`
- **Modify (recommended for completeness):**
  - `staff/dashboard.html` — show each trek's `available_slots`/`total_slots`
    capacity and a `status` badge; surface an explicit "Approve pending" hint
    is not needed here, but show an empty-state message when no treks are
    assigned yet.
  - `staff/trek_detail.html` — render a `status` badge, show capacity, and (if
    the optional participant-removal action below is added) include a small
    cancel action per participant.

## Files to change
- `app/routes/staff.py` — apply hardening rules below (slot bounds validation,
  valid-status guard, optional participant removal).
- `app/templates/staff/*.html` — minor UI consistency edits above.

## Files to create
None. (Spec captures completion of an already-implemented feature.)

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs — raw parameterised `sqlite3` only (already the case).
- Parameterised queries only — never interpolate values into SQL (already the case).
- Passwords hashed with werkzeug — staff register via spec 02 flow; never
  re-hashed by this step.
- Use CSS variables — never hardcode hex values (match `app/static/style.css`).
- All templates extend `base.html` (already the case).
- `@staff_required` must wrap every staff route (already the case). It already
  enforces `role == 'staff'` **and** `status == 'active'`; keep this so a
  pending/blacklisted staff cannot reach any dashboard.
- **Staff scoping is mandatory and server-side:** every `trek_detail` and
  `update_trek` query must filter by `assigned_staff_id = current_user.id`
  (already the case) so a staff member can never read or mutate another staff
  member's trek. Re-assert this in any new endpoint.
- **Slot bounds on update:** `update_trek` accepts `available_slots` directly;
  validate it server-side against `0 <= available_slots <= total_slots` *before*
  the `UPDATE`. The DB `CHECK` will reject out-of-range values with a 500 —
  catch it with a friendly flash instead. Do not let staff raise slots above
  `total_slots` or below 0.
- **Valid status only:** restrict the staff-settable statuses to
  `Open` / `Closed` / `Completed` (already enforced); never let staff set
  `Pending`/`Approved` (those are Admin lifecycle states).
- Optional: allow a staff member to cancel a *participant's* booking on their
  own trek (refunding the slot, mirroring the user cancel logic) — only if
  "manage participant list" is interpreted to include removal. Keep it scoped
  to the assigned trek and never below 0 / above total slots.
- No JavaScript for core logic — all scoping, slot/status updates happen
  server-side; Bootstrap + HTML5 form validation only.

## Definition of done
Each item must be verifiable by running the app locally:
1. **Approval gate** — a freshly registered `staff` with `status='pending'`
   who logs in is redirected away from `/staff/dashboard` with a clear
   "not active" message; after Admin approves (spec 04) the dashboard loads.
2. **Assigned-only view** — `/staff/dashboard` lists only treks where
   `assigned_staff_id` equals the logged-in staff; an unassigned staff sees an
   empty state, not other staff's treks.
3. **Scoping enforced** — requesting `/staff/trek/<id>` or `/staff/trek/<id>/update`
   for a trek assigned to *another* staff returns a "not assigned to you" flash
   and no data leak.
4. **Participant list** — the trek detail page shows all `Booked` participants
   (username, full name, email, phone) for the assigned trek.
5. **Status update** — staff can set a trek to `Open`, `Closed`, or
   `Completed`; an invalid status is rejected with a danger flash and no change.
6. **Slot bounds** — staff can change `available_slots` within
   `[0, total_slots]`; out-of-range values are rejected (no 500, friendly flash)
   and never drive `available_slots` below 0 or above `total_slots`.
7. **No JS for core logic** — scoping, slot/status updates, and (if added)
   participant removal all happen server-side in Flask.
