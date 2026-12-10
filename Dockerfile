# syntax=docker/dockerfile:1
# Agent Learn: one image with the Flask API, which also serves the built React app.
#   docker build -t agent-learn .
# Behind an HTTPS-inspecting antivirus or proxy, pass a CA bundle for the build only (not kept in the image):
#   docker build --secret id=ca,src=path/to/ca-bundle.pem -t agent-learn .

FROM node:22-slim AS ui
WORKDIR /ui
COPY agent-learn-ui/package.json agent-learn-ui/package-lock.json ./
RUN --mount=type=secret,id=ca,required=false \
    if [ -f /run/secrets/ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/ca; fi; \
    npm ci --no-audit --no-fund
COPY agent-learn-ui/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    TRUST_PROXY=1 \
    DATA_DIR=/tmp/agent-learn
WORKDIR /opt/agent-learn

COPY agent_learn_api/requirements.txt agent_learn_api/requirements.txt
RUN --mount=type=secret,id=ca,required=false \
    if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi; \
    pip install -r agent_learn_api/requirements.txt

COPY agent_learn_api ./agent_learn_api
COPY --from=ui /ui/dist ./agent-learn-ui/dist

RUN useradd --system --uid 10001 agentlearn && chown -R agentlearn /opt/agent-learn
USER agentlearn

EXPOSE 8000
CMD ["python", "-m", "agent_learn_api.app"]
