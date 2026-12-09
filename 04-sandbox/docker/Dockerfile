# Minimal Python sandbox for agent code execution
# Pinned by digest so a rebuild starts from the same base. To move it, read the tag's
# current digest: docker buildx imagetools inspect python:3.11-slim-bookworm
# While Aembit's dependency freeze stands, take only an image built before December 5, 2026.
FROM python:3.11-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1

# Create non-root user
RUN groupadd -r sandbox && useradd -r -g sandbox -d /home/sandbox -s /bin/bash sandbox

# Install minimal dependencies (add more as needed)
# WARNING: 'requests' is included for agent code making internal API calls.
# External network access is blocked at the Docker network level (internal: true).
# However, sandboxed code CAN make HTTP calls to other containers in the network.
# Remove 'requests' entirely if HTTP capability is unacceptable for your use case.
# requirements.txt pins requests and each package it needs, with hashes.
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --require-hashes --only-binary=:all: -r /tmp/requirements.txt \
    && rm -rf /root/.cache

# Set working directory
WORKDIR /home/sandbox

# Copy entrypoint
COPY --chown=sandbox:sandbox entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Switch to non-root
USER sandbox

ENTRYPOINT ["/entrypoint.sh"]
