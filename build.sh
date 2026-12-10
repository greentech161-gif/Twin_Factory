#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate

# ينشئ حساب المالك أول مرة فقط (من متغيرات DJANGO_SUPERUSER_*)، ويتجاهل لو موجود
if [[ -n "${DJANGO_SUPERUSER_USERNAME:-}" ]]; then
  python manage.py createsuperuser --no-input || true
fi

if [[ "${SEED_DEMO:-}" == "1" ]]; then
  python manage.py seed_demo || true
fi
