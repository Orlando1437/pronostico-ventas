FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
ARG VITE_API_URL=http://localhost:8007
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY cabeceras-seguridad.conf /etc/nginx/seguridad/cabeceras.conf
# La CSP solo deja conectar con la propia pantalla y con el origen de la API.
ARG VITE_API_URL=http://localhost:8007
RUN ORIGEN=$(echo "$VITE_API_URL" | sed -nE 's#^(https?://[^/]+).*#\1#p') \
    && sed -i "s#__ORIGEN_API__#$ORIGEN#" /etc/nginx/seguridad/cabeceras.conf \
    && nginx -t
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
