import 'package:flutter/material.dart';

import '../../core/colors.dart';
import '../../core/typography.dart';
import '../../data/models/confirmation.dart';

/// A clear preview of any risky action, with Yes / No.
class ConfirmationSheet extends StatelessWidget {
  final PendingConfirmation confirmation;
  final String locale;
  final void Function(bool accepted) onDecision;

  const ConfirmationSheet({
    super.key,
    required this.confirmation,
    required this.locale,
    required this.onDecision,
  });

  static Future<bool?> show({
    required BuildContext context,
    required PendingConfirmation confirmation,
    required String locale,
  }) {
    return showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (_) => _Sheet(
        confirmation: confirmation,
        locale: locale,
      ),
    );
  }


  @override
  Widget build(BuildContext context) {
    final c = AppColors.of(context);
    return Container(
      padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
      decoration: BoxDecoration(
        color: c.surface,
        borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
      ),
      child: SafeArea(
        top: false,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Center(
              child: Container(
                width: 40, height: 4,
                margin: const EdgeInsets.only(bottom: 16),
                decoration: BoxDecoration(
                  color: c.border,
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
            ),
            Text(
              'Please confirm',
              style: AppText.h2(c.text),
            ),
            const SizedBox(height: 12),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: c.surfaceAlt,
                borderRadius: BorderRadius.circular(14),
              ),
              child: Text(
                confirmation.previewFor(locale),
                style: AppText.body(c.text),
              ),
            ),
            const SizedBox(height: 20),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton(
                    onPressed: () => Navigator.of(context).pop(false),
                    style: OutlinedButton.styleFrom(
                      foregroundColor: c.text,
                      side: BorderSide(color: c.border),
                      minimumSize: const Size.fromHeight(52),
                    ),
                    child: Text('No'),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: FilledButton(
                    onPressed: () => Navigator.of(context).pop(true),
                    child: Text('Yes'),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _Sheet extends StatelessWidget {
  final PendingConfirmation confirmation;
  final String locale;

  const _Sheet({required this.confirmation, required this.locale});

  @override
  Widget build(BuildContext context) {
    return ConfirmationSheet(confirmation: confirmation, locale: locale, onDecision: (_) {});
  }
}
