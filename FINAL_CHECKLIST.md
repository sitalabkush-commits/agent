# Final checklist — Multi-Hand Agent

## Build & deploy

- [ ] `aws configure` works and points at the right account/region.
- [ ] `backend/template.yaml` deploys with `sam build && sam deploy --guided`.
- [ ] Stack outputs copied into `android/lib/core/env.dart` (API base, region, User Pool ID, Client ID, Hosted UI domain).
- [ ] All Secrets Manager secrets created (run `backend/scripts/create_secrets.sh` after editing values).
- [ ] Cognito Google federation configured (see `docs/GOOGLE_OAUTH.md`).
- [ ] Webhooks registered:
  - Telegram: `setWebhook` with the prod URL + secret token.
  - WhatsApp: webhook URL + verify token set in Meta.
  - Razorpay: webhook URL + secret set in Razorpay dashboard.

## Backend tests

- [ ] `cd backend && pytest -q` is green.
- [ ] `sam validate --template template.yaml` passes.
- [ ] `python backend/scripts/local_run.py` prints a 200 response.

## Android app

- [ ] `flutter test` passes.
- [ ] `flutter build appbundle --release` succeeds locally with `key.properties`.
- [ ] App installs on a real device; disclaimer → login → chat flow works end-to-end.
- [ ] Mic permission requested only when the mic button is tapped.
- [ ] Camera permission requested only when the camera button is tapped.
- [ ] Confirmation sheet appears for `gmail_send`, `telegram_send`, `whatsapp_send`, `sms_send`, `sheets_append`, `sheets_update`, `drive_upload`, `docs_create`, `notion_write`, `calendar_create`, `razorpay_payment_link`, `reminder_create`.
- [ ] Saying "No" in the confirmation sheet drops the action and logs it as `rejected`.
- [ ] Usage screen shows live cost in ₹, tokens in/out, calls, actions.
- [ ] Plan screen shows trial status, price, subscribe button.
- [ ] Settings → Delete my account wipes data and returns to the disclaimer screen.

## Hard rule — no arithmetic by the model

- [ ] The system prompt in `functions/agent/app.py` states the rule.
- [ ] `calculate`, `gst_compute`, `report_totals` are always exposed regardless of user settings (`schemas.schemas_for` tests this).
- [ ] `hands/calculator.py` rejects code injection and division by zero.
- [ ] `hands/gst.py` handles all 5 Indian slabs, inclusive and exclusive.
- [ ] `hands/reports.py` totals with and without grouping.
- [ ] `tests/test_hand_gst_gst_integration.py` proves the bill chain runs entirely through tools.

## Safety

- [ ] Every risky hand has `requires_confirmation: true` in its schema.
- [ ] Every confirmation tool has a `preview()` returning `en`.
- [ ] `tool_router.execute` raises `ConfirmationRequired` unless `ctx.confirmed` is true.
- [ ] Webhooks verify signatures (HMAC for WhatsApp and Razorpay, secret header for Telegram).
- [ ] Activity log records every tool call with `(time, user, tool, input_summary, result)`.
- [ ] No message bodies or tokens in logs (redaction tested in `logging_utils.py`).

## Privacy & data

- [ ] Privacy policy published and URL reachable.
- [ ] Account deletion in-app works and removes DynamoDB items, S3 objects, Cognito user, global links.
- [ ] RAG chunks are scoped to `USER#<sub>` — a user can never retrieve another user's chunks (tested).
- [ ] OCR refuses S3 keys outside `users/<sub>/` (tested in `ocr_hand`).
- [ ] OAuth tokens stored encrypted with KMS envelope (AES-GCM); plaintext never persisted.

## Billing & limits

- [ ] Per-user monthly limit enforced at 100% with localized error.
- [ ] 80% warning surfaces in the app.
- [ ] Usage rows written for every DeepSeek call, every tool action, every cloud voice call.
- [ ] 7-day trial started automatically on sign-up (post-confirmation trigger).
- [ ] Subscription status re-checked on every agent turn (`entitlement.check_entitlement`).
- [ ] Play Billing product `multi_hand_agent_monthly` exists and is active.

## CI/CD

- [ ] `backend-ci.yml` runs on PRs and passes.
- [ ] `backend-deploy.yml` deploys on merge to main.
- [ ] `android-release.yml` builds signed AAB + APK on tag push and creates a GitHub Release.
- [ ] All repo secrets set: `AWS_DEPLOY_ROLE_ARN` (or AWS keys), `AWS_REGION`, `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`, `API_BASE`, `USER_POOL_ID`, `USER_POOL_CLIENT_ID`, `HOSTED_UI_DOMAIN`.
- [ ] OIDC role created and trusted by GitHub Actions (recommended over long-lived keys).

## Play Store

- [ ] `.aab` uploaded to Internal testing first.
- [ ] Data safety form filled (see `docs/PLAY_STORE_CHECKLIST.md`).
- [ ] Content rating: Everyone / 3+.
- [ ] Target SDK 34, min SDK 24.
- [ ] Privacy policy URL and account deletion URL in listing.
- [ ] Screenshots: disclaimer, chat, confirmation sheet, hands, usage, activity.
- [ ] Subscription product live in Play Console with 7-day free trial offer.
- [ ] Test purchase in test mode with a real account.
- [ ] Promote Internal → Closed → Production.

## Owner-only admin

- [ ] Set `AdminEmails` stack parameter to the owner's email.
- [ ] Owner opens `/admin/overview` and sees cost per user and per tool.
- [ ] Non-owner gets 403.

## Known limitations to document before launch

- Cloud voice fallback requires the user to be online and the Lambda to complete
  within 60s. Long audio files (> 5 minutes) may time out; the app falls back
  to on-device transcription in that case.
- WhatsApp templates must be approved by Meta before proactive sends work outside
  the 24-hour window. Until approval, free-form sends only work inside the window.
- Gmail send requires the `gmail.send` scope; users who connected before that
  scope was added will need to reconnect in Hands → Gmail.
- OCR server fallback (Textract) is billed per page; the Usage screen shows it
  under the `ocr_read` tool cost.
- The `entitlement` check assumes Play purchase tokens are verified. In dev
  (`PLAY_VERIFY=off`) the server trusts the token — do not ship with that set.
