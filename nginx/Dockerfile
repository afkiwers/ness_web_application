FROM nginx:latest

ADD nginx.conf /etc/nginx/nginx.conf

# Friendly static error pages nginx serves from /_errors/ when the app is unreachable.
# Regenerate with: cd NessWebServer && python manage.py export_error_pages ../nginx/error-pages
COPY error-pages/ /usr/share/nginx/html/_errors/

RUN mkdir -p /var/www/media /var/www/static && \
    chown -R nginx:nginx /var/www/media /var/www/static
