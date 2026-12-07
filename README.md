# Mr.CODE Portal — Full-Stack Django Application

AI-powered personalized technology intelligence platform for the **BISSS 2027 Student Symposium** at the **University of Sri Jayewardenepura**.

Mr.CODE collects technology updates (pushed via Nimesha's n8n automation workflow) and delivers profession-specific AI explanations to Software Developers, Healthcare Professionals, Business Owners, Teachers / Educators, University Students, and Other users.

---

## Architecture

```text
Mrcode/
├── config/
│   ├── settings/
│   │   ├── base.py             # Shared env-driven settings (DRF, JWT, Allauth, SMTP, DB)
│   │   ├── local.py            # Local development settings
│   │   ├── production.py       # Production security & HTTPS settings
│   │   └── test.py             # Isolated in-memory SQLite settings for fast automated tests
│   └── urls.py                 # Root routing (API + Admin + Allauth + Django Templates UI)
├── apps/
│   ├── accounts/               # Custom User, UserProfile, UserInterest, Auth/JWT/Allauth adapters
│   ├── professions/            # Profession catalog + initial seeding migration & command
│   ├── updates/                # TechnologyUpdate model, URL canonicalization, search/feed APIs
│   ├── explanations/           # AIExplanation model & profession-matching helpers
│   ├── reactions/              # Fire Reaction model, DB uniqueness constraints, reaction APIs
│   ├── integrations/           # Secure n8n webhook ingestion API
│   └── portal/                 # Full-stack Django Templates views, forms, and UI routes
├── docs/
│   ├── api_documentation.md    # Complete REST API contract (for Illahi)
│   └── n8n_integration.md      # Webhook schema & JSON examples (for Nimesha)
├── templates/
│   ├── base.html               # Master Bootstrap 5 + Bootstrap Icons layout
│   ├── components/             # Navbar, sidebar, footer, update card, empty state, pagination
│   ├── landing/                # Public landing page
│   ├── accounts/               # Registration, login, verification, password reset templates
│   ├── dashboard/              # Personalized feed & featured update dashboard
│   ├── updates/                # Updates catalog & editorial update detail pages
│   └── profiles/               # Onboarding, profile overview, and edit/settings pages
├── static/
│   ├── css/                    # Design system (style.css, components.css, responsive.css)
│   ├── js/                     # AJAX Fire reactions, loading states, dashboard filters
│   └── images/                 # Static image assets
├── tests/                      # Automated test suites (Backend + Full-Stack Frontend)
├── requirements.txt
└── .env.example
```

---

## Local Development Setup

### 1. Create and Activate a Virtual Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your values:

```powershell
Copy-Item .env.example .env
```

Key variables in `.env`:
- `DJANGO_SECRET_KEY`: Strong random secret key.
- `DATABASE_URL`: PostgreSQL connection string (e.g., Neon PostgreSQL `postgresql://user:pass@host/db?sslmode=require`).
- `N8N_WEBHOOK_SECRET`: Shared secret agreed with Nimesha for `POST /api/integrations/n8n/updates/`.
- `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET`: Google OAuth 2.0 credentials (see below).
- `EMAIL_BACKEND` / `EMAIL_HOST_*`: Console backend for local testing or SMTP for real emails.

> **Security**: Never commit `.env` or hardcode secrets in source files.

### 3. Run Database Migrations

```powershell
python manage.py migrate
```

Running `migrate` automatically seeds the 6 initial professions (*Software Developer*, *Healthcare Professional*, *Business Owner*, *Teacher / Educator*, *University Student*, *Other*). You can also re-sync them anytime with:

```powershell
python manage.py seed_professions
```

### 4. Seed Sample Development Data (Optional)

```powershell
python manage.py seed_sample_updates
```

### 5. Create a Superuser

```powershell
python manage.py createsuperuser
```

### 6. Start the Development Server

```powershell
python manage.py runserver
```

- Temporary Testing UI: `http://127.0.0.1:8000/`
- Django Admin: `http://127.0.0.1:8000/admin/`
- API Health Check: `http://127.0.0.1:8000/api/health/`

---

## Email Configuration (Local Console vs SMTP)

### Local Console Testing (Default)
Verification links and password reset emails are printed directly to the terminal running `runserver`:

```env
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

### Real Email Delivery via SMTP
To send real verification and password reset emails (e.g., Gmail App Password or an SMTP relay):

```env
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-16-char-app-password
DEFAULT_FROM_EMAIL=Mr.CODE Portal <your-email@gmail.com>
```

> Do not assume live SMTP delivery works until valid SMTP credentials are configured in `.env` and tested end-to-end.

---

## Google OAuth 2.0 Configuration (Google Cloud Console)

1. Open [Google Cloud Console](https://console.cloud.google.com/) and create/select a project.
2. Go to **APIs & Services -> OAuth consent screen**, configure **External** (or Internal), add scopes `openid`, `email`, and `profile`, and add test users while in Testing mode.
3. Go to **APIs & Services -> Credentials -> Create Credentials -> OAuth client ID** (Application type: **Web application**).
4. Add **Authorized JavaScript origins**:
   - `http://localhost:8000`
   - `http://127.0.0.1:8000`
5. Add **Authorized redirect URIs**:
   - `http://localhost:8000/accounts/google/login/callback/`
   - `http://127.0.0.1:8000/accounts/google/login/callback/`
6. Copy the generated Client ID and Client Secret into `.env`:
   ```env
   GOOGLE_CLIENT_ID=your-google-client-id.apps.googleusercontent.com
   GOOGLE_CLIENT_SECRET=your-google-client-secret
   ```
7. Ensure the Django `Site` domain in Admin (`/admin/sites/site/`) matches your host (`localhost:8000` locally, or your production domain).

> Note: Google Sign-In buttons in the temporary UI remain safely disabled until `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` are provided in `.env` (or configured via `SocialApp` in Django Admin).

---

## n8n Automation Integration

See [docs/n8n_integration.md](docs/n8n_integration.md) for the `POST /api/integrations/n8n/updates/` endpoint documentation, header authentication, JSON payload schema, and response codes.

---

## REST API Documentation

See [docs/api_documentation.md](docs/api_documentation.md) for all authentication, profile, profession, technology update, personalized feed, and Fire reaction endpoints.

---

## Automated Tests

Run the full automated test suite:

```powershell
python manage.py test --settings=config.settings.test
```

*(Uses an isolated in-memory SQLite database so tests run reliably without requiring `CREATE DATABASE` privileges on a pooled Neon PostgreSQL endpoint.)*

Check database connectivity and migrations against PostgreSQL:

```powershell
python manage.py check --database default
python manage.py makemigrations --check --dry-run
```
