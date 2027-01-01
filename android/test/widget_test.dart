import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:multi_hand_agent/core/colors.dart';
import 'package:multi_hand_agent/core/theme.dart';
import 'package:multi_hand_agent/features/onboarding/disclaimer_screen.dart';
import 'package:multi_hand_agent/features/onboarding/login_screen.dart';
import 'package:multi_hand_agent/data/cognito_service.dart';

Widget _wrap(Widget child, {ThemeData? theme}) {
  return MaterialApp(
    theme: theme ?? AppTheme.light(),
    home: child,
  );
}

void main() {
  testWidgets('disclaimer requires checkbox before continue', (tester) async {
    var accepted = false;
    await tester.pumpWidget(_wrap(DisclaimerScreen(
      onAccept: () => accepted = true,
      locale: 'en',
    )));

    // Continue button is disabled initially
    final btn = tester.widget<FilledButton>(find.byType(FilledButton));
    expect(btn.onPressed, isNull);

    // Tick the checkbox
    await tester.tap(find.byType(Checkbox));
    await tester.pump();

    final btn2 = tester.widget<FilledButton>(find.byType(FilledButton));
    expect(btn2.onPressed, isNotNull);

    await tester.tap(find.byType(FilledButton));
    await tester.pump();
    expect(accepted, isTrue);
  });

  testWidgets('login screen shows email and password fields', (tester) async {
    final cognito = CognitoService();
    await tester.pumpWidget(_wrap(LoginScreen(
      cognito: cognito,
      onSignedIn: () {},
      locale: 'en',
    )));

    expect(find.byType(TextField), findsNWidgets(2));
    expect(find.text('Sign in'), findsOneWidget);
    expect(find.text('Continue with Google'), findsOneWidget);
  });

  testWidgets('light and dark themes expose the accent color', (tester) async {
    await tester.pumpWidget(_wrap(
      Builder(builder: (context) {
        final c = AppColors.of(context);
        return Text(c.accent.toString());
      }),
      theme: AppTheme.light(),
    ));
    expect(find.textContaining('Color'), findsOneWidget);

    await tester.pumpWidget(_wrap(
      Builder(builder: (context) {
        final c = AppColors.of(context);
        return Text(c.accent.toString());
      }),
      theme: AppTheme.dark(),
    ));
    expect(find.textContaining('Color'), findsOneWidget);
  });
}
