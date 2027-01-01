/// "How it works and what it costs" screen.

///
/// Also the entry point for Subscribe / Restore purchase actions.
import 'package:flutter/material.dart';

import '../../core/colors.dart';
import '../../core/typography.dart';
import '../../data/api_client.dart';
import '../../services/billing_service.dart';
import '../../services/play_verification_helper.dart';

class PlanScreen extends StatefulWidget {
  final ApiClient api;
  final String locale;

  const PlanScreen({super.key, required this.api, this.locale = 'en'});

  @override
  State<PlanScreen> createState() => _PlanScreenState();
}

class _PlanScreenState extends State<PlanScreen> {
  Map<String, dynamic>? _status;
  bool _busy = false;
  String? _message;

  late final PlayVerificationHelper _verify;

  @override
  void initState() {
    super.initState();
    _verify = PlayVerificationHelper(widget.api);
    _load();
  }

  Future<void> _load() async {
    try {
      final s = await _verify.status();
      if (!mounted) return;
      setState(() => _status = s);
    } catch (_) {}
  }


  Future<void> _subscribe() async {
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      await BillingService.instance.init();
      final token = await BillingService.instance.buyMonthly();
      if (token == null) {
        setState(() {
          _busy = false;
          _message = 'Purchase cancelled.';
        });
        return;
      }
      await _verify.recordPurchase(
        productId: kSubscriptionProductId,
        purchaseToken: token,
      );
      await _load();
      if (!mounted) return;
      setState(() {
        _busy = false;
        _message = 'You are subscribed. Thank you!';
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _busy = false;
        _message = 'Purchase could not be completed. Please try again.';
      });
    }
  }

  Future<void> _restore() async {
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      await BillingService.instance.init();
      final tokens = await BillingService.instance.restore();
      for (final t in tokens) {
        await _verify.restore(
          productId: kSubscriptionProductId,
          purchaseToken: t,
        );
      }
      await _load();
      if (!mounted) return;
      setState(() {
        _busy = false;
        _message = tokens.isEmpty
            ? 'No past purchase found.'
            : 'Subscription restored.';
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _busy = false;
        _message = 'Restore failed. Try again later.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final c = AppColors.of(context);
    final status = _status?['status'] ?? 'unknown';
    final isActive = status == 'active' || status == 'trialing';
    final daysLeft = _status?['days_left'];

    return Scaffold(
      backgroundColor: c.background,
      appBar: AppBar(
        backgroundColor: c.background,
        foregroundColor: c.text,
        elevation: 0,
        title: Text(
          'Plan',
          style: AppText.h2(c.text),
        ),
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(20, 8, 20, 40),
        children: [
          _statusCard(c, status, isActive, daysLeft),
          const SizedBox(height: 20),
          _howItWorks(c),
          const SizedBox(height: 20),
          _priceCard(c),
          const SizedBox(height: 20),
          if (!isActive)
            FilledButton(
              onPressed: _busy ? null : _subscribe,
              style: FilledButton.styleFrom(
                backgroundColor: c.accent,
                foregroundColor: c.onAccent,
                minimumSize: const Size.fromHeight(52),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
              ),
              child: _busy
                  ? const SizedBox(
                      width: 22, height: 22,
                      child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                    )
                  : Text(
                      'Subscribe',
                      style: AppText.button(c.onAccent),
                    ),
            ),
          const SizedBox(height: 12),
          OutlinedButton(
            onPressed: _busy ? null : _restore,
            style: OutlinedButton.styleFrom(
              foregroundColor: c.accent,
              side: BorderSide(color: c.accent),
              minimumSize: const Size.fromHeight(48),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
            ),
            child: Text(
              'Restore purchase',
              style: AppText.button(c.accent),
            ),
          ),
          if (_message != null) ...[
            const SizedBox(height: 16),
            Text(
              _message!,
              textAlign: TextAlign.center,
              style: AppText.small(c.textMuted),
            ),
          ],
        ],
      ),
    );
  }

  Widget _statusCard(AppColors c, String status, bool isActive, dynamic daysLeft) {
    final label = {
      'trialing': 'Free trial',
      'active': 'Active',
      'cancelled': 'Cancelled (ends soon)',
      'past_due': 'Payment issue',
      'expired': 'Expired',
      'none': 'Not started',
    }[status] ?? status;

    final detail = (status == 'trialing' && daysLeft != null)
        ? '$daysLeft day(s) left'
        : null;

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: isActive ? c.accent.withOpacity(0.08) : c.surface,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(
          color: isActive ? c.accent.withOpacity(0.3) : c.border,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                isActive ? Icons.verified_rounded : Icons.lock_outline_rounded,
                color: isActive ? c.accent : c.textMuted,
              ),
              const SizedBox(width: 10),
              Text(label, style: AppText.h3(isActive ? c.accent : c.text)),
            ],
          ),
          if (detail != null) ...[
            const SizedBox(height: 6),
            Text(detail, style: AppText.bodyMedium(c.textMuted)),
          ],
        ],
      ),
    );
  }

  Widget _howItWorks(AppColors c) {
    final items = [
      (
        '7 days free',
        'Everything is unlocked for the first 7 days. No card needed.',
      ),
      (
        'Small monthly price',
        'One subscription. Every hand. Cancel anytime from Play Store.',
      ),
      (
        'Your own spend limit',
        'Set a monthly rupee limit in Settings → Limits. The agent warns at 80% and pauses at 100%.',
      ),
    ];

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: c.surface,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: c.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('How it works',
              style: AppText.h3(c.text)),
          const SizedBox(height: 14),
          for (final (title, body) in items) ...[
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  width: 6, height: 6,
                  margin: const EdgeInsets.only(top: 8, right: 12),
                  decoration: BoxDecoration(color: c.accent, shape: BoxShape.circle),
                ),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(title, style: AppText.bodyMedium(c.text).copyWith(fontWeight: FontWeight.w600)),
                      const SizedBox(height: 2),
                      Text(body, style: AppText.small(c.textMuted)),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
          ],
        ],
      ),
    );
  }

  Widget _priceCard(AppColors c) {
    // Kept in sync with config/subscription.json
    const price = '₹99';
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: c.surface,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: c.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Monthly price',
              style: AppText.bodyMedium(c.textMuted)),
          const SizedBox(height: 4),
          Row(
            crossAxisAlignment: CrossAxisAlignment.baseline,
            textBaseline: TextBaseline.alphabetic,
            children: [
              Text(price, style: AppText.h1(c.text)),
              const SizedBox(width: 6),
              Text('/ month', style: AppText.bodyMedium(c.textMuted)),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            'Billed through Google Play. Cancel anytime.',
            style: AppText.small(c.textMuted),
          ),
        ],
      ),
    );
  }
}
