# Google OAuth setup (detailed)

1. **console.cloud.google.com** → new project "multi-hand-agent".
2. **APIs & Services → Library**, enable each:
   - Gmail API
   - Google Sheets API
   - Google Drive API
   - Google Docs API
   - Google Calendar API
3. **OAuth consent screen**:
   - Type: External
   - App name, support email, developer contact
   - Scopes (add each):
     - `openid`, `email`, `profile`
     - `.../auth/gmail.modify`
     - `.../auth/gmail.send`
     - `.../auth/spreadsheets`
     - `.../auth/drive.file`
     - `.../auth/documents`
     - `.../auth/calendar`
   - Test users: add your own email while in Testing mode.
4. **Credentials → Create credentials → OAuth client ID → Web application**.
   - Authorised redirect URIs:
     - `https://<cognito-domain>.auth.<region>.amazoncognito.com/oauth2/idpresponse`
     - `http://localhost:3000/callback` (dev)
     - `myapp://callback` (app deep link)
5. Copy Client ID + secret → Secrets Manager `multi-hand-agent/google`.
6. In **Cognito → User pool → Sign-in experience → Federated sign-in → Google**, paste Client ID + secret.
7. In app, user goes to **Hands → Google → Connect**. The app opens the Cognito Hosted UI with `identity_provider=Google` and scopes. On return, it stores the authorization code; backend exchanges for access + refresh tokens, encrypts them with the user's KMS key, and stores in `USER#<sub> / OAUTH#google`.

## Scopes → hands mapping

| Hand | Scope needed |
|---|---|
| Gmail read/summarise | `gmail.modify` |
| Gmail send | `gmail.send` |
| Sheets | `spreadsheets` |
| Drive | `drive.file` |
| Docs | `documents` |
| Calendar | `calendar` |

## Re-consent

If a user disconnects or a scope was added, Hands screen shows **Reconnect**. Backend returns `needs_reauth` when the token is missing a scope; the app re-opens Hosted UI with `prompt=consent`.
