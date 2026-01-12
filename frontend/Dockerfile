# Development Dockerfile for Next.js with hot-reloading
FROM node:20-alpine

WORKDIR /app

# Install dependencies first for better caching
COPY package*.json ./
RUN npm install

# Copy source files
COPY . .

# Expose the development port
EXPOSE 3000

# Start in development mode for hot-reloading
CMD ["npm", "run", "dev"]
