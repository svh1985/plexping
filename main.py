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

# Get allow list from environment variable and split into a Python list
ALLOW_LIST = [u.strip() for u in PLEX_USERS_ALLOW_LIST.split(',') if u.strip()]

# Tracks the firewall state we last set, so we only call ufw when it actually needs to change.
firewall_enabled = None

def get_container_ip():
    try:
        result = subprocess.run(["hostname", "-I"], capture_output=True, text=True, check=True)
        return result.stdout.split()[0]
    except Exception:
        return "unknown"

def is_user_allowed(username):
    return username in ALLOW_LIST

def set_firewall(enabled):
    """ Enables/disables ufw only if it isn't already in that state.
        Returns (changed, previous_state). """
    global firewall_enabled
    previous = firewall_enabled
    if previous == enabled:
        return False, previous

    args = ["ufw", "--force", "enable"] if enabled else ["ufw", "disable"]
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"{datetime.now()} - WARNING: '{' '.join(args)}' failed: {result.stderr.strip()}")
        return False, previous

    firewall_enabled = enabled
    return True, previous

def state_label(enabled):
    if enabled is None:
        return "unknown"
    return "enabled" if enabled else "disabled"

def show_active_sessions(plex_url, plex_token):
    try:
        plex = PlexServer(plex_url, plex_token, timeout=PLEX_REQUEST_TIMEOUT)
        sessions = plex.sessions()
        total = len(sessions)
        allowed_user_found = False
        descriptions = []

        for session in sessions:
            # Use the username already embedded in the local session data instead of
            # session.user, which lazily calls out to plex.tv and can hang/time out.
            user = session.usernames[0] if session.usernames else "Unknown"
            title = session.title
            media_type = session.type

            if USE_ALLOW_LIST:
                allowed = is_user_allowed(user)
                allowed_user_found = allowed_user_found or allowed
                descriptions.append(f"{user} watching {title} ({media_type}) [{'allowed' if allowed else 'not allowed'}]")
            else:
                allowed_user_found = True
                descriptions.append(f"{user} watching {title} ({media_type})")

        desired_enabled = not (total > 0 and allowed_user_found)
        changed, previous = set_firewall(desired_enabled)

        summary = f"{total} session(s)"
        if descriptions:
            summary += ": " + "; ".join(descriptions)
        transition = f"{state_label(previous)} -> {state_label(desired_enabled)}" if changed else "no change"
        # Stay quiet on genuinely idle checks (nothing watching, nothing changed) so the
        # logs aren't just the same line repeated every CHECK_INTERVAL; still log whenever
        # there's session activity or the firewall state actually changes.
        if total > 0 or changed:
            print(f"{datetime.now()} - Check: {summary} | Firewall: {state_label(desired_enabled)} ({transition})")

    except Exception as e:
        print(f"{datetime.now()} - Error occurred: {e} | Enabling firewall as a safe default")
        set_firewall(True)

print()
print("--------------------------------------------------------------------------------------")
print(f"{datetime.now()} - Starting Plex Active Sessions Monitor")
print(f"{datetime.now()} - Container IP: {get_container_ip()} | Docker network: {DOCKER_NETWORK}")
set_firewall(True)
print(f"{datetime.now()} - Firewall enabled (initial state)")
print(f"{datetime.now()} - Using Plex URL: {PLEX_URL}")
print(f"{datetime.now()} - Using Plex Token: ...{PLEX_TOKEN[-4:]}")
if USE_ALLOW_LIST:
    print(f"{datetime.now()} - Using Allow List: {PLEX_USERS_ALLOW_LIST}")
else:
    print(f"{datetime.now()} - Not using Allow List: All users are allowed")
print(f"{datetime.now()} - Monitoring for active sessions every {CHECK_INTERVAL} seconds...")
print()

while True:
    try:
        show_active_sessions(PLEX_URL, PLEX_TOKEN)
    except Exception as e:
        print(f"{datetime.now()} - Unexpected error occurred: {e}")
    time.sleep(CHECK_INTERVAL)
