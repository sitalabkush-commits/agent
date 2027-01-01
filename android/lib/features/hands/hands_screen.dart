import 'package:flutter/material.dart';

import '../../core/colors.dart';
import '../../core/typography.dart';
import '../../data/repositories/tools_repository.dart';

class HandsScreen extends StatefulWidget {
  final ToolsRepository repo;
  final String locale;

  const HandsScreen({super.key, required this.repo, this.locale = 'en'});

  @override
  State<HandsScreen> createState() => _HandsScreenState();
}

class _HandsScreenState extends State<HandsScreen> {
  List<HandSetting> _hands = [];
  bool _loading = true;


  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final hands = await widget.repo.listHands();
      if (!mounted) return;
      setState(() {
        _hands = hands;
        _loading = false;
      });
    } catch (_) {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _toggle(HandSetting hand) async {
    final next = !hand.enabled;
    setState(() {
      _hands = _hands.map((h) => h.hand == hand.hand
          ? HandSetting(hand: h.hand, enabled: next, connected: h.connected)
          : h).toList();
    });
    try {
      await widget.repo.toggleHand(hand.hand, next);
    } catch (_) {
      // Roll back on failure
      await _load();
    }
  }

  String _label(String hand) {
    const labels = {
      'calculator': 'Calculator',
      'gmail': 'Gmail',
      'sheets': 'Google Sheets',
      'drive': 'Google Drive',
      'docs': 'Google Docs',
      'calendar': 'Google Calendar',
      'telegram': 'Telegram',
      'whatsapp': 'WhatsApp',
      'sms': 'SMS',
      'notion': 'Notion',
      'pdf': 'PDF maker',
      'razorpay': 'Razorpay',
      'upi': 'UPI',
      'reminders': 'Reminders',
      'web_search': 'Web search',
      'weather': 'Weather',
      'prices': 'Prices',
      'translate': 'Translate',
      'ocr': 'OCR',
    };
    return labels[hand] ?? hand;
  }

  @override
  Widget build(BuildContext context) {
    final c = AppColors.of(context);
    return Scaffold(
      backgroundColor: c.background,
      appBar: AppBar(
        title: Text('Hands', style: AppText.h2(c.text)),
        actions: [
          IconButton(
            icon: Icon(Icons.refresh_rounded, color: c.textMuted),
            onPressed: _load,
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView.separated(
              padding: const EdgeInsets.all(16),
              itemCount: _hands.length,
              separatorBuilder: (_, __) => const SizedBox(height: 8),
              itemBuilder: (_, i) {
                final h = _hands[i];
                return Container(
                  padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                  decoration: BoxDecoration(
                    color: c.surface,
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(color: c.border),
                  ),
                  child: Row(
                    children: [
                      Container(
                        width: 10, height: 10,
                        decoration: BoxDecoration(
                          color: h.connected ? c.success : c.textMuted,
                          shape: BoxShape.circle,
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(_label(h.hand), style: AppText.bodyMedium(c.text)),
                      ),
                      Switch(
                        value: h.enabled,
                        activeColor: c.accent,
                        onChanged: h.hand == 'calculator' ? null : (_) => _toggle(h),
                      ),
                    ],
                  ),
                );
              },
            ),
    );
  }
}
