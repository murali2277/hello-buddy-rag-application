# Stage 1: Build stage
FROM node:20-alpine AS builder

WORKDIR /app

# Copy package configurations and lockfile
COPY package*.json ./

# Install dependencies clean and quick
RUN npm ci

# Declare VITE_API_URL build argument so Vite can embed it at build time
ARG VITE_API_URL
ENV VITE_API_URL=$VITE_API_URL

# Copy the rest of the application files
COPY . .

# Build the React production static pages
RUN npm run build

# Stage 2: Production web server stage
FROM nginx:alpine

# Copy the build output from the first stage to nginx static content path
COPY --from=builder /app/dist /usr/share/nginx/html

# Replace default configuration with custom configuration supporting SPA routing
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose port 80 for traffic
EXPOSE 80

# Run nginx in foreground
CMD ["nginx", "-g", "daemon off;"]
