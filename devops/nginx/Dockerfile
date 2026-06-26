FROM nginx:stable

LABEL MAINTAINER="Erfan Esmaeeli | https://erffan.com"

RUN rm /etc/nginx/conf.d/default.conf

ADD default.conf /etc/nginx/conf.d/default.conf

ADD primary.crt /etc/ssl/crts/primary.crt

ADD private.key /etc/ssl/crts/private.key

EXPOSE 80

EXPOSE 443

CMD ["nginx", "-g", "daemon off;"]
