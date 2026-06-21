#!/bin/sh
set -e

python /scripts/generate_dataset.py --if-empty

exec gunicorn --bind 0.0.0.0:5000 app.main:app
