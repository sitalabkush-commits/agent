import 'package:go_router/go_router.dart';

import '../data/api_client.dart';
import '../data/cognito_service.dart';
import '../data/local_store.dart';
import '../data/repositories/account_repository.dart';
import '../data/repositories/chat_repository.dart';
import '../data/repositories/tools_repository.dart';
import '../data/repositories/usage_repository.dart';
import '../features/activity/activity_log_screen.dart';
import '../features/chat/chat_home_screen.dart';
import '../features/hands/hands_screen.dart';
import '../features/memory/memory_files_screen.dart';
import '../features/onboarding/disclaimer_screen.dart';
import '../features/onboarding/login_screen.dart';
import '../features/settings/settings_screen.dart';
import '../features/usage/usage_screen.dart';

/// App router. Owns the top-level dependency wiring so screens stay simple.
GoRouter buildRouter({
  required ApiClient api,
  required CognitoService cognito,
  required LocalStore store,
  required String Function() localeGetter,
  required void Function(String) onLocaleChanged,
  required void Function(String) onThemeChanged,
  required void Function() onSignedIn,
}) {
  final chat = ChatRepository(api);
  final tools = ToolsRepository(api);
  final usage = UsageRepository(api);
  final account = AccountRepository(api);

  return GoRouter(
    initialLocation: '/chat',
    redirect: (ctx, state) async {
      final signedIn = await cognito.isSignedIn();
      if (!signedIn && state.matchedLocation != '/login' && state.matchedLocation != '/disclaimer') {
        return '/disclaimer';
      }
      return null;
    },
    routes: [
      GoRoute(
        path: '/disclaimer',
        builder: (context, __) => DisclaimerScreen(
          onAccept: () => context.go('/login'),
          locale: localeGetter(),
        ),
      ),
      GoRoute(
        path: '/login',
        builder: (context, __) => LoginScreen(
          cognito: cognito,
          locale: localeGetter(),
          onSignedIn: () async {
            final token = await cognito.accessToken();
            api.setToken(token);
            if (context.mounted) context.go('/chat');
          },
        ),
      ),
      GoRoute(
        path: '/chat',
        builder: (_, __) => ChatHomeScreen(
          chat: chat,
          api: api,
          store: store,
          locale: localeGetter(),
        ),
      ),
      GoRoute(
        path: '/hands',
        builder: (_, __) => HandsScreen(repo: tools, locale: localeGetter()),
      ),
      GoRoute(
        path: '/memory',
        builder: (_, __) => MemoryFilesScreen(repo: tools, locale: localeGetter()),
      ),
      GoRoute(
        path: '/activity',
        builder: (_, __) => ActivityLogScreen(repo: tools, locale: localeGetter()),
      ),
      GoRoute(
        path: '/usage',
        builder: (_, __) => UsageScreen(repo: usage, locale: localeGetter()),
      ),
      GoRoute(
        path: '/settings',
        builder: (_, __) => SettingsScreen(
          store: store,
          account: account,
          api: api,
          locale: localeGetter(),
          onLocaleChanged: onLocaleChanged,
          onThemeChanged: onThemeChanged,
        ),
      ),
    ],
  );
}
