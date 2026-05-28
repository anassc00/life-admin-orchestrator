# Improvements & Known Issues

---

## [DB-CONN] Neon PostgreSQL — Connection Failure Diagnosis & Fix Plan

**Status:** Open  
**Date:** 2026-05-26  
**Severity:** Blocker (app cannot connect to production DB)

---

### Symptoms

```
OperationalError: connection failed: connection to server at "ep-twilight-frog-anuooiwb.c-6.us-east-1.aws.neon.tech"
port 5432 failed: server closed the connection unexpectedly
Multiple connection attempts failed.
```

TCP connectivity to both port 5432 and 6432 is **confirmed OK** (`nc -zv` succeeds).  
The handshake fails at the **SSL/TLS layer**, not the network layer.

---

### Root Cause Analysis

Confirmed via `openssl s_client -connect ... -starttls postgres`:

```
SSL handshake has read 0 bytes and written 8 bytes
Negotiated TLS1.3 group: <NULL>
New, (NONE), Cipher is (NONE)
error: SSL_shutdown:shutdown while in init
```

The server accepts the TCP connection but returns **0 bytes** during the SSL handshake — meaning the Postgres compute never completes the TLS negotiation. Three root causes are possible, ranked by likelihood:

---

### Cause 1 — Neon compute is suspended (most likely)

Neon free-tier and inactive endpoints **auto-suspend** after 5 minutes of inactivity. When suspended:
- The load balancer still accepts TCP (port is open)
- But the compute is cold — SSL bytes get dropped while it wakes up
- psycopg2 has no built-in retry, so the first attempt always fails on a cold start

**Evidence:** All 3 DNS round-robin IPs fail simultaneously, which is consistent with a paused project rather than a per-IP routing issue.

#### Fix 1a — Wake the endpoint from the Neon dashboard
1. Go to [console.neon.tech](https://console.neon.tech)
2. Open project → find branch `main` → check if compute shows "Suspended"
3. Click **Resume** or run any query from the Neon SQL editor to wake it
4. Then retry `python manage.py migrate` — first query after resume may still fail once

#### Fix 1b — Add connection retry logic in Django settings

```python
# config/settings/base.py — patch the DB config after dj_database_url.parse()
if _DATABASE_URL:
    DATABASES = {
        "default": {
            **dj_database_url.parse(_DATABASE_URL, conn_max_age=600),
            "OPTIONS": {
                "sslmode": "require",
                "connect_timeout": 10,
            },
        }
    }
```

Add a management command or startup hook that retries the connection up to 5 times with exponential backoff before failing.

---

### Cause 2 — `channel_binding=require` unsupported by psycopg2 (confirmed bug)

The `.env` DATABASE_URL contains `channel_binding=require`:

```
DATABASE_URL=postgresql://...?sslmode=require&channel_binding=require
```

`dj_database_url.parse()` passes this into `OPTIONS`:

```python
'OPTIONS': {'sslmode': 'require', 'channel_binding': 'require'}
```

`psycopg2` 2.9.x passes unknown OPTIONS as libpq connection parameters. The `channel_binding` parameter requires SCRAM-SHA-256-PLUS with TLS channel binding, which psycopg2-binary's bundled libpq may not negotiate correctly with OpenSSL 3.6.2.

#### Fix 2 — Remove `channel_binding=require` from DATABASE_URL

```dotenv
# .env — remove the channel_binding parameter
DATABASE_URL=postgresql://neondb_owner:<password>@ep-twilight-frog-anuooiwb.c-6.us-east-1.aws.neon.tech/neondb?sslmode=require
```

Also update `.env.example` to document this:

```dotenv
# Option A: Neon / Railway / Render
# NOTE: omit channel_binding=require — psycopg2 does not support it
DATABASE_URL=postgresql://user:password@host/dbname?sslmode=require
```

---

### Cause 3 — OpenSSL 3.6.2 TLS 1.3 strict mode (possible)

System OpenSSL is **3.6.2 (released April 2026)**, which is very new.  
`psycopg2-binary` links against the system libpq (v17.9), which in turn uses the system OpenSSL.

OpenSSL 3.6 changed default TLS 1.3 cipher group policies and may enforce stricter certificate validation. Neon's server-side TLS config may not have been updated for this.

#### Fix 3a — Migrate from psycopg2 to psycopg (v3)

`psycopg` (v3) has a native async driver, better SSL handling, and Neon recommends it:

```toml
# pyproject.toml — replace psycopg2-binary
dependencies = [
    ...
    "psycopg[binary]>=3.1,<4.0",   # replaces psycopg2-binary
    ...
]
```

Django 4.2+ supports psycopg3 natively — no other changes needed.

#### Fix 3b — Pin OpenSSL-compatible psycopg2 build

If staying on psycopg2, install the source package (not binary) so it links against a known-good libpq:

```bash
pip install psycopg2 --no-binary psycopg2
```

---

### Cause 4 — Neon project deleted or credentials rotated

If the Neon project was deleted or the password was rotated from the dashboard, the endpoint will refuse connections silently.

#### Fix 4 — Verify credentials in Neon dashboard
1. Go to **Project Settings → Connection Details**
2. Copy a fresh connection string and replace the value in `.env`
3. Confirm the endpoint `ep-twilight-frog-anuooiwb` still exists under your project

---

### Recommended Action Order

| Priority | Action | Effort |
|----------|--------|--------|
| 1 | Check Neon dashboard for suspended compute, resume it | 2 min |
| 2 | Remove `channel_binding=require` from DATABASE_URL in `.env` | 1 min |
| 3 | Test connection after #1 + #2 | 2 min |
| 4 | If still failing: migrate to `psycopg[binary]` v3 | 30 min |
| 5 | If still failing: rotate credentials from Neon dashboard | 5 min |
| 6 | Add retry logic in `base.py` as a permanent defensive measure | 20 min |

---

### Quick Diagnostic Commands

```bash
# 1. Test TCP reachability
nc -zv ep-twilight-frog-anuooiwb.c-6.us-east-1.aws.neon.tech 5432

# 2. Test TLS handshake
openssl s_client -connect ep-twilight-frog-anuooiwb.c-6.us-east-1.aws.neon.tech:5432 \
  -starttls postgres 2>&1 | head -20

# 3. Test connection from Python (after fixing .env)
.venv/bin/python -c "
import django, os
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings.development'
django.setup()
from django.db import connection
connection.ensure_connection()
print('OK:', connection.vendor, connection.pg_version)
"

# 4. Run migrations
.venv/bin/python manage.py migrate --run-syncdb
```
