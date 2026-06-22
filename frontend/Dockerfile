FROM docker.m.daocloud.io/library/node:20-slim AS builder

WORKDIR /app

# Copy package configurations and install via npmmirror registry mirror
COPY frontend/package*.json ./
RUN npm install --legacy-peer-deps --registry=https://registry.npmmirror.com

# Copy root .env file and frontend code
COPY .env ./
COPY frontend/ ./

# Run Next.js build
RUN npm run build

# Runner stage
FROM docker.m.daocloud.io/library/node:20-slim AS runner
WORKDIR /app

# Copy built code
COPY --from=builder /app ./

# Expose port (default 8080)
EXPOSE 8080

# Next.js start command on port 8080
CMD ["npx", "next", "start", "-p", "8080"]
