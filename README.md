# Employee Wellness Management Analytics

Professional Flask web application for an Infosys Internship and Final Year B.Tech AI & ML project.

## Implemented

- Module 1 Authentication with Flask Blueprints
- Signup, login, logout, remember me, session management
- Role-based admin and employee dashboards
- Flask-Bcrypt password hashing
- Flask-Login route protection
- Login history table
- Account lock after 5 failed attempts
- Forgot password OTP workflow using Flask session and terminal OTP output
- Continue with Google OAuth login using `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`
- Responsive Bootstrap 5 UI with password rules and strength meter

## Placeholder Modules

Modules 2 to 7 are scaffolded with Blueprints, routes, services files, and placeholder templates only.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`.

The SQLite database is created automatically at `instance/employee_wellness.db`.

## Google Login Setup

Create OAuth credentials in Google Cloud Console and add this redirect URI:

```text
http://127.0.0.1:5000/login/google/callback
```

Set credentials before running the app:

```powershell
$env:GOOGLE_CLIENT_ID="your-google-client-id"
$env:GOOGLE_CLIENT_SECRET="your-google-client-secret"
python app.py
```

Without these values, the Google button stays visible but shows a setup warning.
