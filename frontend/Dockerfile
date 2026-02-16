FROM node:18-alpine AS builder
WORKDIR /usr/src/app
COPY package.json yarn.lock* ./
RUN yarn install --frozen-lockfile || npm install
COPY . .
RUN yarn build

FROM caddy:2
# Copy built static files to Caddy's web root
COPY --from=builder /usr/src/app/build /usr/share/caddy
# Copy Caddyfile to configure reverse proxy for /api
COPY Caddyfile /etc/caddy/Caddyfile
