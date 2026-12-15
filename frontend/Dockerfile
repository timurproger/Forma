FROM node:22-bookworm-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . ./
ARG EXPO_PUBLIC_API_URL=https://forma.oryvanta.xyz
RUN EXPO_PUBLIC_API_URL="$EXPO_PUBLIC_API_URL" npm run build:web

FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist/ /usr/share/nginx/html/
COPY retire-sw.js /usr/share/nginx/html/sw.js
