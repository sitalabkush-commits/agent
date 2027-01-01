import 'package:flutter/material.dart';

import '../../core/colors.dart';
import '../../core/typography.dart';
import '../../data/models/usage.dart';
import '../../data/repositories/usage_repository.dart';

class UsageScreen extends StatefulWidget {
  final UsageRepository repo;
  final String locale;

  const UsageScreen({super.key, required this.repo, this.locale = 'en'});

  @override
  State<UsageScreen> createState() => _UsageScreenState();
}

class _UsageScreenState extends State<UsageScreen> {
  UsageSummary? _summary;
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final s = await widget.repo.fetch(locale: widget.locale);
      if (!mounted) return;
      setState(() {
        _summary = s;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = _humanError(e);
        _loading = false;
      });
    }
  }

  String _humanError(Object e) {
    final s = e.toString();
    if (s.contains('limit_reached')) {
      return 'You reached your monthly limit. Raise it in Settings → Limits.';
    }
    return 'Could not load usage. Pull down to try again.';
  }


  @override
  Widget build(BuildContext context) {
    final c = AppColors.of(context);
    return Scaffold(
      backgroundColor: c.background,
      appBar: AppBar(
        backgroundColor: c.background,
        foregroundColor: c.text,
        elevation: 0,
        title: Text(
          'Usage & bill',
          style: AppText.h2(c.text),
        ),
        actions: [
          IconButton(
            icon: Icon(Icons.refresh_rounded, color: c.textMuted),
            onPressed: _load,
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        color: c.accent,
        child: _loading
            ? const Center(child: CircularProgressIndicator())
            : _error != null
                ? _ErrorView(message: _error!, onRetry: _load, colors: c)
                : _Content(
                    summary: _summary!,
                    locale: widget.locale,
                    colors: c,
                  ),
      ),
    );
  }
}

class _Content extends StatelessWidget {
  final UsageSummary summary;
  final String locale;
  final AppColors colors;

  const _Content({
    required this.summary,
    required this.locale,
    required this.colors,
  });

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.fromLTRB(20, 8, 20, 40),
      children: [
        _LimitCard(summary: summary, colors: colors),
        const SizedBox(height: 20),
        _WindowCard(
          title: 'Today',
          window: summary.today,
          colors: colors,
          locale: locale,
        ),
        const SizedBox(height: 12),
        _WindowCard(
          title: 'This week',
          window: summary.week,
          colors: colors,
          locale: locale,
        ),
        const SizedBox(height: 12),
        _WindowCard(
          title: 'This month',
          window: summary.month,
          colors: colors,
          locale: locale,
        ),
        const SizedBox(height: 24),
        _ExplainCard(colors: colors),
      ],
    );
  }
}

class _LimitCard extends StatelessWidget {
  final UsageSummary summary;
  final AppColors colors;

  const _LimitCard({required this.summary, required this.colors});

  @override
  Widget build(BuildContext context) {
    final pct = summary.monthPercent.clamp(0, 100).toDouble();
    final warning = summary.nearLimit;
    final atLimit = summary.atLimit;

    final barColor = atLimit
        ? colors.danger
        : warning
            ? colors.warning
            : colors.accent;

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(
          color: atLimit
              ? colors.danger.withOpacity(0.4)
              : warning
                  ? colors.warning.withOpacity(0.4)
                  : colors.border,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  'Monthly limit',
                  style: AppText.bodyMedium(colors.textMuted),
                ),
              ),
              Text(
                '₹${summary.month.costInr.toStringAsFixed(2)} / ₹${summary.limitInr.toStringAsFixed(0)}',
                style: AppText.bodyMedium(colors.text),
              ),
            ],
          ),
          const SizedBox(height: 12),
          ClipRRect(
            borderRadius: BorderRadius.circular(8),
            child: LinearProgressIndicator(
              value: pct / 100,
              minHeight: 8,
              backgroundColor: colors.border,
              valueColor: AlwaysStoppedAnimation(barColor),
            ),
          ),
          const SizedBox(height: 8),
          Text(
            '${pct.toStringAsFixed(0)}%',
            style: AppText.small(colors.textMuted),
          ),
          if (warning)
            Padding(
              padding: const EdgeInsets.only(top: 12),
              child: Text(
                'You are close to your limit. Raise it in Settings → Limits.',
                style: AppText.small(colors.warning),
              ),
            ),
          if (atLimit)
            Padding(
              padding: const EdgeInsets.only(top: 12),
              child: Text(
                'Limit reached. The agent will pause until next month or you raise the limit.',
                style: AppText.small(colors.danger),
              ),
            ),
        ],
      ),
    );
  }
}

class _WindowCard extends StatelessWidget {
  final String title;
  final UsageWindow window;
  final AppColors colors;
  final String locale;

  const _WindowCard({
    required this.title,
    required this.window,
    required this.colors,
    required this.locale,
  });


  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: colors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: AppText.h3(colors.text)),
          const SizedBox(height: 14),
          _row('Cost', '₹${window.costInr.toStringAsFixed(2)}'),
          _row(
            'Tokens in',
            window.inputTokens.toLocaleString(locale),
          ),
          _row(
            'Tokens out',
            window.outputTokens.toLocaleString(locale),
          ),
          _row(
            'Model calls',
            window.calls.toString(),
          ),
          _row(
            'Actions',
            window.actions.toString(),
          ),
        ],
      ),
    );
  }

  Widget _row(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: AppText.bodyMedium(colors.textMuted)),
          Text(value, style: AppText.bodyMedium(colors.text)),
        ],
      ),
    );
  }
}

class _ExplainCard extends StatelessWidget {
  final AppColors colors;

  const _ExplainCard({required this.colors});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: colors.surfaceAlt,
        borderRadius: BorderRadius.circular(14),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'How the cost is worked out',
            style: AppText.bodyMedium(colors.text).copyWith(fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 8),
          Text(
            'Each DeepSeek call logs input and output tokens, and the rupee cost is computed by code from our published rates. Cloud voice minutes are logged the same way. No hidden charges.',
            style: AppText.small(colors.textMuted),
          ),
        ],
      ),
    );
  }
}

class _ErrorView extends StatelessWidget {
  final String message;
  final VoidCallback onRetry;
  final AppColors colors;

  const _ErrorView({required this.message, required this.onRetry, required this.colors});

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(Icons.cloud_off_rounded, size: 48, color: colors.textMuted),
            const SizedBox(height: 16),
            Text(message, textAlign: TextAlign.center, style: AppText.bodyMedium(colors.text)),
            const SizedBox(height: 16),
            TextButton(onPressed: onRetry, child: const Text('Retry')),
          ],
        ),
      ),
    );
  }
}

extension _NumberFormat on int {
  String toLocaleString(String locale) {
    // Simple Indian grouping for readability
    final s = toString();
    if (s.length <= 3) return s;
    final last3 = s.substring(s.length - 3);
    final rest = s.substring(0, s.length - 3);
    final groups = <String>[];
    var i = rest.length;
    while (i > 0) {
      final start = (i - 2) < 0 ? 0 : i - 2;
      groups.insert(0, rest.substring(start, i));
      i = start;
    }
    return '${groups.join(',')},$last3';
  }
}
