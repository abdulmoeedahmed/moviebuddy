# MovieBuddy website container: builds the React site, then serves it with nginx.
# nginx also forwards /api and /health to the API container over a private
# network, so this is the only container visible from outside.
#
#   docker compose up --build          (from the repository root)

# ---- Stage 1: build the website --------------------------------------------------
FROM node:20-alpine AS build
WORKDIR /web
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build

# ---- Stage 2: serve it (nginx running as an unprivileged user on port 8080) ------
FROM nginxinc/nginx-unprivileged:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /web/dist /usr/share/nginx/html

EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --retries=5 \
  CMD wget -q -O /dev/null http://127.0.0.1:8080/ || exit 1
