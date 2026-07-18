# Spec: Registration

## Overview
Self-registration is the on-ramp for two of the three roles in Trek Buddy:
**Trek Staff** and **User (Trekker)**. Admin is seeded and has no
registration path. This feature lets a visitor create an account through a
Bootstrap form; the role they pick determines their starting state — Trekkers
are immediately `active`, Staff are created `pending` and must be approved by
Admin before their dashboard is reachable (see `app/routes/auth.py` login gate
and the existing `register_user` in `app/models.py`).

**Status note (read this first):** registration is *already implemented* in the
repo as part of the foundational step. This spec therefore does **not** introduce
the feature from scratch — it (a) documents the existing flow, and (b) hardens
the real gaps found during review so the registration step can be marked done:
no server-side email-format validation, no clear duplicate-username/email
feedback, and a soft `experience` requirement for staff that is not enforced.
The definition of done includes a verification pass confirming the end-to-end
flow works in the running app.

## Depends on
- **01-database-setup** — the `users` table, `db_init()` seeding the admin, and
  the `register_user` / `authenticate_user` helpers this step relies on must
  exist. (Already complete in the repo.)

## Routes
- `GET|POST /register` — render the registration form and process submissions —
  **public** (no login required; redirects away if already authenticated).
- `GET|POST /login` — login endpoint registration points to (exists; not changed
  by this step, listed for context). — **public**

No *new* route is introduced. The `/register` route is an existing one that this
spec refines.

## Database changes
None required at the schema level — the `users` table already carries every
column registration needs (`username`, `email`, `password`, `role`, `status`,
`full_name`, `phone`, `bio`, `experience`, `created_at`), and registration
inserts into it with parameterised queries.

Optional hardening (only if the implementation chooses to surface friendlier
messages without catching `IntegrityError`): none — keep the `UNIQUE`
constraints on `username`/`email` as the source of truth. **No new tables,
columns, or migrations.**

## Templates
- **Create:** none — `app/templates/auth/register.html` already exists.
- **Modify:** `app/templates/auth/register.html` (only if implementation opts to
  tweak field labels/validation hints, e.g. mark `experience` required for
  staff). Otherwise no change is required; the template already extends
  `base.html`, uses Bootstrap, and applies only CSS variables from `style.css`.

## Files to change
- `app/routes/auth.py` — harden the `register()` POST handler:
  1. Validate email format server-side (regex / `email_validator`-free stdlib
     check) before insert; reject with a clear flash if malformed.
  2. When `register_user()` returns `False`, translate the `IntegrityError`
     message into a human, non-leaky flash (e.g. "Username already taken." /
     "Email already registered.") instead of dumping the raw exception.
  3. If `role == "staff"`, require a non-empty `experience` field (it is the
     staff member's profile detail per `context.txt`) — flash and re-render if
     missing.
  4. Keep existing checks: required fields present, `password == confirm`,
     `len(password) >= 4`, `role in (user, staff)`.
- `app/models.py` — improve `register_user()`'s failure message only (no schema
  change): keep the parameterised `INSERT`, but have it return a cleaner
  duplicate-message string, or leave message handling to the route. Do **not**
  change the password-hashing approach (`werkzeug.generate_password_hash`).

## Files to create
None.

## New dependencies
No new dependencies. (Flask, Flask-Login, Flask-WTF, Werkzeug already pinned in
`requirements.txt`; email validation uses stdlib `re`, no new package.)

## Rules for implementation
- No SQLAlchemy or ORMs — raw `sqlite3` only, consistent with `app/models.py`.
- Parameterised queries only (`?` placeholders); never string-format SQL.
- Passwords hashed with `werkzeug` (`generate_password_hash`); never store or
  log plaintext.
- Keep core validation server-side in Flask — do not rely on HTML5 attributes
  alone (they are bypassable). HTML5 `required`/`type=email` may stay as
  progressive enhancement only.
- All templates extend `base.html`; use Bootstrap + CSS variables from
  `style.css` — never hardcode hex values; no client-side JS for the core
  registration logic.
- Admin identity is never user-creatable: the form only offers `user` and
  `staff`; server rejects any other role value.
- Staff registration must result in `status = 'pending'` (already done) so the
  login gate blocks the dashboard until Admin approves.

## Definition of done
A testable checklist — verify by running the app at `http://localhost:5000`:
- [ ] `GET /register` renders the Bootstrap form; fields: full name, username,
      email, phone, password, confirm password, role select (Trekker/Staff),
      experience/bio textarea. Form extends `base.html` and uses CSS variables.
- [ ] Registering a **Trekker** with valid data redirects to `/login` and shows
      a success flash; logging in lands on `user.dashboard`.
- [ ] Registering as **Staff** with valid data creates the account with
      `status = 'pending'`; login shows "pending admin approval" and does NOT
      reach `staff.dashboard`.
- [ ] Duplicate **username** is rejected with a clear flash and the form is
      re-rendered (no raw exception text leaks to the user).
- [ ] Duplicate **email** is rejected with a clear flash.
- [ ] Malformed email (e.g. `foo@`, `foo.com`) is rejected server-side with a
      clear flash — not just HTML5.
- [ ] `password != confirm` and `password < 4 chars` are each rejected.
- [ ] Staff registration with empty `experience` is rejected and re-rendered.
- [ ] A role value other than `user`/`staff` in the POST body is rejected
      (no way to self-assign `admin`).
- [ ] Admin still logs in with seeded `admin`/`admin123`; the admin user cannot
      be accidentally created via the registration form.
- [ ] Reset (`rm instance/trekbuddy.db`, restart) regenerates the DB with admin
      seeded and registration still works end-to-end. No new pip dependencies.
