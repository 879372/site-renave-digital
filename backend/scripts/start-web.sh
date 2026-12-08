#!/bin/sh
# Servidor da API. Workers sync; tarefas curtas rodam na própria requisição.
# timeout 150 s: acima do timeout de 120 s da Geranet (emissão de NF-e síncrona).
exec gunicorn config.wsgi:application \
  --bind "0.0.0.0:${PORT:-8000}" \
  --workers "${WEB_CONCURRENCY:-3}" \
  --timeout 150 \
  --graceful-timeout 30 \
  --forwarded-allow-ips "*" \
  --access-logfile - \
  --error-logfile -
