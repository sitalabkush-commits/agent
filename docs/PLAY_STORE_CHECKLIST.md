# Play Store submission checklist

## Before upload

- [ ] `config/subscription.json` price matches Play Console subscription price.
- [ ] Play Console → Monetise → Products → Subscriptions → `multi_hand_agent_monthly` exists and is **active**.
- [ ] 7-day free trial offer configured on that subscription.
- [ ] `.aab` signed with upload key (not debug key).
- [ ] Target SDK 34+, min SDK 24+.
- [ ] No `MANAGE_EXTERNAL_STORAGE`, no `READ_EXTERNAL_STORAGE` (use SAF picker).
- [ ] `AndroidManifest.xml` lists only: `INTERNET`, `RECORD_AUDIO`, `CAMERA`, `POST_NOTIFICATIONS` (with in-app rationale).
- [ ] `myapp://callback` deep link works (test on device).
- [ ] Privacy policy URL live and reachable.
- [ ] Account deletion URL live (can be the same page) **and** in-app flow works.

## Store listing

- [ ] Title ≤ 30 chars: "Multi-Hand Agent".
- [ ] Short description ≤ 80 chars.
- [ ] Full description (mention English, hands, confirmations, privacy).
- [ ] Screenshots (phone, 4–8):
  1. Onboarding disclaimer
  2. Chat with a tool call shown
  3. Confirmation sheet ("Send this reminder to Rahim, ₹500 due?")
  4. Hands screen
  5. Usage & bill screen
  6. Activity log
- [ ] Feature graphic 1024×500.
- [ ] App icon 512×512.
- [ ] Category: Productivity (or Business).
- [ ] Contact email + website.

## Data safety form

Declare:

| Data type | Collected | Shared | Purpose | Encrypted in transit | Optional |
|---|---|---|---|---|---|
| Email | Yes | No | Account | Yes | No |
| Name | Yes | No | Account | Yes | Yes |
| Files & docs (user-selected) | Yes | No | App functionality | Yes | Yes |
| Messages (WhatsApp/Telegram only when connected) | Yes | No | App functionality | Yes | Yes |
| App activity (tool usage log) | Yes | No | App functionality, Analytics | Yes | No |
| Diagnostics (error logs, no message bodies) | Yes | No | App functionality | Yes | No |

Declare data deletion: **Yes**, via in-app Settings → Delete my account, and via URL.

## Permissions declaration

- **Microphone** — voice input. Requested only when the user taps mic. Justification: "Voice messages are a core input method."
- **Camera** — OCR of bills/receipts. Requested only when the user taps camera. App never scans automatically.
- **Notifications** — task done, reminders. Runtime permission on Android 13+.

## Content rating

- Questionnaire → no violence, no adult content, no gambling, no user-generated public content → **Everyone / 3+**.

## Testing track

- [ ] Upload to **Internal testing** first, add 5 testers, install from Play link, run through:
  - Sign in with Google
  - Send a chat
  - Trigger a confirmation (e.g. "send a test email to myself") → verify Yes/No
  - Make a subscription purchase in test mode
  - Verify 7-day trial shows
  - Delete account
- [ ] Promote to **Closed testing** → **Production**.

## Post-launch

- [ ] Set up crash reporting (Firebase Crashlytics or Sentry).
- [ ] Monitor CloudWatch alarms on Lambda errors + DynamoDB throttles.
- [ ] Check admin dashboard weekly for per-user and per-tool cost.
