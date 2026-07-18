# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a **Trekking Management Application** — a role-based web app for managing trekking activities. The authoritative requirements live in `context.txt` (read it before making design decisions). There is no existing implementation yet; this is a greenfield build.

Three roles interact with the system:
- **Admin** — pre-existing superuser. No registration flow; must be seeded into the DB at startup.
- **Trek Staff** — self-register, but require Admin approval before the dashboard is accessible.
- **User / Trekker** — self-register and book treks.

## Mandated Tech Stack (HARD CONSTRAINTS — do not deviate)

- **Back-end:** Flask.
- **Front-end:** Jinja2 templating + HTML + CSS + **Bootstrap only** (no other CSS framework is permitted).
- **Database:** **SQLite only** (no other database allowed).
- **JavaScript:** Must NOT be used to implement the core requirements / business logic. Keep core behavior server-side in Flask. HTML5 form validation is acceptable.
- **Database creation:** Must be done **programmatically** (models / schema-creation code / seed scripts). Manual creation via DB Browser for SQLite is forbidden.
- **Demoability:** Everything must run locally on a single machine.

## Core Business Rules (enforce in backend logic)

These are the rules that define correctness — implement and validate them server-side:
- **No overbooking:** a booking must not exceed a trek's available slots.
- **Staff scoping:** only the staff member *assigned* to a trek may manage it.
- **Booking gate:** users may book a trek only when its status is `Open`.
- **History:** maintain complete booking history per user; Admin can view all historical trekking data.

## Intended Data Model (from `context.txt`)

Use these entities as the backbone; fields marked "+ extras" may be extended as needed.

- **Trek:** Trek ID, Name, Location, Difficulty (Easy / Moderate / Hard), Duration (days), Available Slots, Assigned Staff ID, Status (Pending / Approved / Open / Closed / Completed), Start Date, End Date.
- **Booking:** Booking ID, User ID, Trek ID, Booking Date, Status (Booked / Cancelled / Completed).
- **Staff Profile:** Staff ID, Name, Contact Details, Assigned Trek(s), Status (e.g. pending approval / approved / blacklisted).
- **User (Trekker):** self-registered account with profile (editable).
- **Admin:** seeded superuser (no registration).

## Role-Based Functionality (high level)

- **Admin:** dashboard with counts (treks, users, staff, bookings); CRUD on treks; approve & blacklist staff; assign staff to treks; view all users/staff/treks/bookings; search by name or ID; blacklist users/staff.
- **Trek Staff:** register/login → approval-gated dashboard; view assigned treks; update slots and trek status; view/manage participant list; mark trek started/completed.
- **User:** register/login; view approved/open treks; search/filter by difficulty & location; book treks; view booking status & trekking history; edit profile.

## Recommended (optional) Additions

- Role-based access control via **Flask-Login** or **Flask-Security**.
- API resources (e.g. **Flask-RESTful**) returning JSON for treks/users/bookings.
- Backend validation inside Flask controllers.
- Charts for trekking statistics (popular treks, bookings).
- Responsive, clean Bootstrap UI.

## Architecture Guidance

Organize the app so the mandated constraints are obvious and testable:
- **Models layer** that creates SQLite tables programmatically and seeds the Admin user on first run.
- **Routes organized by role** (blueprints for admin / staff / user / auth) with server-side access-control checks enforcing the business rules above.
- **Templates** rendered with Jinja2 + Bootstrap; no client-side JS for core flows.
- Keep core logic (slot checks, status gates, assignment checks) in the back-end so it cannot be bypassed from the front-end.
