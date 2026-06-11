FROM node:20-slim AS builder

WORKDIR /app

# copy dependency files first for layer caching
COPY package.json package-lock.json ./

# install dependencies
RUN npm ci

# copy source and build
COPY . .
RUN npm run build

# production state - serve with nginx
FROM nginx:alpine

# copy build assets
COPY --from=builder /app/dist /usr/share/nginx/html

# copy nginx config
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]