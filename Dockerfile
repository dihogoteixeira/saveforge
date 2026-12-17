# SaveForge in a container, for a home server or a k8s node on the same network as the PS5.
# No 3D model is part of the image: they are fetched as they are opened and kept in /app/data (a volume).
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends curl ca-certificates libcap2-bin \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY engine engine
COPY vendor vendor
COPY ui ui
COPY LICENSE NOTICE CREDITS.md README.md ./

# The PS5's Data Transfer uses TCP 1004-1005 and UDP 1006, below 1024: let Python bind them without running as root.
RUN setcap cap_net_bind_service=+ep "$(readlink -f "$(command -v python3)")" \
 && useradd --uid 10001 --create-home saveforge \
 && mkdir -p /app/data \
 && chown -R saveforge:saveforge /app

USER 10001
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
VOLUME ["/app/data"]
EXPOSE 7283 1004 1005 1006/udp

# SAVEGARAGE_HOST must be the address the browser opens (the node's LAN IP in k8s); SAVEGARAGE_ALLOW the networks let in.
CMD ["python3", "engine/main.py", "--no-browser"]
