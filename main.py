import os
from plexapi.server import PlexServer
from datetime import datetime
import time
import subprocess

# Configuration
PLEX_URL = os.getenv('PLEX_URL', 'http://default.local:32400')  # Default value if not set
PLEX_TOKEN = os.getenv('PLEX_TOKEN', 'default_token')  # Default value if not set
if 'PLEX_USERS_ALLOW_LIST' in os.environ: 
    PLEX_USERS_ALLOW_LIST = os.getenv('PLEX_USERS_ALLOW_LIST') # Comma-separated list of allowed users
    USE_ALLOW_LIST = True
else:
    USE_ALLOW_LIST = False

# Validate essential environment variables
if not PLEX_URL or not PLEX_TOKEN or PLEX_URL == 'http://default.local:32400' or PLEX_TOKEN == 'default_token':
    print(f"PLEX_URL and/or PLEX_TOKEN must be set as environment variables.")
    print(f"Exiting...")
    exit(1)

print(f"{datetime.now()} - Starting Plex Active Sessions Monitor")
print(f"{datetime.now()} - Using Plex URL: {PLEX_URL}")
print(f"{datetime.now()} - Using Plex Token: {PLEX_TOKEN}")
if 'PLEX_USERS_ALLOW_LIST' in os.environ:
    print(f"{datetime.now()} - Not using Allow List, all users are allowed")
else:
    print(f"{datetime.now()} - Using Allow List: {PLEX_USERS_ALLOW_LIST}")

print(f"{datetime.now()} - Monitoring active sessions...")
print()

# Get allow list from environment variable and split into a Python list
ALLOW_LIST = [u.strip() for u in PLEX_USERS_ALLOW_LIST.split(',') if u.strip()]

def is_user_allowed(username):
    return username in ALLOW_LIST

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

                if USE_ALLOW_LIST:
                    allowed = is_user_allowed(user)
                    print(f"{datetime.now()} -  - {user} is watching {title} ({media_type}) | Allowed: {allowed}")
                    if allowed:
                        print(f"{datetime.now()} - User {user} is allowed. Disabling UFW.")
                        subprocess.run(["ufw", "disable"])
                    else:
                        print(f"{datetime.now()} - User {user} is NOT allowlisted. Ignoring.")
                else:
                    print(f"{datetime.now()} -  - {user} is watching {title} ({media_type}) | Allowed: {allowed}")
                    print(f"{datetime.now()} - Disabling UFW.")
                    subprocess.run(["ufw", "disable"])
        else:
            print(f"{datetime.now()} - No active sessions found. Enabling UFW.")
            subprocess.run(["ufw", "enable"])

    except Exception as e:
 
        print(f"{datetime.now()} - Error occurred: {e}")

        print("Enable UFW in case of error")
        subprocess.run(["ufw", "enable"])
        print()

# Run the function every minute
while True:
    try:
        print("UFW:")
        subprocess.run(["ufw", "status"])
        print()
        print("Checking Plex sessions...")
        show_active_sessions(PLEX_URL, PLEX_TOKEN)
        print(f"{datetime.now()} - Sleep for 60 seconds before next check")
        print()
    except Exception as e:
        print(f"{datetime.now()} - Unexpected error occurred: {e}")
    time.sleep(60)