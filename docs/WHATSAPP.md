# WhatsApp Business Cloud API setup

1. **developers.facebook.com** → Create App → Business type.
2. Add product **WhatsApp**.
3. **WhatsApp → Getting Started**:
   - Copy **Phone Number ID** and **WhatsApp Business Account ID**.
   - Generate a **permanent access token** (System User in Business Manager with `whatsapp_business_messaging` + `whatsapp_business_management`).
4. Add and verify a phone number (test number provided by Meta works for dev).
5. **Message templates** (required for proactive sends outside the 24h window). Create:
   - `reminder_v1` — body: "Hi {{1}}, a reminder: ₹{{2}} is due. Please pay at your convenience."
   - `receipt_v1` — body: "Hi {{1}}, here is your receipt for ₹{{2}}."
   - `followup_v1` — body: "Hi {{1}}, following up on ₹{{2}} due."
   - `generic_v1` — body: "{{1}}"
6. Secrets Manager:
```bash
aws secretsmanager create-secret --name multi-hand-agent/whatsapp \
  --secret-string '{"phone_number_id":"...","waba_id":"...","access_token":"...","verify_token":"choose-random","templates":{"reminder":"reminder_v1","receipt":"receipt_v1","followup":"followup_v1","generic":"generic_v1"}}'
```

7. Webhooks in Meta app:
   · Callback URL: https://<api-id>.execute-api.<region>.amazonaws.com/prod/webhook/whatsapp
   · Verify token: same verify_token.
   · Subscribe to messages.

Incoming messages

The webhook Lambda verifies the signature, maps the sender phone number to a user (looked up in USER#*/WHATSAPP#<phone> index), and appends the message to that user's chat as role=user, source=whatsapp. The agent replies via WhatsApp by calling the same hand.

24-hour window rule

Free-form messages only inside 24h of the user's last message. Outside that, the hand must use a template. whatsapp_hand.send picks template automatically when template_required=true or when the last inbound is older than 24h.

