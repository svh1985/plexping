source .env

echo "Building"
docker build -t plexping .

echo "Removing old container if exists"
docker ps -q --filter "name=plexping" | grep -q . && docker stop plexping && docker rm -fv plexping
docker ps -q --filter "name=plexping" | grep -q . && echo Found || echo Not Found

echo "Running"
docker run --privileged -e PLEX_URL=$PLEX_URL -e PLEX_TOKEN=$PLEX_TOKEN -e PLEX_USERS_ALLOW_LIST=$PLEX_USERS_ALLOW_LIST --network $DOCKER_NETWORK --ip $DOCKER_IP -p 8:8 --name plexping plexping
echo ""