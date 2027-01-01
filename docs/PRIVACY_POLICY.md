# Privacy Policy — Multi-Hand Agent

_Last updated: {{DATE}}_

Multi-Hand Agent ("we", "the app") helps you talk to an AI assistant that can use tools you connect, such as Gmail, Google Sheets, Google Calendar, Google Drive, Google Docs, Notion, Telegram, WhatsApp, Razorpay, and SMS.

## What we collect

- **Account**: your email and name from sign-in (Cognito, optionally Google).
- **Content you send**: chat messages, voice transcriptions, photos you choose to scan (OCR), and files you upload to the RAG box.
- **Connected-app data**: the minimum needed to perform a tool you asked for — e.g. a Gmail subject and snippet when you ask to summarise, a sheet row when you ask to update it. We do not bulk-sync or store your mailbox or drive.
- **Usage**: token counts, action counts and the rupee cost of your usage, per day. We use this to show your bill and enforce your spend limit.
- **Activity log**: which tool ran, when, and a short summary of the input and result. Message bodies and access tokens are **not** stored in plain text in the activity log.

## How we use it

- To run the assistant and the tools you enable.
- To show your usage and bill.
- To enforce rate limits, spend limits and safety confirmations.
- To comply with law.

We do **not** sell your data. We do **not** train models on your data.

## Where it is stored

- AWS (region you deploy in — default `ap-south-1`, Mumbai).
- DynamoDB is encrypted at rest by AWS. Connected-app tokens are additionally encrypted with a per-user key.
- Files you upload to the RAG box are stored in S3 under your own prefix, private to your account.

## Who processes it

- **DeepSeek** — chat text and the tool schemas/results you trigger are sent to DeepSeek to generate replies. DeepSeek's privacy terms apply to those calls.
- **Amazon Web Services** — hosting, storage, Translate.
- **Groq** — voice-to-text (Whisper) when the cloud voice engine is used; receives the recorded audio.
- **Google Cloud Text-to-Speech** — text-to-voice when the cloud voice engine is used; receives the reply text.
- **Google** — only when you connect Google and ask a Google hand to run.
- **Meta (WhatsApp)**, **Telegram**, **Razorpay**, **Notion**, **OpenWeather**, **SerpAPI/Brave**, **Alpha Vantage/Finnhub/CoinGecko** — only when you enable the matching hand and trigger it.

## Your controls

- **Memory**: view and delete anything the agent remembers about you, in the app.
- **Files**: view and delete uploaded RAG files, in the app.
- **Activity log**: view every action the agent took, in the app.
- **Hands**: switch any hand off at any time.
- **Delete account and data**: Settings → Delete my account. This deletes your Cognito user, all DynamoDB items under your user id, and all S3 objects under `users/<your-id>/`. We run deletion immediately and confirm in-app.

## Children

The app is not directed to children under 13. If you believe a child has used it, contact us and we will delete the account.

## Contact

{{SUPPORT_EMAIL}}

## Changes

We will update the "Last updated" date when this policy changes and notify you in-app for material changes.
