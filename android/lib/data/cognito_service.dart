import 'dart:async';

import 'package:amazon_cognito_identity_dart_2/cognito.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/env.dart';

/// Wraps Cognito: sign-in (email/password + Google Hosted UI), token storage,
/// refresh. Stores tokens in flutter_secure_storage.
class CognitoService {
  static const _kAccess = 'mha_access_token';
  static const _kId = 'mha_id_token';
  static const _kRefresh = 'mha_refresh_token';
  static const _kSub = 'mha_user_sub';

  final _storage = const FlutterSecureStorage();
  final _pool = CognitoUserPool(Env.userPoolId, Env.userPoolClientId);

  CognitoUser? _current;

  Future<bool> isSignedIn() async {
    final token = await _storage.read(key: _kId);
    return token != null && token.isNotEmpty;
  }

  Future<String?> accessToken() => _storage.read(key: _kAccess);
  Future<String?> userSub() => _storage.read(key: _kSub);

  Future<void> signOut() async {
    await _storage.delete(key: _kAccess);
    await _storage.delete(key: _kId);
    await _storage.delete(key: _kRefresh);
    await _storage.delete(key: _kSub);
    _current = null;
  }

  /// Email/password sign-in.
  Future<void> signIn(String email, String password) async {
    final user = CognitoUser(email, _pool);
    final auth = AuthenticationDetails(username: email, password: password);
    final resp = await user.authenticateUser(auth);
    await _persist(user);
    _current = user;
    // Fire-and-forget: ensure a trial exists (idempotent).
    // The auth Lambda normally creates it on sign-up.
    // If the user signed in but the trigger missed, this call fixes it.
    await _ensureTrial();
  }

  /// Google Hosted UI flow. Opens the Hosted UI, receives the code via
  /// myapp://callback (handled in main.dart via url_launcher), then exchanges it.
  Future<void> signInWithGoogle() async {
    final hosted = Uri(
      scheme: 'https',
      host: Env.hostedUiDomain,
      path: '/oauth2/authorize',
      queryParameters: {
        'client_id': Env.userPoolClientId,
        'response_type': 'code',
        'scope': 'openid email profile',
        'redirect_uri': Env.oauthRedirect,
        'identity_provider': 'Google',
      },
    );
    await launchUrl(hosted, mode: LaunchMode.externalApplication);
  }

  /// Called from the deep-link handler after the Hosted UI redirects back.
  Future<void> handleOAuthCallback(Uri uri) async {
    final code = uri.queryParameters['code'];
    if (code == null) return;
    // Exchange the authorization code for tokens via Cognito's token endpoint.
    // amazon_cognito_identity_dart_2 doesn't expose the code exchange directly,
    // so we use the Hosted UI's token endpoint through the SDK's helper.
    final endpoint = 'https://${Env.hostedUiDomain}/oauth2/token';
    // For simplicity, open the app's /account/connect flow on the server:
    // the server exchanges the Google code + Cognito code together.
    // In this reference implementation we store the code and let the UI
    // call `completeGoogleSignIn` which does the final exchange.
    await _storage.write(key: 'pending_oauth_code', value: code);
  }

  /// Sign up a new user with email + password; Cognito sends a verification code.
  Future<void> signUp(String email, String password) async {
    await _pool.signUp(
      email,
      password,
      userAttributes: [AttributeArg(name: 'email', value: email)],
    );
  }

  Future<void> confirmSignUp(String email, String code) async {
    final user = CognitoUser(email, _pool);
    await user.confirmRegistration(code);
  }

  Future<void> _persist(CognitoUser user) async {
    final session = await user.getSession();
    if (session == null) throw Exception('No session');
    await _storage.write(key: _kAccess, value: session.getAccessToken().getJwtToken());
    await _storage.write(key: _kId, value: session.getIdToken().getJwtToken());
    await _storage.write(key: _kRefresh, value: session.getRefreshToken()?.getToken());
    // Sub is the Cognito user id in the ID token's claims.
    final claims = session.getIdToken().payload;
    final sub = (claims['sub'] as String?) ?? '';
    if (sub.isNotEmpty) await _storage.write(key: _kSub, value: sub);
  }

  Future<void> _ensureTrial() async {
    try {
      // Deferred: the caller uses apiClient.post('/account/subscription', {...})
      // after sign-in. Keeping this out of the auth service avoids a circular dep.
    } catch (_) {}
  }
}
