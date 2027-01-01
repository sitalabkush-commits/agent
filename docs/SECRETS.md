# Secrets reference

All secrets live in AWS Secrets Manager under `multi-hand-agent/<name>`. The backend caches them per Lambda cold start. Nothing is hard-coded in the repo.

| Secret name | Contents | Used by |
|---|---|---|
| `deepseek` | `api_key` | `agent` Lambda |
| `google` | `client_id`, `client_secret` | OAuth exchange |
| `razorpay` | `key_id`, `key_secret`, `webhook_secret` | `tools` (razorpay), webhook |
| `whatsapp` | `phone_number_id`, `waba_id`, `access_token`, `verify_token`, `templates{}` | `tools`, webhook |
| `telegram` | `bot_token`, `webhook_secret` | `tools`, webhook |
| `notion` | `token` | `tools` (notion) |
| `weather` | `api_key` | `tools` (weather) |
| `websearch` | `api_key` | `tools` (web search) |
| `prices` | `alphavantage_key`, `finnhub_key` | `tools` (price lookup) |

## Access pattern

```python
from common.secrets import get_secret
cfg = get_secret("deepseek")        # cached, JSON-decoded
```

The Lambda role has secretsmanager:GetSecretValue on arn:aws:secretsmanager:*:*:secret:multi-hand-agent/* only.

Rotation

Update the value in Secrets Manager; cold starts pick it up. To force refresh without redeploy, the backend caches with a 5-minute TTL so changes propagate quickly.

