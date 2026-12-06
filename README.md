# Mr.CODE Portal — Backend & Temporary Testing Interface

AI-powered personalized technology intelligence platform for the **BISSS 2027 Student Symposium** at the University of Sri Jayewardenepura.

## Current Status

- **Stage 01 — Project Foundation**: Complete (modular Django project layout, environment-driven settings, PostgreSQL configuration, custom `User` model, and `/api/health/` endpoint).

## Project Structure

```text
Mrcode/
├── config/                 # Django settings (base, local, production) and root URLs
├── apps/
│   ├── accounts/           # Custom User model, authentication, and profiles
│   ├── professions/        # Profession catalog management
│   ├── updates/            # Technology updates and feed filtering
│   ├── explanations/       # Profession-specific AI explanations
│   ├── reactions/          # Fire reaction system
│   ├── integrations/       # n8n webhook integration APIs
│   └── portal/             # Temporary Bootstrap 5 testing UI (decoupled from API)
├── templates/              # Django templates for temporary testing UI
├── static/                 # Static assets
├── media/                  # User-uploaded media
├── tests/                  # Automated test suite
├── manage.py
├── requirements.txt
└── .env.example
```

## Quick Start (Local Development)

1. **Create and activate a virtual environment**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Configure environment variables**
   Copy `.env.example` to `.env` and fill in your values (`DJANGO_SECRET_KEY`, `DATABASE_URL`, etc.).

3. **Run database migrations**
   ```powershell
   python manage.py makemigrations
   python manage.py migrate
   ```

4. **Create a superuser**
   ```powershell
   python manage.py createsuperuser
   ```

5. **Run the development server**
   ```powershell
   python manage.py runserver
   ```

6. **Run tests**
   ```powershell
   python manage.py test --settings=config.settings.test
   ```
   *(Uses an isolated in-memory SQLite database so automated tests do not require `CREATE DATABASE` privileges on a pooled Neon PostgreSQL endpoint.)*
