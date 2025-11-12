# ---- Build Stage ----
FROM node:20-alpine AS build
WORKDIR /app

# Accept build arguments for environment variables
ARG VITE_API_BASE
ARG VITE_AUTH_BASE
ARG VITE_ENABLE_AUTH

# Set them as environment variables for the build
ENV VITE_API_BASE=${VITE_API_BASE}
ENV VITE_AUTH_BASE=${VITE_AUTH_BASE}
ENV VITE_ENABLE_AUTH=${VITE_ENABLE_AUTH}

COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

# ---- Runtime Stage ----
FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
RUN printf 'server { \
  listen 80; \
  server_name _; \
  root /usr/share/nginx/html; \
  index index.html; \
  location / { try_files $uri /index.html; } \
}\n' > /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
