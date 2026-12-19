#!/bin/sh
API_URL="${API_URL:-http://api:8000}"

echo "waiting for $API_URL ..."
until curl -sf "$API_URL/health" > /dev/null; do sleep 2; done
echo "api is up, generating load"

i=0
while true; do
  i=$((i + 1))
  case $((i % 10)) in
    0) type=fail ;;
    1|2|3|4) type=short ;;
    5|6|7) type=medium ;;
    *) type=long ;;
  esac

  id=$(curl -s -X POST "$API_URL/tasks" -H 'Content-Type: application/json' \
         -d "{\"type\":\"$type\"}" | sed -n 's/.*"id":\([0-9]*\).*/\1/p')

  curl -s "$API_URL/tasks?limit=5" > /dev/null
  [ -n "$id" ] && curl -s "$API_URL/tasks/$id" > /dev/null
  [ $((i % 7)) -eq 0 ] && curl -s "$API_URL/tasks/999999" > /dev/null

  sleep 2
  for back in 1 2 3 4 5; do
    prev=$((id - back))
    [ "$prev" -gt 0 ] && curl -s "$API_URL/tasks/$prev" > /dev/null
  done
done
