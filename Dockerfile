# Use Debian as the base image
FROM debian:latest
ENV PATH="$PATH:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
# PLEX_URL and PLEX_TOKEN are required and must be supplied at "docker run" time (-e).

# Install necessary packages: bash, ufw, nftables, Python, pip, tini, and tzdata
RUN apt-get -y update && apt-get install -y --no-install-recommends \
    bash \
    ufw \
    nftables \
    python3.13-venv \
    python3-pip \
    nano \
    curl \
    tini \
    tzdata

RUN sed -i -E 's/^\s*-A\ ufw-before-input\ -p\ icmp\ --icmp-type.*ACCEPT\s*/#\ \0/g' /etc/ufw/before.rules
RUN sed -i -E 's/^\s*-A\ ufw-before-forward\ -p\ icmp\ --icmp-type.*ACCEPT\s*/#\ \0/g' /etc/ufw/before.rules

# Set the working directory
WORKDIR /app

# Install virtualenv
# RUN python3 -m pip install --no-cache-dir virtualenv

# Create a virtual environment
RUN python3 -m venv venv

# Activate the virtual environment and install dependencies
COPY requirements.txt .
RUN . venv/bin/activate && pip install --no-cache-dir -r requirements.txt

# Copy the Python script into the container
COPY main.py .

# Detect a hung process so Docker/Unraid can restart the container
HEALTHCHECK --interval=60s --timeout=5s --start-period=15s --retries=3 \
    CMD pgrep -f main.py || exit 1

# Use tini as PID 1 for proper signal handling and zombie reaping
ENTRYPOINT ["tini", "--"]

# Use the virtual environment to run the Python script
CMD ["./venv/bin/python","-u", "main.py"]