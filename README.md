# Pastebin-Lite

A lightweight, production-ready pastebin application built with Python Flask and SQLite.

## Project Description

Pastebin-Lite is a simple yet powerful pastebin service that allows users to:
- Create text pastes and get shareable URLs
- View pastes via both API and HTML interface
- Set optional time-based expiry (TTL)
- Set optional view-count limits
- Automatically expire pastes when constraints are met

The application uses SQLite as its persistence layer, making it compatible with serverless deployments and requiring no external database setup.

## Features

- **RESTful API**: JSON-based API for programmatic access
- **Web Interface**: Clean HTML interface for viewing pastes
- **Time-based Expiry**: Optional TTL (time-to-live) for pastes
- **View Limits**: Optional maximum view count per paste
- **Concurrent-Safe**: Thread-safe database operations for view counting
- **Production-Ready**: Proper error handling, validation, and security
- **Testable**: Support for deterministic time via TEST_MODE

## How to Run Locally

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Installation

1. **Clone or navigate to the project directory:**
   ```bash
   cd pers
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application:**
   ```bash
   python app.py
   ```

   The application will start on `http://localhost:5000` by default.

   To use a different port, set the `PORT` environment variable:
   ```bash
   PORT=8080 python app.py
   ```

### Testing the Application

#### Health Check
```bash
curl http://localhost:5000/api/healthz
```

#### Create a Paste
```bash
curl -X POST http://localhost:5000/api/pastes \
  -H "Content-Type: application/json" \
  -d '{
    "content": "Hello, World!",
    "ttl_seconds": 3600,
    "max_views": 10
  }'
```

#### View Paste via API
```bash
curl http://localhost:5000/api/pastes/<paste_id>
```

#### View Paste via Browser
Open `http://localhost:5000/p/<paste_id>` in your web browser.

## Persistence Layer

### SQLite Database

The application uses **SQLite** as its persistence layer, which provides:

- **Zero Configuration**: No separate database server required
- **Serverless Compatible**: Works with serverless deployment platforms
- **File-based Storage**: Database stored as a single file (`pastebin.db`)
- **ACID Compliance**: Reliable transaction support
- **Concurrent Access**: Safe for multiple concurrent requests

### Database Schema

The `pastes` table contains the following fields:

- `id` (String, Primary Key): Unique identifier for the paste
- `content` (Text): The paste content
- `created_at` (DateTime): Timestamp when paste was created (UTC)
- `expires_at` (DateTime, Nullable): Timestamp when paste expires (UTC)
- `max_views` (Integer, Nullable): Maximum number of views allowed
- `view_count` (Integer): Current number of views (default: 0)

### Database File Location

By default, the database file (`pastebin.db`) is created in the same directory as the application. To use a different database location, set the `DATABASE_URL` environment variable:

```bash
DATABASE_URL=sqlite:///path/to/database.db python app.py
```

For PostgreSQL or other databases, you can use their respective connection strings:
```bash
DATABASE_URL=postgresql://user:password@localhost/pastebin python app.py
```

## Environment Variables

The application supports the following environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `PORT` | Port number for the Flask server | `5000` |
| `DATABASE_URL` | Database connection string | `sqlite:///pastebin.db` |
| `TEST_MODE` | Enable test mode for deterministic time | Not set |

### TEST_MODE

When `TEST_MODE=1` is set, the application uses the `x-test-now-ms` request header (milliseconds since epoch) for time calculations instead of system time. This enables deterministic testing of time-based features like expiry.

Example:
```bash
TEST_MODE=1 python app.py
```

Then in your tests:
```bash
curl -H "x-test-now-ms: 1609459200000" http://localhost:5000/api/pastes/<id>
```

## API Documentation

### 1. Health Check

**GET** `/api/healthz`

Returns the health status of the application and database connectivity.

**Response:**
```json
{
  "ok": true
}
```

**Status Codes:**
- `200`: Application and database are healthy
- `503`: Database connectivity issue

---

### 2. Create Paste

**POST** `/api/pastes`

Creates a new paste and returns a shareable URL.

**Request Body:**
```json
{
  "content": "string (required)",
  "ttl_seconds": 60,      // optional, integer >= 1
  "max_views": 5          // optional, integer >= 1
}
```

**Success Response (201):**
```json
{
  "id": "paste_id_string",
  "url": "http://hostname/p/paste_id_string"
}
```

**Error Responses (400):**
```json
{
  "error": "error message"
}
```

**Validation Rules:**
- `content`: Required, must be a non-empty string
- `ttl_seconds`: Optional, must be an integer >= 1
- `max_views`: Optional, must be an integer >= 1

---

### 3. Fetch Paste (API)

**GET** `/api/pastes/<id>`

Retrieves paste content and metadata via API.

**Success Response (200):**
```json
{
  "content": "paste content",
  "remaining_views": 4,        // null if unlimited
  "expires_at": "2024-01-01T12:00:00"  // null if no TTL
}
```

**Error Response (404):**
```json
{
  "error": "Paste not found"
}
```

**Notes:**
- Each successful fetch increments the view count
- Returns 404 if paste is expired or view limit exceeded
- `remaining_views` is `null` if unlimited
- `expires_at` is `null` if no TTL was set

---

### 4. View Paste (HTML)

**GET** `/p/<id>`

Displays paste content in a user-friendly HTML page.

**Response:**
- `200`: HTML page with paste content
- `404`: HTML error page

**Security:**
- Content is properly escaped to prevent XSS attacks
- No script execution in paste content

## Architecture

### Project Structure

```
pers/
├── app.py                 # Flask application and routes
├── models.py              # SQLAlchemy models
├── database.py            # Database setup and utilities
├── templates/
│   └── view_paste.html    # HTML template for viewing pastes
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

### Key Design Decisions

1. **SQLite for Persistence**: Chosen for simplicity and serverless compatibility
2. **Row-Level Locking**: Used for concurrent-safe view count increments
3. **UTC Timestamps**: All times stored in UTC for consistency
4. **Deterministic Testing**: TEST_MODE support for reliable test suites
5. **No In-Memory State**: All data persisted to database for reliability

## Security Considerations

- Content is HTML-escaped in templates to prevent XSS
- Input validation on all API endpoints
- SQL injection protection via SQLAlchemy ORM
- No secrets or credentials hardcoded
- Proper error handling without information leakage

## License

This project is provided as-is for educational and development purposes.

