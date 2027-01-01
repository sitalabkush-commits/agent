# Telegram bot setup

1. Open Telegram, message **@BotFather**, `/newbot`, pick name + username. Copy the token.
2. Secrets Manager:
```bash
aws secretsmanager create-secret --name multi-hand-agent/telegram \
  --secret-string '{"bot_token":"123456:ABC...","webhook_secret":"choose-random"}'
```

3. After sam deploy, register webhook:

```bash
curl -F "url=https://<api-id>.execute-api.<region>.amazonaws.com/prod/webhook/telegram" \
     -F "secret_token=<webhook_secret>" \
     "https://api.telegram.org/bot<BOT_TOKEN>/setWebhook"
```

4. In the app: Hands → Telegram → Connect → app shows a 6-digit code → user sends /start <code> to the bot. Backend maps telegram_chat_id ↔ user_sub in DynamoDB.

Sending

telegram_hand.send(chat_id, text) → Bot API sendMessage. Voice notes: upload OGG/Opus to sendVoice. Incoming voice notes are downloaded, transcribed (cloud voice fallback), and appended to the chat.

