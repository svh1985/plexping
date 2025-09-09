# Use Alpine Linux as the base image
FROM debian:latest
ENV PATH="$PATH:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
# Set environment variables
ENV PLEX_URL=http://default.local:32400
ENV PLEX_TOKEN=your_plex_token_here

# Install necessary packages: bash, ufw, nftables, Python, and pip
# RUN apk add --no-cache \
#     bash \
#     ufw \
#     nftables \
#     python3 \
#     py3-pip \
#     nano \
#     curl

RUN apt-get -y update && apt-get install -y --no-install-recommends \
    bash \
    ufw \
    nftables \
    python3.13-venv \
    python3-pip \
    nano \
    curl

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

# Use the virtual environment to run the Python script
CMD ["./venv/bin/python","-u", "main.py"]