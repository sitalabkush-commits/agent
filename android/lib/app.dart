import 'package:flutter/material.dart';

import 'core/colors.dart';
import 'core/router.dart';
import 'core/theme.dart';
import 'data/api_client.dart';
import 'data/cognito_service.dart';
import 'data/local_store.dart';

/// Root widget. Owns the top-level state: locale, theme, sign-in status.
class MultiHandAgentApp extends StatefulWidget {
  final ApiClient api;
  final CognitoService cognito;
  final LocalStore store;

  const MultiHandAgentApp({
    super.key,
    required this.api,
    required this.cognito,
    required this.store,
  });

  @override
  State<MultiHandAgentApp> createState() => _MultiHandAgentAppState();
}

class _MultiHandAgentAppState extends State<MultiHandAgentApp> {
  String _locale = 'en';
  String _theme = 'system';
  dynamic _router;

  @override
  void initState() {
    super.initState();
    _hydrate();
  }

  Future<void> _hydrate() async {
    final l = await widget.store.locale();
    final t = await widget.store.theme();
    if (!mounted) return;
    setState(() {
      _locale = l;
      _theme = t;
    });
    widget.api.locale = l;
    final token = await widget.cognito.accessToken();
    if (token != null) widget.api.setToken(token);
    _router = buildRouter(
      api: widget.api,
      cognito: widget.cognito,
      store: widget.store,
      localeGetter: () => _locale,
      onLocaleChanged: (v) => setState(() => _locale = v),
      onThemeChanged: (v) => setState(() => _theme = v),
      onSignedIn: () async {
        final t = await widget.cognito.accessToken();
        widget.api.setToken(t);
      },
    );
    setState(() {});
  }

  ThemeMode get _mode => switch (_theme) {
        'light' => ThemeMode.light,
        'dark' => ThemeMode.dark,
        _ => ThemeMode.system,
      };

  @override
  Widget build(BuildContext context) {
    if (_router == null) {
      return MaterialApp(
        theme: AppTheme.light(),
        darkTheme: AppTheme.dark(),
        home: const Scaffold(body: Center(child: CircularProgressIndicator())),
      );
    }
    return MaterialApp.router(
      title: 'Multi-Hand Agent',
      theme: AppTheme.light(),
      darkTheme: AppTheme.dark(),
      themeMode: _mode,
      routerConfig: _router,
      debugShowCheckedModeBanner: false,
    );
  }
}

/// Helper used by screens that need theme colours outside of a BuildContext
/// extension (e.g. inside services).
extension AppColorsContext on BuildContext {
  AppColors get colors => AppColors.of(this);
}
