FROM --platform=$BUILDPLATFORM node:24-bookworm-slim AS styles
WORKDIR /build
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ web/
RUN npm run css

FROM python:3.13-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    RADAR_DB_DIR=/var/lib/radar
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && install -d -o 10001 -g 10001 "$RADAR_DB_DIR"

COPY divar_rent_radar/ divar_rent_radar/
COPY data/ data/
COPY --from=styles /build/web web/

USER 10001:10001
EXPOSE 8420
CMD ["python", "-m", "uvicorn", "web.app:app", "--host", "0.0.0.0", "--port", "8420"]
