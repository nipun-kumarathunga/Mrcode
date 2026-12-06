# n8n Automation Integration Guide (Mr.CODE Portal)

This document describes the Django webhook API used by **Nimesha's n8n workflow** to push curated technology updates and profession-specific AI explanations into **Mr.CODE Portal**.

---

## Endpoint

- **Method**: `POST`
- **Path**: `/api/integrations/n8n/updates/`
- **Content-Type**: `application/json`

## Authentication

Every request must include the shared secret configured in the backend environment variable `N8N_WEBHOOK_SECRET`.

Provide the secret using **either** of these headers:

- `X-N8N-Webhook-Secret: <your-N8N_WEBHOOK_SECRET>` *(recommended for n8n HTTP Request node)*
- `Authorization: Bearer <your-N8N_WEBHOOK_SECRET>`

Requests without a valid secret are rejected with `401 Unauthorized`.

---

## Request JSON Schema

| Field | Type | Required | Notes |
|---|---|---|---|
| `title` | string (max 300) | Yes | Headline of the technology update |
| `short_summary` | string | Yes | General AI summary shown to all users |
| `original_content` | string | Yes | Original article excerpt or cleaned body |
| `source_name` | string (max 150) | Yes | Publisher or source name |
| `original_source_url` | URL (max 1000) | Yes | Canonicalized automatically to prevent duplicates |
| `category` | string (max 100) | Yes | e.g., `Artificial Intelligence`, `Cloud`, `Cybersecurity` |
| `published_date` | ISO-8601 datetime | No | Defaults to current timestamp when `status=published` |
| `image_url` | URL (max 1000) | No | Optional cover image URL |
| `status` | `"published"` \| `"draft"` | No | Defaults to `"published"` |
| `explanations` | array of objects (min 1) | Yes | Profession-specific AI explanations |

### Explanation Object Fields (`explanations[]`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `profession` | string | Yes | Profession `slug` or exact `name` (see list below) |
| `explanation_title` | string (max 300) | No | Optional short heading for this profession |
| `explanation_content` | string | Yes | Personalized explanation text |
| `ai_model_provider` | string (max 120) | No | e.g., `gemini-2.5-flash`, `gpt-4o-mini` |
| `generated_date` | ISO-8601 datetime | No | Defaults to ingestion timestamp |

### Supported Profession Identifiers (`slug` or `name`)

- `software-developer` (`Software Developer`)
- `healthcare-professional` (`Healthcare Professional`)
- `business-owner` (`Business Owner`)
- `teacher-educator` (`Teacher / Educator`)
- `university-student` (`University Student`)
- `other` (`Other`)

---

## Example JSON Request

```json
{
  "title": "Open-Weight Multimodal Models Run Locally on Edge Devices",
  "short_summary": "Compact quantized multimodal models now run directly on laptops and clinical workstations without cloud latency.",
  "original_content": "Researchers published new 4-bit quantized vision-language models capable of offline reasoning across text, tables, and diagrams.",
  "source_name": "TechPulse Daily",
  "original_source_url": "https://example.com/news/open-weight-multimodal-edge?utm_source=n8n",
  "published_date": "2026-12-06T09:30:00Z",
  "category": "Artificial Intelligence",
  "image_url": "https://images.example.com/edge-ai.jpg",
  "status": "published",
  "explanations": [
    {
      "profession": "software-developer",
      "explanation_title": "Local Inference & Offline APIs",
      "explanation_content": "Embed quantized models behind local REST or WebGPU runtimes to cut cloud inference costs and support offline apps.",
      "ai_model_provider": "gemini-2.5-flash"
    },
    {
      "profession": "healthcare-professional",
      "explanation_title": "On-Premise Clinical Documentation Support",
      "explanation_content": "Run intake and chart-summarization assistants inside hospital networks without sending patient data to external APIs.",
      "ai_model_provider": "gemini-2.5-flash"
    },
    {
      "profession": "business-owner",
      "explanation_title": "Predictable AI Automation Costs",
      "explanation_content": "Adopt document and support workflows on existing hardware with zero per-token cloud usage spikes.",
      "ai_model_provider": "gemini-2.5-flash"
    }
  ]
}
```

---

## Response Examples

### `201 Created` — Stored Successfully

```json
{
  "detail": "Technology update and AI explanations stored successfully.",
  "update": {
    "id": 12,
    "title": "Open-Weight Multimodal Models Run Locally on Edge Devices",
    "category": "Artificial Intelligence",
    "status": "published",
    "canonical_source_url": "https://example.com/news/open-weight-multimodal-edge",
    "published_date": "2026-12-06T09:30:00Z"
  },
  "explanations_created": 3,
  "professions": [
    "software-developer",
    "healthcare-professional",
    "business-owner"
  ]
}
```

### `409 Conflict` — Duplicate Update Prevented

```json
{
  "detail": "A technology update with this canonical source URL already exists.",
  "code": "duplicate_update",
  "existing_update_id": 12,
  "canonical_source_url": "https://example.com/news/open-weight-multimodal-edge"
}
```

### `400 Bad Request` — Validation / Malformed JSON Error

```json
{
  "detail": "Validation failed for n8n update payload.",
  "code": "validation_error",
  "errors": {
    "explanations": [
      {
        "profession": [
          "Unknown or inactive profession 'astronaut'. Provide a valid profession slug or name."
        ]
      }
    ]
  }
}
```

### `401 Unauthorized` — Missing or Invalid Webhook Secret

```json
{
  "detail": "Invalid n8n integration secret."
}
```
