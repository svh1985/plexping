# plexping

Keeps an [Unraid](https://unraid.net/) server awake while an allow-listed user is
watching Plex.

Unraid's [Dynamix S3 Sleep](https://forums.unraid.net/topic/93453-plugin-dynamix-s3-sleep/)
plugin puts the server to sleep unless a configured "ping" target responds. This
container is that ping target: it polls the Plex server for active sessions on an
interval and toggles its own firewall (`ufw`) accordingly.

- **Someone allowed is watching** → firewall disabled → the container answers pings →
  server stays awake.
- **No one (allowed) is watching** → firewall enabled → the container stops
  answering pings → S3 Sleep is free to suspend the server.

## How it works

`main.py` runs in a loop:

1. Connects to your Plex server and lists active sessions.
2. If `PLEX_USERS_ALLOW_LIST` is set, checks whether any session belongs to an
   allowed user; if unset, any active session counts.
3. Enables or disables `ufw` based on the result, then sleeps for
   `CHECK_INTERVAL` seconds and repeats.

`ufw` is configured with ICMP `ACCEPT` rules stripped at build time, so
"enabled" = drop pings, "disabled" = respond to pings — that's the signal
S3 Sleep watches for.

## Deploying on Unraid

1. SSH into the Unraid server.
2. Clone the repo (first time) or pull the latest changes:
   ```bash
   git clone https://github.com/svh1985/plexping.git
   cd plexping
   ```
   ```bash
   # already cloned? just update it:
   cd plexping
   git pull
   ```
3. Copy the example env file and fill in your values (see
   [Configuration](#configuration) below):
   ```bash
   cp .env.example .env
   nano .env
   ```
4. Build and (re)start the container:
   ```bash
   ./buildAndRun.sh
   ```

## Configuration

Values to set in your `.env`:

| Variable                | Required | Description                                                                 |
|--------------------------|:--------:|-------------------------------------------------------------------------------|
| `PLEX_URL`               | yes      | Base URL of your Plex server, e.g. `http://192.168.1.10:32400`               |
| `PLEX_TOKEN`             | yes      | Your Plex auth token (see [Getting a Plex token](#getting-a-plex-token) below) |
| `PLEX_USERS_ALLOW_LIST`  | no       | Comma-separated Plex usernames. Unset = any active session keeps the server awake |
| `CHECK_INTERVAL`         | no       | Seconds between checks (default: `60`)                                       |
| `PLEX_REQUEST_TIMEOUT`   | no       | Seconds before a Plex API request is abandoned (default: `10`)               |
| `DOCKER_NETWORK`         | yes      | Docker network to run on                                                      |
| `DOCKER_IP`              | yes*     | Static IP to assign on that network                                          |

\* On Unraid, use a macvlan network (e.g. `br0`) with `DOCKER_IP` set to a fixed LAN
address — that's what gives the container a stable, pingable IP for Dynamix S3
Sleep to target. `DOCKER_IP` is only skipped automatically when `DOCKER_NETWORK`
is the default `bridge` (local testing only), since Docker's default bridge
doesn't support assigning a static IP.

## Getting a Plex token

`PLEX_TOKEN` authenticates this container against your Plex server. Two ways
to get one:

**Option 1: XML view in Plex Web** ([source](https://docs.wizarr.dev/plex/obtain-a-plex-token))
1. Sign in at [app.plex.tv](https://app.plex.tv).
2. Right-click any movie, show, or library item and choose **Get Info** →
   **View XML**.
3. The XML page opens in a new tab — look at its URL for
   `X-Plex-Token=xxxxxxxxxxxx`. Everything after `=` is your token.

**Option 2: [plex-token-generator](https://github.com/ndm13/plex-token-generator)**
1. Open the hosted tool at
   [ndm13.github.io/plex-token-generator](https://ndm13.github.io/plex-token-generator/)
   (runs entirely in your browser, nothing is sent anywhere else) — or clone
   the repo and run it locally.
2. Give it an app name and a UUID (it can generate one for you).
3. Click **Generate PIN** and complete Plex's device-linking flow.
4. It returns your token once linking completes.

Either way, treat the token like a password — it grants full access to your
Plex server. If it's ever exposed, revoke it by signing out of all devices in
your Plex account settings.

## Running

```bash
./buildAndRun.sh
```

This builds the image, removes any existing `plexping` container, and starts a
new one detached, with:

- `--cap-add=NET_ADMIN --cap-add=NET_RAW` and `--cap-drop=ALL` (the minimum
  privileges `ufw`/`nftables` need to manage the container's own firewall,
  instead of full `--privileged`)
- `--restart=unless-stopped` (auto-recovers from a crash or Docker/host restart)
- A `HEALTHCHECK` that verifies the monitor process is still running
- Log rotation (`max-size=10m`, `max-file=3`) so logs don't grow unbounded
- The host's `/etc/localtime` mounted read-only, so container timestamps
  match the Unraid server's local time

## Point Dynamix S3 Sleep at it

In the Dynamix S3 Sleep plugin settings, set the ping target to this
container's IP (`DOCKER_IP`) — the plugin will keep the server awake as long
as the container responds.

## Useful commands

```bash
docker logs -f plexping          # follow activity
docker exec plexping ufw status  # check current firewall state
docker inspect plexping --format '{{.State.Health.Status}}'  # healthcheck status
```
