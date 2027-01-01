# Handoff — Multi-Hand Agent (২০২৭-০১-০১)

## প্রজেক্ট
- `backend/`: AWS SAM, Python Lambda। `android/`: Flutter অ্যাপ। DeepSeek + অনেক tool।

## এই দফায় যা হয়েছে
- Cloud voice: Transcribe/Polly বাদ। STT = Whisper (`whisper-large-v3-turbo`, Groq), TTS = Google Cloud (`en-IN-Neural2-A`)।
- অ্যাপে cloud রেকর্ডিং ও প্লেব্যাক, ভয়েসে প্রশ্ন করলে উত্তর পড়ে শোনায়।
- বাগ ঠিক: secret লোড, DynamoDB float ও `tool_costs`, `usage.py` layer-এ সরানো, অ্যাপ চালুর সময় `_router` crash, Cognito sign-up কল।
- নতুন workflow: `.github/workflows/build-apps.yml` (APK ও Windows EXE)।

## চালু করা
1. Secrets Manager: `multi-hand-agent/deepseek`, `stt`, `google-tts` (বাকি hand-এর জন্য README দেখুন)।
2. `cd backend && sam build --use-container && sam deploy --guided`
3. GitHub repo-র root-এ এই ফোল্ডারের ভেতরের সবকিছু push করুন (`.github` সহ)।
4. Settings > Secrets and variables > Actions > Variables: `API_BASE`, `USER_POOL_ID`, `USER_POOL_CLIENT_ID`, `HOSTED_UI_DOMAIN`।
5. Actions > build-apps > Run workflow। শেষে artifact `apk` ও `windows-exe` নামান।

## যাচাই
- হয়েছে: voice Lambda নকল AWS/Groq/Google দিয়ে চালানো, YAML পার্স।
- হয়নি: পুরো pytest, Flutter compile, workflow চালানো, আসল API কল।

## বাকি ও ঝুঁকি
- প্রথম build-এ compile error আসতে পারে। log দেখে ঠিক করতে হবে।
- APK debug key-তে সই করা, শুধু পরীক্ষার জন্য; Play Store-এ দেওয়া যাবে না।
- পুরোনো `android-release.yml` এখন চলবে না বলে ধরে নিন (Gradle ফাইল অসম্পূর্ণ)।
- EXE-তে OCR, Play Billing ও notification কাজ করবে না; ফোনের STT না থাকলে cloud ব্যবহার হবে।
- Google sign-in অসম্পূর্ণ (callback থেকে token নেওয়া হয় না)। email/password ব্যবহার করুন।
- `tools` Lambda `agent/` থেকে `rag`, `memory` import করে; deploy-এর পর ব্যর্থ হতে পারে।
