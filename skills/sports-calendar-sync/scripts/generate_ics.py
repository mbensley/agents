#!/usr/bin/env python3
"""
generate_ics.py - Generate RFC 5545 iCalendar (.ics) files and 1-click Google Calendar links.

Usage:
    python3 generate_ics.py --input fixtures.json --output-dir ./output
"""

import argparse
import datetime
import json
import os
import sys
import urllib.parse

def parse_iso(dt_str):
    if dt_str.endswith('Z'):
        return datetime.datetime.fromisoformat(dt_str[:-1]).replace(tzinfo=datetime.timezone.utc)
    return datetime.datetime.fromisoformat(dt_str)

def format_ics(event_list, cal_name="Sports Schedule"):
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Antigravity AI//Sports Calendar Sync//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{cal_name}",
        "X-WR-TIMEZONE:UTC",
    ]
    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    for i, ev in enumerate(event_list):
        start_dt = parse_iso(ev["start"])
        if "end" in ev:
            end_dt = parse_iso(ev["end"])
        else:
            duration = ev.get("duration_minutes", 120)
            end_dt = start_dt + datetime.timedelta(minutes=duration)

        dtstart = start_dt.strftime("%Y%m%dT%H%M%SZ")
        dtend = end_dt.strftime("%Y%m%dT%H%M%SZ")
        uid = f"event-{i}-{start_dt.strftime('%Y%m%d%H%M%S')}@sports-sync.agent"

        summary = ev.get("summary", "Sports Event")
        location = ev.get("location", "")
        description = ev.get("description", "")

        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTAMP:{now_utc}",
            f"DTSTART:{dtstart}",
            f"DTEND:{dtend}",
            f"SUMMARY:{summary}",
            f"LOCATION:{location}",
            f"DESCRIPTION:{description}",
            "STATUS:CONFIRMED",
            "END:VEVENT",
        ])

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"

def make_gcal_link(ev):
    start_dt = parse_iso(ev["start"])
    if "end" in ev:
        end_dt = parse_iso(ev["end"])
    else:
        duration = ev.get("duration_minutes", 120)
        end_dt = start_dt + datetime.timedelta(minutes=duration)

    dtstart = start_dt.strftime("%Y%m%dT%H%M%SZ")
    dtend = end_dt.strftime("%Y%m%dT%H%M%SZ")
    params = {
        "action": "TEMPLATE",
        "text": ev.get("summary", "Sports Event"),
        "dates": f"{dtstart}/{dtend}",
        "details": ev.get("description", ""),
        "location": ev.get("location", ""),
    }
    return f"https://calendar.google.com/calendar/render?{urllib.parse.urlencode(params)}"

def main():
    parser = argparse.ArgumentParser(description="Generate .ics files and Google Calendar quick-add links from JSON.")
    parser.add_argument("--input", "-i", required=True, help="Path to JSON file with events array.")
    parser.add_argument("--output-dir", "-o", default=".", help="Directory to save generated .ics files.")
    args = parser.parse_args()

    with open(args.input, "r") as f:
        events = json.load(f)

    os.makedirs(args.output_dir, exist_ok=True)

    master_path = os.path.join(args.output_dir, "sports_schedule.ics")
    with open(master_path, "w") as f:
        f.write(format_ics(events, "All Sports Schedule"))
    print(f"✅ Generated master calendar: {master_path}")

    # Group by team
    by_team = {}
    for ev in events:
        team = ev.get("team", "Other")
        by_team.setdefault(team, []).append(ev)

    for team, team_events in by_team.items():
        slug = team.lower().replace(" ", "_")
        team_path = os.path.join(args.output_dir, f"{slug}.ics")
        with open(team_path, "w") as f:
            f.write(format_ics(team_events, f"{team} Schedule"))
        print(f"✅ Generated team calendar ({team}): {team_path}")

    print("\n--- 1-Click Google Calendar Add Links ---")
    for ev in events:
        link = make_gcal_link(ev)
        print(f"- {ev.get('summary')}: {link}")

if __name__ == "__main__":
    main()
