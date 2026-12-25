FROM node:22-alpine AS build
WORKDIR /site
COPY frontend/package*.json ./
RUN npm ci --no-fund --no-audit
COPY frontend/ ./
RUN npm run build

FROM caddy:2-alpine
COPY --from=build /site/dist/ /srv/dango/
COPY deploy/Caddyfile /etc/caddy/Caddyfile
