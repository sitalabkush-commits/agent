import 'package:flutter/material.dart';

import '../../core/colors.dart';
import '../../core/typography.dart';
import '../../data/cognito_service.dart';

class LoginScreen extends StatefulWidget {
  final CognitoService cognito;
  final VoidCallback onSignedIn;
  final String locale;

  const LoginScreen({
    super.key,
    required this.cognito,
    required this.onSignedIn,
    this.locale = 'en',
  });

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _email = TextEditingController();
  final _password = TextEditingController();
  bool _busy = false;
  String? _error;
  bool _signUpMode = false;


  Future<void> _submit() async {
    if (_email.text.trim().isEmpty || _password.text.isEmpty) {
      setState(() => _error = 'Please enter email and password.');
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      if (_signUpMode) {
        await widget.cognito.signUp(_email.text.trim(), _password.text);
        if (!mounted) return;
        setState(() {
          _busy = false;
          _signUpMode = false;
          _error = 'Check your email for the confirmation code, then sign in.';
        });
        return;
      }
      await widget.cognito.signIn(_email.text.trim(), _password.text);
      widget.onSignedIn();
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _busy = false;
        _error = e.toString().split('\n').first;
      });
    }
  }

  Future<void> _google() async {
    setState(() => _busy = true);
    await widget.cognito.signInWithGoogle();
    // The callback handler in main.dart navigates once the code is stored.
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final c = AppColors.of(context);
    return Scaffold(
      backgroundColor: c.background,
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Icon(Icons.auto_awesome_rounded, size: 48, color: c.accent),
                const SizedBox(height: 12),
                Text('Multi-Hand Agent', textAlign: TextAlign.center, style: AppText.h1(c.text)),
                const SizedBox(height: 4),
                Text(
                  'One brain, many hands.',
                  textAlign: TextAlign.center,
                  style: AppText.body(c.textMuted),
                ),
                const SizedBox(height: 32),
                TextField(
                  controller: _email,
                  keyboardType: TextInputType.emailAddress,
                  decoration: InputDecoration(
                    hintText: 'Email',
                    prefixIcon: Icon(Icons.mail_outline_rounded, color: c.textMuted),
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: _password,
                  obscureText: true,
                  decoration: InputDecoration(
                    hintText: 'Password',
                    prefixIcon: Icon(Icons.lock_outline_rounded, color: c.textMuted),
                  ),
                ),
                const SizedBox(height: 20),
                FilledButton(
                  onPressed: _busy ? null : _submit,
                  child: _busy
                      ? const SizedBox(width: 22, height: 22,
                          child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                      : Text(_signUpMode
                          ? 'Sign up'
                          : 'Sign in'),
                ),
                const SizedBox(height: 12),
                TextButton(
                  onPressed: _busy ? null : () => setState(() => _signUpMode = !_signUpMode),
                  child: Text(_signUpMode
                      ? 'I already have an account'
                      : 'Create an account'),
                ),
                const SizedBox(height: 16),
                Row(
                  children: [
                    Expanded(child: Divider(color: c.border)),
                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 12),
                      child: Text('or', style: AppText.small(c.textMuted)),
                    ),
                    Expanded(child: Divider(color: c.border)),
                  ],
                ),
                const SizedBox(height: 16),
                OutlinedButton.icon(
                  onPressed: _busy ? null : _google,
                  icon: const Icon(Icons.g_mobiledata_rounded, size: 28),
                  label: Text('Continue with Google'),
                ),
                if (_error != null) ...[
                  const SizedBox(height: 16),
                  Text(
                    _error!,
                    textAlign: TextAlign.center,
                    style: AppText.small(c.danger),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}
