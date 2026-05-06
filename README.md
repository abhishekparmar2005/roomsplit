# RoomSplit 🏠

A simple Django web app for tracking shared expenses between roommates.

## Quick Setup

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 2. Run database migrations
```bash
python manage.py migrate
```

### 3. (Optional) Create admin user
```bash
python manage.py createsuperuser
```

### 4. (Optional) Load sample data
```bash
python seed_data.py
```

### 5. Start the server
```bash
python manage.py runserver
```

Open http://127.0.0.1:8000 in your browser.

---

## Features

- **Dashboard** — Balance summary, who owes whom, recent expenses
- **Quick Add** — Add expenses with flexible split options (1, 2, or 3-way)
- **Borrow/Lend** — Track direct money transactions
- **Settle Up** — Record payments to clear debts
- **History** — Search, filter, edit, delete expenses
- **Monthly Summary** — Per-person breakdown by month
- **PDF Export** — Export balance report

## Project Structure

```
roomsplit/
├── core/               # Django project settings & URLs
├── expenses/           # Main app
│   ├── models.py       # Database models
│   ├── views.py        # Business logic & page rendering
│   ├── forms.py        # Django forms
│   ├── urls.py         # URL routing
│   └── admin.py        # Admin interface
├── templates/          # HTML templates
├── seed_data.py        # Sample data loader
├── requirements.txt
└── README.md
```

## Notes

- Uses SQLite (no setup needed — db.sqlite3 auto-created)
- Mobile-friendly Bootstrap 5 UI
- No authentication (single-household use)
- Indian Rupee (₹) by default — change in templates if needed
