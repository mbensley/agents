#!/usr/bin/env python3
"""
sync_google_calendar.py - Programmatically sync sports fixtures into Google Calendar via API v3.

Usage:
    python3 sync_google_calendar.py --events fixtures.json --credentials credentials.json [--token token.json]
"""

import argparse
import datetime
import json
import os
import sys

def parse_iso(dt_str):
    if dt_str.endswith('Z'):
        return datetime.datetime.fromisoformat(dt_str[:-1]).replace(tzinfo=datetime.timezone.utc)
    return datetime.datetime.fromisoformat(dt_str)

def get_calendar_service(credentials_path, token_path):
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError:
        print("Error: Missing required packages. Please install them with:")
        print("    pip install -r requirements.txt")
        sys.exit(1)

    SCOPES = ['https://www.googleapis.com/auth/calendar.events']
    creds = None

    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(credentials_path):
                print(f"Error: Credentials file not found at '{credentials_path}'.")
                print("Download your OAuth 2.0 Desktop Client JSON from Google Cloud Console.")
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(token_path, 'w') as token_file:
            token_file.write(creds.to_json())

    return build('calendar', 'v3', credentials=creds)

def sync_events(service, calendar_id, events):
    if not events:
        print("No events to sync.")
        return

    # Determine time window to query existing events for deduplication
    start_times = [parse_iso(ev["start"]) for ev in events]
    min_time = min(start_times) - datetime.timedelta(days=1)
    max_time = max(start_times) + datetime.timedelta(days=1)

    print(f"Querying existing events in calendar '{calendar_id}' from {min_time.date()} to {max_time.date()}...")
    existing_events_res = service.events().list(
        calendarId=calendar_id,
        timeMin=min_time.isoformat(),
        timeMax=max_time.isoformat(),
        singleEvents=True
    ).execute()

    existing_items = existing_events_res.get('items', [])
    existing_signatures = set()
    for item in existing_items:
        summary = item.get('summary', '').strip()
        start = item.get('start', {}).get('dateTime') or item.get('start', {}).get('date')
        if summary and start:
            # Normalize ISO string
            start_iso = start.replace("+00:00", "Z")
            existing_signatures.add((summary, start_iso[:19]))

    print(f"Found {len(existing_items)} existing events in range.")

    added_count = 0
    skipped_count = 0

    for i, ev in enumerate(events, 1):
        summary = ev.get('summary', 'Sports Event').strip()
        start_dt = parse_iso(ev["start"])
        if "end" in ev:
            end_dt = parse_iso(ev["end"])
        else:
            duration = ev.get("duration_minutes", 120)
            end_dt = start_dt + datetime.timedelta(minutes=duration)

        start_str = start_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        end_str = end_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        signature = (summary, start_str[:19])

        if signature in existing_signatures:
            print(f"[{i}/{len(events)}] ⏭️ Skipped (already exists): {summary}")
            skipped_count += 1
            continue

        body = {
            'summary': summary,
            'location': ev.get('location', ''),
            'description': ev.get('description', ''),
            'start': {'dateTime': start_str, 'timeZone': 'UTC'},
            'end': {'dateTime': end_str, 'timeZone': 'UTC'},
        }

        try:
            created = service.events().insert(calendarId=calendar_id, body=body).execute()
            print(f"[{i}/{len(events)}] ✅ Added: {summary} (ID: {created.get('id')})")
            existing_signatures.add(signature)
            added_count += 1
        except Exception as e:
            print(f"[{i}/{len(events)}] ❌ Failed: {summary} - {e}")

    print(f"\n🎉 Sync completed: {added_count} added, {skipped_count} skipped.")

def main():
    parser = argparse.ArgumentParser(description="Sync sports events from JSON to Google Calendar via OAuth.")
    parser.add_argument("--events", "-e", required=True, help="Path to JSON file containing events array.")
    parser.add_argument("--credentials", "-c", default="credentials.json", help="Path to Google OAuth credentials.json.")
    parser.add_argument("--token", "-t", default="token.json", help="Path to cached token.json.")
    parser.add_argument("--calendar-id", default="primary", help="Google Calendar ID (defaults to 'primary').")
    args = parser.parse_args()

    with open(args.events, "r") as f:
        events = json.load(f)

    service = get_calendar_service(args.credentials, args.token)
    sync_events(service, args.calendar_id, events)

if __name__ == "__main__":
    main()
