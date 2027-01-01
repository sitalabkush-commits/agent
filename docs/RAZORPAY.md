# Razorpay setup

1. Create account at dashboard.razorpay.com. Complete KYC for live mode.
2. **Settings → API Keys → Generate Key**. Copy Key ID + Key Secret.
3. **Settings → Webhooks → Add**:
   - URL: `https://<api-id>.execute-api.<region>.amazonaws.com/prod/webhook/razorpay`
   - Events: `payment_link.paid`, `payment.captured`
   - Secret: pick a random string, store it.
4. Secrets Manager:
```bash
aws secretsmanager create-secret --name multi-hand-agent/razorpay \
  --secret-string '{"key_id":"rzp_test_...","key_secret":"...","webhook_secret":"..."}'
```

5. Test in sandbox: create a payment link via the app ("Create a ₹500 payment link for Rahim"), open link, pay with Razorpay test card 4111 1111 1111 1111. Webhook marks the corresponding sheet row PAID.

How the hand works

· razorpay_hand.create_payment_link(amount_inr, description, customer_name, phone, email, reference_id)
· Stores reference_id → sheet_row mapping in DynamoDB under USER#<sub> / PAYMENT#<ref>.
· Webhook handler looks up the mapping, calls sheets_hand.update_row with status=PAID, writes an activity entry, and queues a chat message: "Rahim's ₹500 is paid."
· razorpay_hand.check_payment_status(reference_id) for manual checks.

