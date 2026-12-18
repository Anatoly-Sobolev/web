FROM php:8.4-fpm-alpine
RUN apk add --no-cache postgresql-dev \
 && docker-php-ext-install pdo_pgsql
COPY zz-mera.conf /usr/local/etc/php-fpm.d/zz-mera.conf
WORKDIR /var/www/app
