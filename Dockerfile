FROM node:22-alpine AS ui
WORKDIR /build
COPY package*.json client.tsx ./
RUN npm ci && npm run build

FROM python:3.14-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m player && mkdir /data && chown player /data
COPY engine.py server.py bots.py ./
COPY static/ static/
COPY --from=ui /build/static/ static/
ENV HOST=0.0.0.0 GAME_DB=/data/games.sqlite3
USER player
EXPOSE 8080
CMD ["python","server.py"]
