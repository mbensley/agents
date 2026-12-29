---
name: sports-calendar-sync
description: Sync upcoming sports schedules and fixtures (MLB, Premier League, NCAA Football, NFL, NBA, NHL, European soccer) directly into Google Calendar via API OAuth or RFC 5545 iCalendar (.ics) files and 1-click web links. Use when asked to check, track, generate, or import sports events into a user's calendar.
---

# Sports Calendar Sync

A complete skill for agentic workflows to discover, structure, and synchronize upcoming sports events and team schedules (MLB, Premier League / European Football, NCAA College Football, NFL, NBA, etc.) directly into Google Calendar and iCalendar (`.ics`) formats.

---

## 1. Overview & Core Capabilities

When a user requests upcoming sports schedules added to their calendar:
1. **Accurate Schedule Discovery**: Query current fixture lists, kickoff times, broadcast information, and stadium venues.
2. **Timezone Normalization**: Parse local team timezones (BST/GMT for UK football, PDT/CDT/EDT for US sports) and convert them to explicit UTC (`Z`) timestamps and local user offsets.
3. **Multi-Channel Delivery**:
   - **Programmatic API Sync**: Authenticate with Google Calendar API v3 (OAuth 2.0 Desktop client) to directly insert events into the primary or dedicated sports calendar.
   - **RFC 5545 iCalendar (`.ics`) Generation**: Provide downloadable/importable `.ics` files for bulk import.
   - **1-Click Web Links**: Generate direct `calendar.google.com` template links for instant single-event addition without API credentials.

---

## 2. Workflow & Step-by-Step Execution

### Step 1: Discover Upcoming Fixtures & Metadata

Search for team schedules across the requested date window (e.g., next 7–14 days). Gather the following required fields for every match:

| Field | Description | Example |
| :--- | :--- | :--- |
| **Team / Matchup** | Clear summary with emojis for fast visual scanning | `⚽ Nottingham Forest vs. Tottenham Hotspur` / `⚾ NY Yankees at LA Angels` |
| **Start Time** | Exact date and time with local timezone & UTC conversion | `2026-09-05T14:00:00Z` (15:00 BST / 10:00 AM EDT) |
| **Duration** | Standardized game duration | Football/Soccer: 2h (120m); Baseball: 3h (180m); College/NFL: 3.5h (210m) |
| **Venue / Location** | Stadium name, city, and state/country | `The City Ground, Nottingham, UK` / `Yankee Stadium, Bronx, NY` |
| **Description** | League, tournament round, broadcast TV channel | `Premier League Matchday 4. Broadcast: USA / Peacock` |

---

### Step 2: Timezone Handling & UTC Formatting

Never assume a default timezone. Always convert fixture kickoff times explicitly to UTC ISO-8601 strings:

```
Format: YYYY-MM-DDTHH:MM:SSZ
Example: 3:00 PM BST (UTC+1 in Sept) -> 14:00:00Z
Example: 6:38 PM PDT (UTC-7 in Sept) -> 01:38:00Z (Next day UTC)
Example: 7:05 PM EDT (UTC-4 in Sept) -> 23:05:00Z
```

---

### Step 3: Google Calendar 1-Click Link Format

When rendering markdown tables or instant links, format URLs using Google Calendar's web template schema:

```python
import urllib.parse

def make_gcal_url(title, start_utc_str, end_utc_str, details, location):
    # Formats: YYYYMMDDTHHmmssZ
    start_fmt = start_utc_str.replace("-", "").replace(":", "")
    end_fmt = end_utc_str.replace("-", "").replace(":", "")
    params = {
        "action": "TEMPLATE",
        "text": title,
        "dates": f"{start_fmt}/{end_fmt}",
        "details": details,
        "location": location,
    }
    return f"https://calendar.google.com/calendar/render?{urllib.parse.urlencode(params)}"
```

---

### Step 4: RFC 5545 iCalendar (`.ics`) Generation

Generate standard `.ics` files that can be imported into Google Calendar, Apple Calendar, or Outlook.

Use `scripts/generate_ics.py` or adhere to standard VEVENT formatting:

```ics
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Antigravity AI//Sports Sync//EN
CALSCALE:GREGORIAN
METHOD:PUBLISH
X-WR-CALNAME:Sports Schedule
BEGIN:VEVENT
UID:sports-20260905T140000Z-tottenham@sync.agent
DTSTAMP:20260901T080000Z
DTSTART:20260905T140000Z
DTEND:20260905T160000Z
SUMMARY:⚽ Nottingham Forest vs. Tottenham Hotspur
LOCATION:The City Ground, Nottingham, UK
DESCRIPTION:Premier League Match: Nottingham Forest vs. Tottenham Hotspur (3:00 PM BST / 10:00 AM EDT)
STATUS:CONFIRMED
END:VEVENT
END:VCALENDAR
```

---

### Step 5: Programmatic Google Calendar API Sync

When API access is requested or available:

1. **OAuth 2.0 Setup**:
   - Google requires OAuth 2.0 with the scope `https://www.googleapis.com/auth/calendar.events`.
   - Place desktop client credentials at `credentials.json` (downloaded from GCP Console > APIs & Services > Credentials).
   - On first run, the user authorizes via local browser callback; tokens are cached in `token.json` for subsequent non-interactive runs.

2. **Deduplication Check**:
   - Before inserting, query existing events for the target time window (`timeMin` and `timeMax`).
   - Match by `summary` and `start` time to prevent duplicate event creation upon repeated sync runs.

3. **Execution**:
   ```bash
   python3 scripts/sync_google_calendar.py --events events.json --credentials credentials.json
   ```

---

## 3. Bundled Scripts

- `scripts/generate_ics.py`: Converts a JSON list of fixtures into master and per-team `.ics` files and generates 1-click Google Calendar web links.
- `scripts/sync_google_calendar.py`: Fully automated OAuth 2.0 Google Calendar REST API v3 sync script with token caching and duplicate prevention.
- `scripts/requirements.txt`: Python dependencies (`google-auth-oauthlib`, `google-api-python-client`).

---

## 4. Error Handling & Common Issues

| Issue | Cause | Solution |
| :--- | :--- | :--- |
| **403 `ACCESS_TOKEN_SCOPE_INSUFFICIENT`** | `gcloud auth print-access-token` used without calendar scopes. | Use OAuth 2.0 desktop flow (`credentials.json`) with `https://www.googleapis.com/auth/calendar.events` scope. |
| **"This app is blocked"** | Default `gcloud` CLI ID requested sensitive scopes on a consumer Google account. | Create a Desktop App OAuth Client ID in Google Cloud Console under a project where user is added as a Test User. |
| **Timezone Shift (+/- 4 to 8 hours)** | Event start time converted without specifying UTC `Z` or timezone offset. | Always format start/end as ISO-8601 with trailing `Z` and verify against EDT/PDT/BST conversions. |
