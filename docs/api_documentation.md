# Mr.CODE Portal — REST API Documentation (Phase 1)

Base URL (local development): `http://localhost:8000`

All endpoints return JSON. Protected endpoints require a **verified** authenticated user via:

- `Authorization: Bearer <access_token>` (JWT — recommended for Illahi's separate frontend), or
- Django session cookie (with `X-CSRFToken` for unsafe methods).

Unauthenticated requests return `401 Unauthorized`. Authenticated users whose email is unverified return `403 Forbidden`.

---

## 1. Health Check

### `GET /api/health/`
- **Auth**: Public (`AllowAny`)
- **200 OK**:
```json
{
  "status": "ok",
  "service": "mr-code-portal",
  "database": "connected"
}
```

---

## 2. Authentication

### `POST /api/auth/register/`
- **Auth**: Public (`AllowAny`, throttled `10/minute`)
- **Request Body**:
```json
{
  "username": "nipun_dev",
  "email": "nipun@example.com",
  "password": "StrongPassword!2027",
  "confirm_password": "StrongPassword!2027",
  "profession_id": 1
}
```
  - `profession_id` is optional (`null` or omitted defers selection to profile completion).
- **201 Created**:
```json
{
  "detail": "Registration successful. Please check your email to verify your account.",
  "user": {
    "id": 1,
    "username": "nipun_dev",
    "email": "nipun@example.com",
    "first_name": "",
    "last_name": "",
    "is_email_verified": false,
    "has_usable_password": true,
    "needs_profile_completion": false,
    "date_joined": "2026-12-06T06:00:00Z"
  }
}
```

### `POST /api/auth/login/`
- **Auth**: Public (`AllowAny`, throttled `10/minute`)
- **Request Body** (`identifier`, `username`, or `email` accepted):
```json
{
  "identifier": "nipun@example.com",
  "password": "StrongPassword!2027"
}
```
- **200 OK**:
```json
{
  "refresh": "<jwt_refresh_token>",
  "access": "<jwt_access_token>",
  "user": {
    "id": 1,
    "username": "nipun_dev",
    "email": "nipun@example.com",
    "first_name": "",
    "last_name": "",
    "is_email_verified": true,
    "has_usable_password": true,
    "needs_profile_completion": false,
    "date_joined": "2026-12-06T06:00:00Z"
  }
}
```
- **401 Unauthorized**: Invalid credentials (`code: "invalid_credentials"`).
- **403 Forbidden**: Unverified email (`code: "email_not_verified"`, includes `email`).

### `POST /api/auth/token/refresh/`
- **Auth**: Public (`AllowAny`)
- **Request Body**: `{"refresh": "<jwt_refresh_token>"}`
- **200 OK**: `{"access": "<new_access>", "refresh": "<rotated_refresh>"}`

### `POST /api/auth/logout/`
- **Auth**: `IsAuthenticated`
- **Request Body**: `{"refresh": "<jwt_refresh_token>"}`
- **200 OK**: `{"detail": "Logged out successfully."}`

### `GET /api/auth/me/`
- **Auth**: `IsVerifiedUser`
- **200 OK**: Returns the current user summary object.

### `GET` / `POST /api/auth/email/verify/`
- **Auth**: Public (`AllowAny`)
- **Query Params (`GET`) or JSON Body (`POST`)**:
```json
{
  "uid": "<uidb64>",
  "token": "<verification_token>"
}
```
- **200 OK**: `{"detail": "Your email address has been verified successfully.", "verified": true, "user": {...}}`
- **400 Bad Request**: `{"detail": "Verification link is invalid or has expired.", "verified": false}`

### `POST /api/auth/email/resend-verification/`
- **Auth**: Public (`AllowAny`, throttled `5/minute`)
- **Request Body**: `{"email": "nipun@example.com"}`
- **200 OK**: `{"detail": "If an unverified account matches that email, a verification link has been sent."}`

### `POST /api/auth/password/reset/`
- **Auth**: Public (`AllowAny`, throttled `5/minute`)
- **Request Body**: `{"email": "nipun@example.com"}`
- **200 OK**: `{"detail": "If an account with that email exists, a password reset link has been sent."}`

### `POST /api/auth/password/reset/confirm/`
- **Auth**: Public (`AllowAny`)
- **Request Body**:
```json
{
  "uid": "<uidb64>",
  "token": "<reset_token>",
  "new_password": "NewStrongPassword!2027",
  "confirm_password": "NewStrongPassword!2027"
}
```
- **200 OK**: `{"detail": "Your password has been reset successfully."}`

### `POST /api/auth/password/change/`
- **Auth**: `IsVerifiedUser`
- **Request Body**:
```json
{
  "current_password": "OldStrongPassword!2027",
  "new_password": "NewStrongPassword!2027",
  "confirm_password": "NewStrongPassword!2027"
}
```
- **200 OK**: `{"detail": "Password changed successfully."}`

### `GET /api/auth/google/config/` & `/accounts/google/login/`
- `GET /api/auth/google/config/` (`AllowAny`) returns `{"configured": true|false, "login_url": "/accounts/google/login/"}`.
- Google OAuth sign-in & callback are handled by Django Allauth under `/accounts/google/login/` and `/accounts/google/login/callback/`.

---

## 3. Professions & User Profile

### `GET /api/professions/`
- **Auth**: Public (`AllowAny`)
- **200 OK**:
```json
[
  {
    "id": 1,
    "name": "Software Developer",
    "slug": "software-developer",
    "description": "Technical implementation, architecture, tooling, and engineering opportunities.",
    "display_order": 1
  }
]
```

### `GET /api/profile/`
- **Auth**: `IsVerifiedUser`
- **200 OK**:
```json
{
  "username": "nipun_dev",
  "email": "nipun@example.com",
  "is_email_verified": true,
  "account_created_at": "2026-12-06T06:00:00Z",
  "full_name": "Nipun Kumarathunga",
  "profile_picture": null,
  "profession": {
    "id": 1,
    "name": "Software Developer",
    "slug": "software-developer",
    "description": "...",
    "display_order": 1
  },
  "interests": ["AI Agents", "Django"],
  "needs_profile_completion": false,
  "updated_at": "2026-12-06T06:10:00Z"
}
```

### `PATCH /api/profile/`
- **Auth**: `IsVerifiedUser`
- **Content-Type**: `application/json` or `multipart/form-data`
- **Body Fields (all optional)**:
  - `full_name` (string)
  - `profession_id` (integer active `Profession` ID or `null`)
  - `interests` (array of strings or comma-separated string)
  - `profile_picture` (image file, max 5 MB)
  - `remove_profile_picture` (boolean)
- **200 OK**: Returns updated profile JSON.

---

## 4. Technology Updates, Personalized Feed & Reactions

### `GET /api/updates/`
- **Auth**: `IsVerifiedUser`
- **Query Parameters**: `category`, `search` (or `q`), `page`, `page_size` (default `10`, max `50`)
- **200 OK**: Paginated list of published `TechnologyUpdate` items with `fire_count`, `user_has_reacted`, `has_profession_explanation`, `explanation_status`, and `user_profession_explanation`.

### `GET /api/updates/personalized/`
- **Auth**: `IsVerifiedUser`
- **Query Parameters**: `category`, `search` (or `q`), `only_with_explanation=true|false`, `page`, `page_size`
- **Behavior**: Prioritizes updates with an `AIExplanation` matching the user's profession and interests while keeping all other published updates explorable. Never substitutes another profession's explanation when unavailable (`explanation_status: "unavailable_for_profession"`, `user_profession_explanation: null`).
- **200 OK**: Paginated response including top-level `"profession"` metadata.

### `GET /api/updates/categories/`
- **Auth**: `IsVerifiedUser`
- **200 OK**: `{"categories": ["Artificial Intelligence", "Cloud & DevOps", "Cybersecurity"]}`

### `GET /api/updates/{id}/`
- **Auth**: `IsVerifiedUser`
- **200 OK**: Full update detail including `original_content`, `short_summary`, `original_source_url`, `fire_count`, `user_has_reacted`, `explanation_status`, and `user_profession_explanation` (`404` for non-existent or draft updates).

### `POST /api/updates/{id}/react/`
- **Auth**: `IsVerifiedUser`
- **201 Created** (or **200 OK** if already reacted):
```json
{
  "update_id": 1,
  "reaction_type": "fire",
  "user_has_reacted": true,
  "created": true,
  "fire_count": 1
}
```

### `DELETE /api/updates/{id}/react/`
- **Auth**: `IsVerifiedUser`
- **200 OK**:
```json
{
  "update_id": 1,
  "reaction_type": "fire",
  "user_has_reacted": false,
  "removed": true,
  "fire_count": 0
}
```

---

## 5. n8n Automation Integration

### `POST /api/integrations/n8n/updates/`
- **Auth**: `X-N8N-Webhook-Secret: <N8N_WEBHOOK_SECRET>` or `Authorization: Bearer <N8N_WEBHOOK_SECRET>`
- See full schema, examples, and error responses in [n8n Integration Guide](n8n_integration.md).

---

## Frontend Integration Notes (for Illahi)

1. Set `CORS_ALLOWED_ORIGINS` in `.env` (or `config/settings/local.py`) to include your frontend origin (e.g., `http://localhost:5173` or `http://localhost:3000`).
2. Store the JWT `access` and `refresh` tokens returned by `POST /api/auth/login/` and send `Authorization: Bearer <access>` on protected API calls.
3. Check `user.needs_profile_completion` after login to route new users to profile completion (`PATCH /api/profile/`).
4. When `explanation_status === "unavailable_for_profession"`, display `short_summary` and `original_source_url` with a notice that a profession-specific explanation is not yet available.
5. The temporary Bootstrap 5 UI lives exclusively in `apps/portal/`, `templates/portal/`, and `static/portal/` and can be removed later without affecting any REST API endpoint.
