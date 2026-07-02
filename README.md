# 🏨 Grand Horizon Hotel — Reservation & Booking System

A full-featured, desktop-based **Hotel Reservation & Management System** built with Python, CustomTkinter, and MySQL. Designed with a clean multi-role architecture, it supports **Admin**, **Staff**, and **Guest** users, each with a tailored dashboard experience.

---

## 📸 Features at a Glance

| Feature | Description |
|---|---|
| 🔐 **Role-Based Access Control** | Admin, Staff, and Guest roles with separate dashboards |
| 📋 **Booking Management** | Create, update, check-in, check-out, and cancel reservations |
| 🏨 **Guest Self-Service Portal** | Guests browse available rooms, submit bookings, and manage reservations |
| 💳 **Payment Simulation** | Credit card payment flow with real-time validation |
| 📄 **Invoice Generation** | Auto-generated detailed invoices saved as `.txt` files |
| 📊 **Analytics Dashboard** | Live KPI cards: revenue, pending count, active check-ins, average booking value |
| 📈 **Visual Charts** | Matplotlib-powered bar and pie charts (revenue by room type, occupancy ratio) |
| 📥 **CSV Export** | Full operations & revenue ledger exportable to CSV |
| 🛡️ **Audit Log** | Admin-only system audit with aggregated performance breakdown |
| 🔄 **Async Operations** | Background threading with animated spinner overlay for heavy DB queries |

---

## 🗂️ Project Structure

```
hotel_reservation_system/
│
├── app.py              # Main application entry point — HotelApp window, login, signup, dashboards
├── auth.py             # SHA-256 password hashing and user authentication logic
├── db_connection.py    # MySQL connection manager with .env support
├── repository.py       # Data Access Layer — UserRepository, GuestRepository, RoomRepository, ReservationRepository
├── bookings.py         # Staff/Admin Booking Management tab (CRUD, check-in, check-out)
├── analytics.py        # Analytics tab — KPI cards, CSV export, Matplotlib charts, Audit Log
├── guest_portal.py     # Guest Dashboard — room browsing, booking request, payment, invoice
├── schema.sql          # Full MySQL DDL with seed data for immediate testing
└── .env                # Database connection credentials (not committed — see setup)
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Language** | Python 3.10+ |
| **GUI Framework** | [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) |
| **Database** | MySQL (via `mysql-connector-python`) |
| **Charts** | [Matplotlib](https://matplotlib.org/) + TkAgg backend |
| **Config** | `python-dotenv` for environment-based credentials |
| **Auth** | SHA-256 password hashing (`hashlib`) |

---

## ⚙️ Prerequisites

- Python **3.10** or higher
- MySQL Server **8.0** or higher (running locally or remotely)
- pip packages (see below)

---

## 🚀 Installation & Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/hotel_reservation_system.git
cd hotel_reservation_system
```

### 2. Install Python dependencies

```bash
pip install customtkinter mysql-connector-python matplotlib python-dotenv
```

### 3. Set up the database

Open your MySQL client and run the provided schema:

```bash
mysql -u root -p < schema.sql
```

This will:
- Create the `hotel_management` database
- Create all 4 normalized tables (`users`, `rooms`, `guests`, `reservations`)
- Seed default users and room inventory for immediate testing

### 4. Configure environment variables

Create a `.env` file in the project root (copy the example below):

```env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=hotel_management
```

> ⚠️ **Never commit your `.env` file.** Add it to `.gitignore`.

### 5. Run the application

```bash
python app.py
```

---

## 🔑 Default Login Credentials

These are seeded by `schema.sql` for testing purposes.

| Username | Password | Role |
|---|---|---|
| `admin` | `Black` | Admin |
| `staff` | `staff123` | Staff |
| `johndoe` | `guest123` | Guest |
| `janesmith` | `guest123` | Guest |
| `robertj` | `guest123` | Guest |

> 🔒 Passwords are stored as **SHA-256 hashes** in the database. Never stored in plaintext.

---

## 🧭 Usage Guide

### Admin / Staff Dashboard

After login, you are presented with two tabs:

#### 📋 Manage Bookings
- **Create** a new reservation by selecting a guest, room, check-in and check-out dates
- **Live cost calculation** updates as you fill in dates and room
- **Update** an existing booking (only for `Requested` or `Paid` statuses)
- **Check-In** a guest (marks room as `Occupied`)
- **Check-Out** a guest (releases room back to `Available`)
- **Cancel** a booking — *Admin role required*
- **Search** bookings by guest name or room number

#### 📊 Reporting & Analytics
- View live KPI summary cards (revenue, pending, active check-ins, avg value)
- **Recalculate** metrics on demand
- **Export** a full CSV report (executive summary + segment breakdown + transaction ledger)
- **Launch Visual Charts** (Matplotlib popup with bar chart + pie chart)
- **Audit Log** *(Admin only)* — per-room-type performance table with avg stay duration

---

### Guest Dashboard

Guests log in to a dedicated self-service portal with two tabs:

#### 🏨 Browse & Book Rooms
- View all **available rooms** filtered by room type
- Select a room, enter dates, and see **live price estimation**
- Submit a **booking request** (status: `Requested`)

#### 💳 My Reservations & Payments
- View full personal booking history with status indicators
- **Pay** a pending reservation via a simulated credit card form (with auto-formatting)
- **Cancel** a `Requested` booking
- **Download Invoice** as a `.txt` file (includes tourism tax breakdown)

---

### New Guest Registration

From the login screen, click **Register New Account** to self-register as a Guest:
- Username, password (min 6 characters), full name, email, and phone number
- All fields are validated client-side before submission
- Duplicate username and email checks are enforced

---

## 🗄️ Database Schema

The database is designed in **3rd Normal Form (3NF)** with 4 core tables:

```
users           — Authentication and role management
rooms           — Room inventory (number, type, price, status)
guests          — Guest profiles (linked to users for registered accounts)
reservations    — Booking records (foreign keys to guests & rooms)
```

**Reservation Status Lifecycle:**

```
Requested → Paid → CheckedIn → CheckedOut
     └──────────────────────→ Cancelled
```

**Optimized indexes** are applied on date range columns and room number for fast overlap detection and search.

---

## 🔒 Data Integrity & Concurrency

The application employs several mechanisms to prevent data inconsistencies:

- **Pessimistic row-level locking** (`SELECT ... FOR UPDATE`) on rooms and reservations before any state change
- **Atomic transactions** with explicit `START TRANSACTION` / `COMMIT` / `ROLLBACK`
- **Double-booking detection** using a date-overlap SQL query before confirming any reservation
- All state-changing operations (cancel, check-in, check-out, pay) validate the current status before proceeding

---

## 📦 .gitignore Recommendation

Add this to your `.gitignore` before pushing:

```gitignore
.env
__pycache__/
*.pyc
*.pyo
invoice_*.txt
hotel_revenue_report.csv
```

---

## 📝 License

This project is released for educational and personal use. Feel free to fork, extend, and adapt it.

---

## 🙏 Acknowledgements

- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) by Tom Schimansky
- [Matplotlib](https://matplotlib.org/) for charting support
- [mysql-connector-python](https://dev.mysql.com/doc/connector-python/en/) by Oracle
