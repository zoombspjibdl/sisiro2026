#!/bin/bash
cd /home/bspji-node/sisiro
venv/bin/python manage.py migrate --noinput
venv/bin/python manage.py runserver 0.0.0.0:8001
