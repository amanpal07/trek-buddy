# 🏔️ Trek Buddy

**Trek Buddy** is a role-based Trekking Management Application built with Flask, SQLite, and Bootstrap 5. It enables Admin, Trek Staff, and Trekkers to manage trekking activities efficiently.

## 🚀 Features

### Three User Roles
- **Admin** – Manage treks, approve staff, oversee bookings, blacklist users
- **Trek Staff** – View assigned treks, manage participants, update trek status
- **Trekker (User)** – Browse treks, book adventures, view history, edit profile

### Core Functionality
- 🔐 Role-based authentication with Flask-Login
- 📋 Full trek CRUD (Create, Read, Update, Delete)
- 👥 Staff approval workflow (pending → approved)
- 🎫 Booking system with overbooking prevention
- 🔍 Search & filter treks by name, location, and difficulty
- 📊 Admin dashboard with statistics overview
- 🚫 Blacklist/reactivate users and staff
- 📱 Responsive Bootstrap 5 UI

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| Backend   | Flask (Python) |
| Frontend  | Jinja2 + HTML + CSS + Bootstrap 5 |
| Database  | SQLite |
| Auth      | Flask-Login |

## 📦 Setup & Installation

```bash
# Clone the repository
git clone https://github.com/amanpal07/trek-buddy.git
cd trek-buddy

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the application
python run.py
```

Open **http://localhost:5000** in your browser.

## 🔑 Default Admin Credentials

| Username | Password |
|----------|----------|
| `admin`  | `admin123` |

## 📁 Project Structure

```
trek-buddy/
├── app/
│   ├── __init__.py          # App factory
│   ├── models.py            # SQLite models & helpers
│   ├── routes/
│   │   ├── admin.py         # Admin routes
│   │   ├── auth.py          # Login/Register/Logout
│   │   ├── staff.py         # Staff routes
│   │   └── user.py          # Trekker routes
│   ├── templates/
│   │   ├── base.html        # Base layout
│   │   ├── auth/            # Login & Register pages
│   │   ├── admin/           # Admin dashboard, trek CRUD, staff/user management
│   │   ├── staff/           # Staff dashboard, trek detail
│   │   └── user/            # User dashboard, history, profile
│   └── static/
│       └── style.css        # Custom styles
├── run.py                   # Entry point
├── requirements.txt
└── README.md
```

## 📝 License

This project is for educational purposes.
