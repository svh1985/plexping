import os
from plexapi.server import PlexServer
from datetime import datetime
import time
import subprocess

# Configuration
PLEX_URL = os.getenv('PLEX_URL', 'http://default.local:32400')  # Default value if not set
PLEX_TOKEN = os.getenv('PLEX_TOKEN', 'default_token')  # Default value if not set

if not PLEX_URL or not PLEX_TOKEN or PLEX_URL == 'http://default.local:32400' or PLEX_TOKEN == 'default_token':
    print(f"PLEX_URL and/or PLEX_TOKEN must be set as environment variables.")
    print(f"Exiting...")
    exit(1)

print(f"{datetime.now()} - Starting Plex Active Sessions Monitor")
print(f"{datetime.now()} - Using Plex URL: {PLEX_URL}")
print(f"{datetime.now()} - Using Plex Token: {PLEX_TOKEN}")
print(f"{datetime.now()} - Monitoring active sessions...")
print()

def show_active_sessions(plex_url, plex_token):
    try:
        plex = PlexServer(plex_url, plex_token)
        sessions = plex.sessions()
        total = len(sessions)

        print(f"{datetime.now()} - Total active sessions: {total}")

        if total > 0:
            for session in sessions:
                user = session.user.title if session.user else "Unknown"
                title = session.title
                media_type = session.type
                print(f"{datetime.now()} -  - {user} is watching {title} ({media_type})")
                subprocess.run(["ufw", "disable"])
        else:
            print(f"{datetime.now()} - No active sessions found.")
            subprocess.run(["ufw", "enable"])

    except Exception as e:
        subprocess.run(["ufw", "enable"])
        print(f"{datetime.now()} - Error: {e}")

# Run the function every minute
while True:
    try:
        print("ufw status:")
        subprocess.run(["ufw", "status"])
        show_active_sessions(PLEX_URL, PLEX_TOKEN)
    except Exception as e:
        print(f"{datetime.now()} - Unexpected error occurred: {e}")
    time.sleep(60)