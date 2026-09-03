import os
from plexapi.server import PlexServer
from datetime import datetime
import time
import subprocess

# Configuration
PLEX_URL = os.getenv('PLEX_URL', 'http://default.local:32400')  # Default value if not set
PLEX_TOKEN = os.getenv('PLEX_TOKEN', 'default_token')  # Default value if not set
CHECK_INTERVAL = int(os.getenv('CHECK_INTERVAL', '60'))  # Check every 60 seconds by default
PLEX_REQUEST_TIMEOUT = int(os.getenv('PLEX_REQUEST_TIMEOUT', '10'))  # Seconds before a Plex request is abandoned
DOCKER_NETWORK = os.getenv('DOCKER_NETWORK', 'unknown')  # Name of the docker network this container was started on
if 'PLEX_USERS_ALLOW_LIST' in os.environ and os.getenv('PLEX_USERS_ALLOW_LIST').strip():
    PLEX_USERS_ALLOW_LIST = os.getenv('PLEX_USERS_ALLOW_LIST') # Comma-separated list of allowed users
    USE_ALLOW_LIST = True
else:
    PLEX_USERS_ALLOW_LIST = ''
    USE_ALLOW_LIST = False

# Validate essential environment variables
if not PLEX_URL or not PLEX_TOKEN or PLEX_URL == 'http://default.local:32400' or PLEX_TOKEN == 'default_token':
    print(f"PLEX_URL and/or PLEX_TOKEN must be set as environment variables.")
    print(f"Exiting...")
    exit(1)

def get_container_ip():
    try:
        result = subprocess.run(["hostname", "-I"], capture_output=True, text=True, check=True)
        return result.stdout.split()[0]
    except Exception:
        return "unknown"

print()
print("--------------------------------------------------------------------------------------")
print(f"{datetime.now()} - Starting Plex Active Sessions Monitor")
print(f"{datetime.now()} - Container IP: {get_container_ip()} | Docker network: {DOCKER_NETWORK}")
print(f"{datetime.now()} - Enabling UFW...")
print(f"{datetime.now()} - UFW ", end='')
subprocess.run(["ufw", "--force", "enable"])
print(f"{datetime.now()} - Using Plex URL: {PLEX_URL}")
print(f"{datetime.now()} - Using Plex Token: ...{PLEX_TOKEN[-4:]}")
if USE_ALLOW_LIST:
    print(f"{datetime.now()} - Using Allow List: {PLEX_USERS_ALLOW_LIST}")
    
else:
    print(f"{datetime.now()} - Not using Allow List: All users are allowed")

print(f"{datetime.now()} - Start monitoring for active sessions every {CHECK_INTERVAL} seconds...")

# Get allow list from environment variable and split into a Python list
ALLOW_LIST = [u.strip() for u in PLEX_USERS_ALLOW_LIST.split(',') if u.strip()]

def is_user_allowed(username):
    return username in ALLOW_LIST

def show_active_sessions(plex_url, plex_token):
    try:
        plex = PlexServer(plex_url, plex_token, timeout=PLEX_REQUEST_TIMEOUT)
        sessions = plex.sessions()
        total = len(sessions)
        allowedUserFound = False

        print(f"{datetime.now()} - Total active Plex sessions: {total}")
        if total > 0:
            for session in sessions:
                # Use the username already embedded in the local session data instead of
                # session.user, which lazily calls out to plex.tv and can hang/time out.
                user = session.usernames[0] if session.usernames else "Unknown"
                title = session.title
                media_type = session.type

                if USE_ALLOW_LIST:
                    allowed = is_user_allowed(user)
                    print(f"{datetime.now()} - User: {user} is watching: {title} ({media_type}) | Allowed: {allowed}")
                    if allowed:
                        allowedUserFound = True
                else:
                    allowedUserFound = True
                    print(f"{datetime.now()} - User: {user} is watching: {title} ({media_type}) | Allowed: All users allowed")

            if allowedUserFound:
                print(f"{datetime.now()} - Active Plex sessions of allowed users: Disabling UFW...")
                print(f"{datetime.now()} - UFW: ", end='')
                subprocess.run(["ufw", "disable"])
            else:
                print(f"{datetime.now()} - Active sessions found of NOT allowed users: Enabling UFW...")
                print(f"{datetime.now()} - UFW: ", end='')
                subprocess.run(["ufw", "--force", "enable"])
        else:
            print(f"{datetime.now()} - No Active Plex sessions found: Enabling UFW...")
            print(f"{datetime.now()} - UFW: ", end='')
            subprocess.run(["ufw", "--force", "enable"])

    except Exception as e:
        print(f"{datetime.now()} - Error occurred: {e}")
        print(f"{datetime.now()} - Enable UFW in case of error")
        print(f"{datetime.now()} - UFW: ", end='')
        subprocess.run(["ufw", "--force", "enable"])
        print()

# Run the function every minute
while True:
    try:
        print()
        print(f"{datetime.now()} - Checking Plex sessions...")
        show_active_sessions(PLEX_URL, PLEX_TOKEN)
        print(f"{datetime.now()} - Sleep: {CHECK_INTERVAL} seconds before next check")
        print()
    except Exception as e:
        print(f"{datetime.now()} - Unexpected error occurred: {e}")
    time.sleep(CHECK_INTERVAL)