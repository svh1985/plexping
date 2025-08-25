source .env

echo "Building"
docker build -t plexping .

docker rm -f plexping &>/dev/null && echo 'Removed old container'

echo "Running"
#docker run --privileged -e PLEX_URL=$PLEX_URL -e PLEX_TOKEN=$PLEX_TOKEN -e PLEX_USERS_ALLOW_LIST=$PLEX_USERS_ALLOW_LIST -e CHECK_INTERVAL=$CHECK_INTERVAL --network $DOCKER_NETWORK --ip $DOCKER_IP -p 8:8 --name plexping plexping
docker run --privileged -e PLEX_URL=$PLEX_URL -e PLEX_TOKEN=$PLEX_TOKEN -e PLEX_USERS_ALLOW_LIST=$PLEX_USERS_ALLOW_LIST -e CHECK_INTERVAL=$CHECK_INTERVAL --network $DOCKER_NETWORK -p 8:8 --name plexping plexping
echo ""