#!/usr/bin/env bash

python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations app
python manage.py migrate app
python manage.py collectstatic --no-input

exec "$@"