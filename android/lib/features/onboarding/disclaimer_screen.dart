import 'package:flutter/material.dart';

import '../../core/colors.dart';
import '../../core/typography.dart';

/// First-run disclaimer. The user must tap "I understand" to continue.
class DisclaimerScreen extends StatefulWidget {
  final VoidCallback onAccept;
  final String locale;

  const DisclaimerScreen({super.key, required this.onAccept, this.locale = 'en'});

  @override
  State<DisclaimerScreen> createState() => _DisclaimerScreenState();
}

class _DisclaimerScreenState extends State<DisclaimerScreen> {
  bool _checked = false;


  @override
  Widget build(BuildContext context) {
    final c = AppColors.of(context);
    return Scaffold(
      backgroundColor: c.background,
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(24, 32, 24, 24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(Icons.auto_awesome_rounded, size: 44, color: c.accent),
              const SizedBox(height: 20),
              Text(
                'Before you start',
                style: AppText.h1(c.text),
              ),
              const SizedBox(height: 12),
              Text(
                'Multi-Hand Agent is a helpful assistant, but it can make mistakes. It can read, draft and send things on your behalf — you stay responsible for what it does.',
                style: AppText.body(c.textMuted),
              ),
              const SizedBox(height: 20),
              _bullet(c, 'Risky actions always ask for your Yes first.'),
              _bullet(c, 'You can switch any hand off at any time.'),
              _bullet(c, 'All your data stays private to your account.'),
              const Spacer(),
              InkWell(
                onTap: () => setState(() => _checked = !_checked),
                borderRadius: BorderRadius.circular(12),
                child: Padding(
                  padding: const EdgeInsets.symmetric(vertical: 8),
                  child: Row(
                    children: [
                      Checkbox(
                        value: _checked,
                        onChanged: (v) => setState(() => _checked = v ?? false),
                        activeColor: c.accent,
                      ),
                      Expanded(
                        child: Text(
                          'I understand and accept.',
                          style: AppText.body(c.text),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 12),
              FilledButton(
                onPressed: _checked ? widget.onAccept : null,
                child: Text('Continue'),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _bullet(AppColors c, String text) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 6, height: 6,
            margin: const EdgeInsets.only(top: 8, right: 12),
            decoration: BoxDecoration(color: c.accent, shape: BoxShape.circle),
          ),
          Expanded(child: Text(text, style: AppText.body(c.text))),
        ],
      ),
    );
  }
}
