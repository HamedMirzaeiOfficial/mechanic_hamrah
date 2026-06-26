FROM python:3.9

LABEL MAINTAINER="Erfan Esmaeeli | https:erffan.com"

# set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

RUN mkdir /code
WORKDIR /code
COPY . /code

# Update os
RUN apt-get update

# if you need linux cronjob
RUN apt-get install -y cron vim

# install python dependencies
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

RUN service cron start

# django setup
RUN python manage.py makemigrations --noinput && \
    python manage.py migrate --noinput && \
    python manage.py crontab remove && \
    python manage.py crontab add && \
    python manage.py collectstatic --noinput --clear

# run app by daphne (ASGI + WebSocket support)
CMD ["sh", "-c", "daphne -b 0.0.0.0 -p ${PORT:-8000} config.asgi:application"]

