FROM python:3.12-alpine

RUN apk add --no-cache nginx

WORKDIR /app

COPY server/requirements.txt /app/server/requirements.txt
RUN pip install --no-cache-dir -r /app/server/requirements.txt

COPY server/ /app/server/
COPY start.sh /start.sh
COPY nginx.conf /etc/nginx/http.d/default.conf

COPY index.html manifest.json sw.js /usr/share/nginx/html/
RUN mkdir -p /usr/share/nginx/html/logos /usr/share/nginx/html/posters \
    && chmod +x /start.sh \
    && mkdir -p /data

ENV DB_PATH=/data/mediacenter.db
VOLUME ["/data"]
EXPOSE 8888

CMD ["/start.sh"]
