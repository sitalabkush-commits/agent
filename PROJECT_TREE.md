multi-hand-agent/
├── README.md
├── PROJECT_TREE.md
├── .gitignore
├── .github/
│   └── workflows/
│       ├── backend-ci.yml
│       ├── backend-deploy.yml
│       └── android-release.yml
├── backend/
│   ├── template.yaml                     # AWS SAM template (API GW, Lambdas, DDB, S3, Cognito, EventBridge, Secrets)
│   ├── samconfig.toml
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── pytest.ini
│   ├── layers/
│   │   └── common/
│   │       ├── layer.yaml
│   │       └── python/
│   │           └── common/
│   │               ├── __init__.py
│   │               ├── config.py
│   │               ├── auth.py
│   │               ├── db.py
│   │               ├── secrets.py
│   │               ├── errors.py
│   │               ├── logging_utils.py
│   │               ├── rate_limit.py
│   │               ├── crypto.py
│   │               ├── money.py
│   │               ├── dates.py
│   │               ├── validation.py
│   │               └── schemas.py
│   ├── functions/
│   │   ├── agent/                        # Main tool-calling Lambda (single entry for chat + tool loop)
│   │   │   ├── app.py
│   │   │   ├── deepseek_client.py
│   │   │   ├── tool_router.py
│   │   │   ├── confirmation.py
│   │   │   ├── memory.py
│   │   │   ├── rag.py
│   │   │   ├── workflows.py
│   │   │   └── (usage.py → layers/common/python/)
│   │   ├── auth/                         # Cognito post-confirmation, token refresh helpers
│   │   │   └── app.py
│   │   ├── tools/                        # One handler per hand; all in one Lambda w/ router OR separate (we use router)
│   │   │   └── app.py
│   │   ├── scheduled/                    # EventBridge: proactive checks, reminders, follow-ups
│   │   │   └── app.py
│   │   ├── usage/                        # Usage & billing endpoints
│   │   │   └── app.py
│   │   ├── admin/                        # Owner-only server bill dashboard
│   │   │   └── app.py
│   │   ├── account/                      # Delete account + data
│   │   │   └── app.py
│   │   └── voice/                        # Whisper + Google Cloud TTS
│   │       └── app.py
│   ├── hands/                            # The "hands" — pure Python modules, unit-tested
│   │   ├── __init__.py
│   │   ├── calculator.py
│   │   ├── gst.py
│   │   ├── reports.py
│   │   ├── telegram_hand.py
│   │   ├── gmail_hand.py
│   │   ├── whatsapp_hand.py
│   │   ├── sms_hand.py
│   │   ├── sheets_hand.py
│   │   ├── drive_hand.py
│   │   ├── docs_hand.py
│   │   ├── notion_hand.py
│   │   ├── pdf_hand.py
│   │   ├── calendar_hand.py
│   │   ├── razorpay_hand.py
│   │   ├── upi_hand.py
│   │   ├── reminder_hand.py
│   │   ├── web_search_hand.py
│   │   ├── weather_hand.py
│   │   ├── price_hand.py
│   │   ├── translate_hand.py
│   │   └── ocr_hand.py
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_calculator.py
│   │   ├── test_gst.py
│   │   ├── test_reports.py
│   │   ├── test_money.py
│   │   ├── test_dates.py
│   │   ├── test_billing_limits.py
│   │   ├── test_usage.py
│   │   ├── test_tool_router.py
│   │   ├── test_confirmation.py
│   │   ├── test_agent_lambda.py         # Integration with mocked tools
│   │   ├── test_memory.py
│   │   └── test_rag.py
│   └── scripts/
│       ├── seed_admin.py
│       ├── create_secrets.sh
│       └── local_run.py
├── android/
│   ├── pubspec.yaml
│   ├── analysis_options.yaml
│   ├── lib/
│   │   ├── main.dart
│   │   ├── app.dart
│   │   ├── core/
│   │   │   ├── theme.dart
│   │   │   ├── colors.dart
│   │   │   ├── typography.dart
│   │   │   ├── router.dart
│   │   │   ├── env.dart
│   │   │   └── animations.dart
│   │   ├── data/
│   │   │   ├── api_client.dart
│   │   │   ├── auth_service.dart
│   │   │   ├── cognito_service.dart
│   │   │   ├── local_store.dart
│   │   │   ├── models/
│   │   │   │   ├── message.dart
│   │   │   │   ├── tool.dart
│   │   │   │   ├── confirmation.dart
│   │   │   │   ├── memory_item.dart
│   │   │   │   ├── usage.dart
│   │   │   │   └── activity.dart
│   │   │   └── repositories/
│   │   │       ├── chat_repository.dart
│   │   │       ├── tools_repository.dart
│   │   │       ├── usage_repository.dart
│   │   │       └── account_repository.dart
│   │   ├── features/
│   │   │   ├── onboarding/
│   │   │   │   ├── disclaimer_screen.dart
│   │   │   │   └── login_screen.dart
│   │   │   ├── chat/
│   │   │   │   ├── chat_home_screen.dart
│   │   │   │   ├── confirmation_sheet.dart
│   │   │   │   ├── workflow_progress.dart
│   │   │   │   └── message_bubble.dart
│   │   │   ├── hands/
│   │   │   │   └── hands_screen.dart
│   │   │   ├── memory/
│   │   │   │   └── memory_files_screen.dart
│   │   │   ├── activity/
│   │   │   │   └── activity_log_screen.dart
│   │   │   ├── usage/
│   │   │   │   └── usage_screen.dart
│   │   │   ├── settings/
│   │   │   │   └── settings_screen.dart
│   │   │   └── admin/
│   │   │       └── admin_screen.dart
│   │   ├── services/
│   │   │   ├── voice_service.dart
│   │   │   ├── ocr_service.dart
│   │   │   ├── billing_service.dart
│   │   │   └── notification_service.dart
│   │   └── l10n/
│   │       └── en.json
│   ├── android/
│   │   ├── app/
│   │   │   ├── build.gradle
│   │   │   └── src/main/
│   │   │       ├── AndroidManifest.xml
│   │   │       └── res/values/strings.xml
│   │   └── build.gradle
│   └── test/
│       ├── widget_test.dart
│       └── unit/
│           └── usage_formatter_test.dart
├── docs/
│   ├── ARCHITECTURE.md
│   ├── SETUP.md
│   ├── SECRETS.md
│   ├── GOOGLE_OAUTH.md
│   ├── RAZORPAY.md
│   ├── WHATSAPP.md
│   ├── TELEGRAM.md
│   ├── PLAY_STORE_CHECKLIST.md
│   └── PRIVACY_POLICY.md
└── config/
    ├── subscription.json
    └── pricing.json
