# Nagpur Connect — starter project

A Flask + SQLite local-services directory for Nagpur. Includes customer/provider registration, password hashing, login/logout, provider approval, service listings, category/area search, booking requests, booking status updates, reviews, and an admin dashboard.

## 1. Run locally on Windows

1. Install Python 3.11 or newer from https://www.python.org/downloads/ . During installation, tick **Add Python to PATH**.
2. Extract this ZIP into a folder such as `Desktop\nagpur_connect`.
3. Open that folder in VS Code.
4. In VS Code choose **Terminal → New Terminal**.
5. Run these commands one at a time:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:SECRET_KEY = "use-a-long-random-secret-before-deployment"
$env:ADMIN_EMAIL = "your-admin-email@example.com"
$env:ADMIN_PASSWORD = "Use-A-Strong-Unique-Password-123!"
python app.py
```

If PowerShell blocks activation, use this once in that terminal:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

6. Open `http://127.0.0.1:5000` in Chrome.
7. Log in to the admin account using the email/password set in the terminal. Create provider accounts separately, then approve them in Admin. Customers can register and browse approved services.

The local SQLite database is created automatically. Keep the same database file if you want to retain local data.

## 2. Publish it online

This project is prepared for a Python WSGI host such as Render.

1. Create a GitHub account and a **private** repository for this project.
2. Upload the project files (do not upload `venv`, `.env`, or your local database).
3. Create a Render account and create a **Web Service** connected to that repository.
4. Set:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app`
5. Add environment variables in the host dashboard:
   - `SECRET_KEY`: a long, random secret (not the example value)
   - `DATABASE_URL`: a persistent PostgreSQL connection string from your database provider
   - `ADMIN_EMAIL`: your administrator email
   - `ADMIN_PASSWORD`: a unique strong password
6. Deploy. Open the URL supplied by the hosting provider.

**Important:** Do not rely on a temporary server filesystem or SQLite for a public deployment. Use a managed persistent PostgreSQL database and set `DATABASE_URL` to its connection string. Keep database credentials and secrets out of GitHub. A free hosting tier may sleep or have limits; check current provider pricing and persistence rules.

## 3. Before a real public launch

This is a working starter/MVP, not a guarantee of production readiness or legal compliance. Before inviting the public:
- Add a proper privacy policy, terms, provider verification process and a way to report abuse.
- Verify provider identity, contact details and qualifications yourself; admin approval here is only a manual listing approval.
- Add email/phone verification, password reset and notification delivery if needed.
- Add rate limiting, backups, monitoring, security review and a support contact.
- Use HTTPS (normally supplied by the host), a strong `SECRET_KEY`, PostgreSQL backups and least-privilege access.
- Do not publish fake provider profiles or imply that sample information is verified.
- Confirm current Indian legal and privacy requirements for your actual operation.

## Included roles

- **Customer:** browse/search, request a booking, view booking status, review completed work.
- **Provider:** create listings after admin approval, see requests, accept/decline/mark completed.
- **Admin:** approve/revoke providers and hide/show listings.

There are no pre-filled fake providers. The directory is empty until real providers register and are approved.
