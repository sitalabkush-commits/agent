# Setup troubleshooting

| Symptom | Fix |
|---|---|
| `sam deploy` fails on Cognito domain already exists | Change `CognitoDomainPrefix` in `template.yaml` — domain must be globally unique. |
| App login returns 401 after Google login | Cognito callback URLs missing `myapp://callback`. Add in Cognito → App client → Hosted UI. |
| `/agent` 502 | Lambda timeout too short — DeepSeek can take 20s+. Default is 60s; check `template.yaml` `Timeout: 60`. |
| "limit_reached" on day 1 | `usage` Lambda wrote a huge cost — check `config/pricing.json` rates, then reset the day row: `aws dynamodb delete-item --table-name multi-hand-agent-data --key '{"pk":{"S":"USER#<sub>"},"sk":{"S":"USAGE#2025-01-01"}}'` |
| WhatsApp webhook 403 | Verify token mismatch. Re-set webhook in Meta with `verify_token` from secret. |
| Telegram setWebhook fails | URL must be HTTPS and reachable; check API Gateway stage is `prod`. |
| Cloud voice returns 502 | Check the `multi-hand-agent/stt` and `multi-hand-agent/google-tts` secrets, and that Cloud Text-to-Speech API and billing are enabled. Details are in the voice Lambda logs. |
| Gmail send fails with `insufficientPermissions` | User didn't grant `gmail.send` scope. Re-connect Google in app → Hands → Gmail → Reconnect. |
| `flutter build` fails on key.properties | File missing in CI — add `ANDROID_KEYSTORE_BASE64` secret and re-run. |
