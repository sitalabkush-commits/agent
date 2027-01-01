/// Compile-time environment config. Values are injected at build time via
/// --dart-define=ENV=dev|prod and fall back to the prod placeholders.
class Env {
  static const String env = String.fromEnvironment('ENV', defaultValue: 'prod');

  // Injected at build time. Replace these placeholders with your deployed
  // CloudFormation outputs (see README §3).
  static const String apiBase = String.fromEnvironment(
    'API_BASE',
    defaultValue: 'https://REPLACE.execute-api.ap-south-1.amazonaws.com/prod',
  );
  static const String region = String.fromEnvironment(
    'REGION',
    defaultValue: 'ap-south-1',
  );
  static const String userPoolId = String.fromEnvironment(
    'USER_POOL_ID',
    defaultValue: 'ap-south-1_REPLACE',
  );
  static const String userPoolClientId = String.fromEnvironment(
    'USER_POOL_CLIENT_ID',
    defaultValue: 'REPLACE',
  );
  static const String hostedUiDomain = String.fromEnvironment(
    'HOSTED_UI_DOMAIN',
    defaultValue: 'REPLACE.auth.ap-south-1.amazoncognito.com',
  );
  static const String oauthRedirect = 'myapp://callback';
}
