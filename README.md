# Multi-Hand Agent

One brain (DeepSeek) with many hands (tools). Talk by text or voice in English, and the agent does real work across your apps: Gmail, Sheets, Calendar, Razorpay, WhatsApp, Telegram, UPI, PDFs, and more.

Built for small shopkeepers, tutors and coaching centres in India. Android app in Flutter, serverless backend on AWS (SAM).

> **Hard rule:** the model never does arithmetic. Every number is computed in Python and handed to the model as a ready value. The model only writes the wording around it.

---

## 1. What's in the box

- **Backend** — AWS SAM. API Gateway, Python Lambdas, DynamoDB (single-table per user partition), S3 (user files), Cognito (auth), Secrets Manager (DeepSeek key, OAuth creds, Razorpay, WhatsApp, Telegram), EventBridge (proactive + reminders), Whisper + Google Cloud Text-to-Speech (cloud voice).
- **Android app** — Flutter. Dark/light theme, one accent colour, English, on-device ML Kit OCR + speech engine with cloud fallback, Google Play Billing, confirmation sheet for every risky action.
- **Hands** — 21 tool modules (Groups 1–4) plus calculator, GST helper, reports engine. All pure Python, fully unit tested.
- **Advanced** — Memory per user, RAG box over user files (private), proactive morning checks, multi-step workflows with step-by-step progress and a Stop button, two voice engines (phone default, cloud fallback).
- **Guardrails** — Confirmations for any send/create/pay/edit action. Full activity log per user. Per-user rate limits. Per-user monthly spend limit with 80% warning and 100% stop.
- **Billing** — 7-day free trial, monthly subscription via Google Play Billing (price in `config/subscription.json`), checked server-side. Usage screen shows tokens, actions and rupee cost per day/week/month, all totalled by code.

---

## 2. One-time setup

### 2.1 Prerequisites

- AWS account with permission to create IAM, Lambda, API Gateway, DynamoDB, S3, Cognito, EventBridge, Secrets Manager.
- AWS CLI v2 configured (`aws configure`).
- AWS SAM CLI (`sam --version` should be ≥ 1.100).
- Node 18+ and Python 3.12.
- Flutter 3.22+ (`flutter --version`), Android SDK 34, JDK 17.
- A GitHub repo (for CI/CD).

### 2.2 DeepSeek API key

1. Create an account at **platform.deepseek.com**.
2. In **API Keys**, create a key. Copy it — you won't see it again.
3. Store it only in AWS Secrets Manager (never in the repo):

```bash
aws secretsmanager create-secret \
  --name multi-hand-agent/deepseek \
  --secret-string '{"api_key":"sk-REPLACE_ME"}'
```

The backend reads this secret at cold start and caches it in memory. The app never sees it.

### Cloud voice (Whisper + Google Cloud TTS)

1. STT: create a key at console.groq.com. It runs Whisper `whisper-large-v3-turbo`.
2. TTS: in Google Cloud, enable **Cloud Text-to-Speech API** (billing must be on), create an API key and restrict it to that API.
3. Store both:

```bash
aws secretsmanager create-secret --name multi-hand-agent/stt --secret-string '{"api_key":"..."}'
aws secretsmanager create-secret --name multi-hand-agent/google-tts --secret-string '{"api_key":"..."}'
```

The template parameters `SttUrl`, `SttModel` and `TtsVoice` change the provider or voice. If you change the STT model or voice tier, update the prices in `PricingConfig` too.

2.3 Cognito

Created automatically by backend/template.yaml (User Pool + App Client, email + Google federation). After the first deploy, from CloudFormation → Outputs copy:

· UserPoolId, UserPoolClientId, UserPoolDomain

In Cognito → User pool → Sign-in experience → Federated identity provider sign-in, add Google. Paste your Google Client ID and secret (see §2.4).

In Cognito → App integration → App client → Hosted UI, set callback URLs:

```
http://localhost:3000/callback
myapp://callback
```

2.4 Google OAuth (Gmail, Sheets, Drive, Docs, Calendar)

1. Go to console.cloud.google.com → new project.
2. APIs & Services → Enable APIs, enable:
   · Gmail API
   · Google Sheets API
   · Google Drive API
   · Google Docs API
   · Google Calendar API
3. OAuth consent screen → External → fill app name, support email, developer contact. Add scopes:
   · openid, email, profile
   · https://www.googleapis.com/auth/gmail.modify
   · https://www.googleapis.com/auth/gmail.send
   · https://www.googleapis.com/auth/spreadsheets
   · https://www.googleapis.com/auth/drive.file
   · https://www.googleapis.com/auth/documents
   · https://www.googleapis.com/auth/calendar
4. Credentials → Create OAuth Client ID → Web application.
   · Authorised redirect URIs:
     · https://<your-cognito-domain>/oauth2/idpresponse
     · http://localhost:3000/callback
     · myapp://callback
5. Copy Client ID + secret into Secrets Manager:

```bash
aws secretsmanager create-secret \
  --name multi-hand-agent/google \
  --secret-string '{"client_id":"...","client_secret":"..."}'
```

6. In the Android app, add a deep link myapp://callback (already configured in AndroidManifest.xml).

2.5 Razorpay

1. Sign up at dashboard.razorpay.com → Settings → API Keys → Generate Key.
2. Secrets Manager:

```bash
aws secretsmanager create-secret \
  --name multi-hand-agent/razorpay \
  --secret-string '{"key_id":"rzp_...","key_secret":"..."}'
```

3. Webhook (to mark a sheet row paid when payment succeeds):
   · Razorpay → Settings → Webhooks → Add.
   · URL: https://<api-id>.execute-api.<region>.amazonaws.com/prod/webhook/razorpay
   · Events: payment_link.paid, payment.captured.
   · Secret is stored in the same secret under "webhook_secret".

2.6 WhatsApp Business Cloud API

1. Go to developers.facebook.com → create app → WhatsApp → Setup.
2. Note: Phone Number ID, WhatsApp Business Account ID, Temporary/Permanent Access Token.
3. Add a verified phone number.
4. Create the 4 templates you'll use (reminder, receipt, follow-up, generic) and note their names.
5. Secrets Manager:

```bash
aws secretsmanager create-secret \
  --name multi-hand-agent/whatsapp \
  --secret-string '{"phone_number_id":"...","waba_id":"...","access_token":"...","verify_token":"choose-a-verify-token","templates":{"reminder":"reminder_v1","receipt":"receipt_v1","followup":"followup_v1"}}'
```

6. Set the webhook URL in Meta for incoming messages:
   https://<api-id>.execute-api.<region>.amazonaws.com/prod/webhook/whatsapp

2.7 Telegram

1. In Telegram, message @BotFather → /newbot → get a token.
2. Secrets Manager:

```bash
aws secretsmanager create-secret \
  --name multi-hand-agent/telegram \
  --secret-string '{"bot_token":"123456:ABC...","webhook_secret":"pick-a-secret"}'
```

3. After deploy, register the webhook:

```bash
curl -F "url=https://<api-id>.execute-api.<region>.amazonaws.com/prod/webhook/telegram" \
     "https://api.telegram.org/bot<BOT_TOKEN>/setWebhook"
```

2.8 SMS (AWS SNS)

1. SNS → Text messaging (SMS) → Pinpoint is not required; use direct publish.
2. In Sandbox, verify sender or request production access (India DLT registration is required by TRAI — see AWS docs on SNS SMS in India).
3. No secret needed. Lambda uses its IAM role.

2.9 Other hands

· Notion — notion.so/my-integrations → new integration → token. Store in multi-hand-agent/notion.
· Weather — openweathermap.org → API key. Store in multi-hand-agent/weather.
· Web search — SerpAPI or Brave Search API. Store in multi-hand-agent/websearch.
· Price lookups — alpha Vantage or Finnhub + CoinGecko (free). Store in multi-hand-agent/prices.
· Translation — uses AWS Translate via IAM, no secret.

Create all optional secrets in one go:

```bash
bash backend/scripts/create_secrets.sh
```

(edit values in the script first)

2.10 Subscription config

Edit config/subscription.json:

```json
{
  "trial_days": 7,
  "product_id": "multi_hand_agent_monthly",
  "price_inr": 99,
  "play_console_product_id": "multi_hand_agent_monthly"
}
```

Create the matching in-app product in Play Console → Monetise → Products → Subscriptions → new subscription multi_hand_agent_monthly.

---

3. Deploy with one command

```bash
cd backend
sam build --use-container
sam deploy --guided
```

sam deploy --guided asks once and saves answers to samconfig.toml. After that, deploy is just:

```bash
sam build && sam deploy
```

Deploy outputs (API URL, User Pool ID, etc.) are in CloudFormation → multi-hand-agent-backend → Outputs. Copy the API URL into android/lib/core/env.dart:

```dart
class Env {
  static const apiBase = 'https://<api-id>.execute-api.<region>.amazonaws.com/prod';
  static const region  = 'ap-south-1';
  static const userPoolId = '<from outputs>';
  static const userPoolClientId = '<from outputs>';
  static const hostedUiDomain = '<your-domain>.auth.<region>.amazoncognito.com';
}
```

---

4. Run the Android app

```bash
cd android
flutter pub get
flutter run --dart-define=ENV=dev
```

For release:

```bash
flutter build appbundle --release --dart-define=ENV=prod
flutter build apk --release --dart-define=ENV=prod
```

Outputs:

· android/build/app/outputs/bundle/release/app-release.aab (Play Store)
· android/build/app/outputs/flutter-apk/app-release.apk (direct install)

---

5. CI/CD — GitHub Actions

Three workflows in .github/workflows/:

Workflow Trigger What it does
backend-ci.yml PR to main Lints Python, runs pytest, runs sam validate
backend-deploy.yml Push to main touching backend/** sam build && sam deploy --no-confirm-changeset
android-release.yml Tag v*.*.* Builds signed .aab and .apk, uploads as artifacts, creates GitHub Release

Repo secrets you must add

Settings → Secrets and variables → Actions → New repository secret:

Secret Purpose
AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY Deploy role (use OIDC in prod, see below)
AWS_REGION e.g. ap-south-1
ANDROID_KEYSTORE_BASE64 base64 -w0 keystore.jks
ANDROID_KEYSTORE_PASSWORD keystore store password
ANDROID_KEY_ALIAS key alias
ANDROID_KEY_PASSWORD key password
PLAY_SERVICE_ACCOUNT_JSON optional, for Play Console upload

Prefer OIDC over long-lived keys — create an IAM role gh-deploy-multi-hand-agent, trust token.actions.githubusercontent.com, and replace AWS_ACCESS_KEY_ID with role-to-assume in the workflow (already scaffolded with a comment).

How to build a signed release locally

```bash
keytool -genkeypair -v \
  -keystore ~/multi-hand-agent.jks \
  -alias multi_hand_agent \
  -keyalg RSA -keysize 2048 -validity 10000
```

Then create android/android/key.properties (gitignored):

```properties
storePassword=...
keyPassword=...
keyAlias=multi_hand_agent
storeFile=/absolute/path/to/multi-hand-agent.jks
```

android/android/app/build.gradle reads this file and signs the release build. In CI, the workflow decodes ANDROID_KEYSTORE_BASE64 to android/android/key.properties + keystore file before running flutter build.

---

6. Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest -q
```

```bash
cd android
flutter test
```

Covered:

· Calculator, GST, reports, money parsing, dates — no model arithmetic path
· Billing/usage limits (80% warning, 100% stop)
· Tool router (correct hand called, schema validated, confirmation gate enforced)
· Agent Lambda integration with mocked DeepSeek + mocked hands
· Memory and RAG (chunking, per-user isolation)

---

7. Safety & privacy

· Confirmation gate — any hand that sends, creates, pays, or edits produces a preview and requires Yes. Reading and summarising never prompt.
· Activity log — every action stores (time, user, tool, input_summary, result_status). Viewable in the app under Activity. Message bodies and tokens are never logged in plain text.
· Encryption — OAuth tokens and secrets are encrypted at rest with KMS (common/crypto.py). DynamoDB has encryption at rest by default; we add a per-user data key envelope.
· Rate limits — per-user, per-tool sliding window in DynamoDB (common/rate_limit.py). Default 30 tool calls / 5 min / user.
· Spend limit — per-user monthly limit. Warning at 80%, hard stop at 100% with a clear message in chat and on the Usage screen.
· Delete my account and data — Settings → delete → backend account Lambda deletes all DynamoDB items for that user, S3 objects under users/<uid>/, Cognito user, and RAG index entries. One API call.
· Privacy policy — docs/PRIVACY_POLICY.md. Publish it as a page (e.g. GitHub Pages) and paste the URL in Play Console.

---

8. Play Store checklist

See docs/PLAY_STORE_CHECKLIST.md for the full list. Summary:

☐ App signed with upload key, .aab uploaded to Internal testing first.
☐ Data safety form — declare: email, name, files (user-selected), messages (if WhatsApp/Telegram enabled), usage data. All encrypted in transit and at rest.
☐ Privacy policy URL live.
☐ Account deletion URL + in-app flow (required by Play).
☐ Permissions rationale: microphone (voice), camera (OCR — only when user taps), notifications (task done, reminders).
☐ No READ_EXTERNAL_STORAGE / MANAGE_EXTERNAL_STORAGE — use Storage Access Framework (file picker) only.
☐ Subscription product live in Play Console with matching ID multi_hand_agent_monthly, price ₹99 (or your chosen).
☐ 7-day free trial set in Play Console subscription offer.
☐ Content rating questionnaire → 3+ / Everyone.
☐ Target API level 34+.
☐ Screenshots: onboarding disclaimer, chat, confirmation sheet, hands screen, usage screen.

---

9. House rules the code enforces

1. No arithmetic by the model. Every calculation goes through hands/calculator.py, hands/gst.py, hands/reports.py, common/money.py, common/dates.py. The tool schemas return numbers, and the system prompt forbids the model from computing.
2. No secrets in the repo. All credentials live in Secrets Manager. The app never calls DeepSeek directly — the /agent endpoint is the only path.
3. Confirmation before consequence. The tool_router returns a pending_confirmation when a hand requires it; the agent loop pauses and the client shows the sheet. On "Yes", the agent resumes with confirmed=true. On "No", the action is dropped and logged as rejected.
4. Kind errors. Every failure maps to a plain-language message with a next step, in the user's chosen language. No stack traces to the user.
5. Proactive mode only suggests. The morning job writes a suggestion into the chat, never executes a hand.

---

10. Support

· Architecture deep-dive: docs/ARCHITECTURE.md
· Setup troubleshooting: docs/SETUP.md
· Per-hand setup: docs/TELEGRAM.md, docs/WHATSAPP.md, docs/RAZORPAY.md, docs/GOOGLE_OAUTH.md
· Privacy: docs/PRIVACY_POLICY.md

