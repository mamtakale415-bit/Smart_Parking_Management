# ParkSmart – Smart Parking Management System

A beginner-friendly full-stack college project built with Python Flask, SQLite, HTML, CSS and JavaScript.

## Features
- User registration and login with hashed passwords
- Parking slot availability dashboard
- Book and cancel parking slots
- Admin dashboard to add, enable and disable slots
- Booking and user overview
- SQLite database created automatically

## Run locally
1. Install Python 3.10 or newer.
2. Open this folder in VS Code.
3. Create and activate a virtual environment:
   - Windows PowerShell: `py -m venv venv`
   - Activate: `.\venv\Scripts\Activate.ps1`
4. Install dependencies: `python -m pip install -r requirements.txt`
5. Start the app: `python app.py`
6. Open `http://127.0.0.1:5000` in your browser.

## Demo admin account
- Email: `admin@parking.local`
- Password: `Admin@123`

Register a normal user account to test customer booking.

## GitHub
Create an empty GitHub repository, then run:
`git init`
`git add .`
`git commit -m "Initial Smart Parking Management System"`
`git branch -M main`
`git remote add origin https://github.com/YOUR-USERNAME/Smart_Parking_Management.git`
`git push -u origin main`

Replace `YOUR-USERNAME` with your GitHub username.

## Notes
- The SQLite database file `parking.db` is created automatically the first time `app.py` runs.
- This is an educational local demo. Before public deployment, change `app.secret_key`, disable debug mode, add CSRF protection, validate booking dates server-side, and use a production database/server.
- Do not commit real user data or secrets.
