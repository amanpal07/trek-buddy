# Spec: Authentication Page

## Overview
This step delivers the authentication surface for Trek Buddy: the login page,
the self-registration page, and logout. It is the front door for all three
roles — Admin (seeded), Trek Staff (approve-gated), and Trekkers. The backend
logic for auth (Flask-Login sessions, Werkzeug password hashing, role-based
redirect, pending/blacklisted gating) already exists from earlier steps, so
this step *documents, validates, and polishes* that surface: confirming the
routes, templates, and styling obey the project's hard constraints and present
a clean, consistent, Bootstrap-only entry point into the app. The goal is a
demoable, accessible auth page that cannot be bypassed from the front-end
because all decisions are enforced server-side.

## Depends on
- **Step 01 — Database Setup:** the `users` table, schema, and seeded admin
  (`admin` / `admin123`) must exist. Auth reads/writes `users`.

## Routes
All routes already exist in `app/routes/auth.py` (blueprint `auth`). No new
routes are added by this step, but they are part of the auth-page surface and
must remain correct:

- `GET /login` — render login page — public
- `POST /login` — authenticate + start session — public
- `GET /register` — render registration page — public
- `POST /register` — create user (staff → `pending`) — public
- `GET /logout` — end session — logged-in
- `GET /` — redirect to `auth.login` (root entry) — public

Server-side guarantees these routes must preserve:
- Invalid credentials → flash danger, re-render login.
- `blacklisted` user → blocked at login with a danger flash.
- `staff` with `status='pending'` → blocked at login, told to wait for approval.
- On success, redirect by role (`admin.dashboard` / `staff.dashboard` /
  `user.dashboard`).
- Already-authenticated visitors to `/login` or `/register` are redirected by
  role (no double-login).

## Database changes
No database changes. Auth uses the existing `users` table
(`username`, `email`, `password`, `role`, `status`, `full_name`, `phone`,
`experience`). Staff registrations correctly land with `status='pending'`
(`register_user` already sets this).

## Templates
- **Create:** None — `auth/login.html` and `auth/register.html` already exist
  and extend `base.html`.
- **Modify:** (optional polish, all optional and non-breaking)
  - `app/templates/auth/login.html` — ensure it renders inside the existing
    `.auth-wrapper` / `.auth-card` shell with Bootstrap form classes; keep the
    "Create one" link to registration; confirm no raw JS for core logic.
  - `app/templates/auth/register.html` — keep the role selector (User/Staff)
    and the "staff requires approval" hint; keep server-side validation as the
    source of truth (HTML5 `required`/`minlength` are acceptable enhancement
    only).
  - `app/templates/base.html` — the navbar is correctly hidden when
    `current_user.is_authenticated` is false, so auth pages show only the
    centered card. Confirm the global flash-message block renders auth
    feedback (it does via `get_flashed_messages`).

## Files to change
- No files *must* change for correctness — the auth page works today.
- May touch for polish (optional): `app/templates/auth/login.html`,
  `app/templates/auth/register.html`, `app/static/style.css` (only CSS
  variables already defined in `:root`, never new hex literals).

## Files to create
None.

## New dependencies
No new dependencies. Project already pins `Flask`, `Flask-Login`, `Flask-WTF`,
`Werkzeug`.

## Rules for implementation
- No SQLAlchemy or ORMs — `app/models.py` uses raw `sqlite3`; keep it that way.
- Parameterised queries only (`?` placeholders) — already true in
  `authenticate_user` / `register_user`; never string-format SQL.
- Passwords hashed with Werkzeug `generate_password_hash` /
  `check_password_hash`; do not change the hashing scheme.
- Use CSS variables — both auth templates rely on `--tb-*` variables defined in
  `app/static/style.css` (e.g. `--tb-primary`, `--tb-gradient`,
  `--tb-surface`); never hardcode hex values in markup.
- All templates extend `base.html` — already true; keep it.
- No JavaScript for core business logic — login/register decisions stay
  server-side. HTML5 form validation attributes are acceptable.
- Bootstrap only — already loaded via CDN in `base.html`; do not add another
  CSS framework.
- Keep the root `/` redirect to `auth.login` (already in `app/__init__.py`).

## Definition of done
- [ ] Visiting `http://localhost:5000/` redirects to the login page.
- [ ] Login with seeded admin (`admin` / `admin123`) succeeds and lands on the
      admin dashboard.
- [ ] Login with a wrong password shows a danger flash and re-renders login
      (no session created).
- [ ] Registering as a Trekker (`user`) succeeds and the new account can log in
      immediately.
- [ ] Registering as Staff creates the account with `status='pending'` and the
      user is blocked at login with an "awaiting approval" message.
- [ ] A `blacklisted` user cannot log in and sees the blacklist message.
- [ ] Logout ends the session and returns to the login page.
- [ ] Both auth pages extend `base.html`, render flash messages, use Bootstrap
      classes, and reference only `--tb-*` CSS variables (no hardcoded hex).
- [ ] No new pip dependencies and no ORM / no client-side core logic.
