#!/usr/bin/env bash
# Creates all optional secrets if missing. Edit the values before running.
set -euo pipefail

create() {
  local name="$1" value="$2"
  if aws secretsmanager describe-secret --secret-id "multi-hand-agent/$name" >/dev/null 2>&1; then
    echo "exists: $name"
  else
    aws secretsmanager create-secret --name "multi-hand-agent/$name" --secret-string "$value" >/dev/null
    echo "created: $name"
  fi
}

create deepseek   '{"api_key":"sk-REPLACE"}'
create google     '{"client_id":"REPLACE","client_secret":"REPLACE"}'
create razorpay   '{"key_id":"rzp_REPLACE","key_secret":"REPLACE","webhook_secret":"REPLACE"}'
create whatsapp   '{"phone_number_id":"REPLACE","waba_id":"REPLACE","access_token":"REPLACE","verify_token":"REPLACE","templates":{"reminder":"reminder_v1","receipt":"receipt_v1","followup":"followup_v1","generic":"generic_v1"}}'
create telegram   '{"bot_token":"REPLACE","webhook_secret":"REPLACE"}'
create notion     '{"token":"REPLACE"}'
create weather    '{"api_key":"REPLACE"}'
create websearch  '{"api_key":"REPLACE"}'
create stt        '{"api_key":"REPLACE"}'
create google-tts '{"api_key":"REPLACE"}'
create prices     '{"alphavantage_key":"REPLACE","finnhub_key":"REPLACE"}'

echo "Done. Edit each secret in the console with real values."
