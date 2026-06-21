FROM node:20-slim AS builder

WORKDIR /app

# Copy package configurations and install
COPY package*.json ./
RUN npm install --legacy-peer-deps

# Copy source and build
COPY . .
RUN npm run build

# Runner stage
FROM node:20-slim AS runner
WORKDIR /app

COPY --from=builder /app ./

# Expose port (default 8080)
EXPOSE 8080

# Next.js start command on port 8080
CMD ["npx", "next", "start", "-p", "8080"]
