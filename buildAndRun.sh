source .env

echo "Building"
docker build -t plexping .

docker rm -f plexping &>/dev/null && echo 'Removed old container'

echo "Running"

# The default "bridge" network doesn't support static IPs; only pass --ip
# when running on a user-defined network (e.g. the Unraid macvlan "br0").
IP_ARGS=()
if [ -n "$DOCKER_IP" ] && [ "$DOCKER_NETWORK" != "bridge" ]; then
  IP_ARGS=(--ip "$DOCKER_IP")
fi

docker run -d \
  --cap-drop=ALL --cap-add=NET_ADMIN --cap-add=NET_RAW \
  --security-opt no-new-privileges=true \
  --restart=unless-stopped \
  --log-opt max-size=10m --log-opt max-file=3 \
  -v /etc/localtime:/etc/localtime:ro \
  -e PLEX_URL=$PLEX_URL -e PLEX_TOKEN=$PLEX_TOKEN -e PLEX_USERS_ALLOW_LIST=$PLEX_USERS_ALLOW_LIST -e CHECK_INTERVAL=$CHECK_INTERVAL -e DOCKER_NETWORK=$DOCKER_NETWORK \
  --network $DOCKER_NETWORK "${IP_ARGS[@]}" -p 8:8 --name plexping plexping
echo ""