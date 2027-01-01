import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/colors.dart';
import '../../core/typography.dart';
import '../../data/api_client.dart';
import '../../data/local_store.dart';
import '../../data/repositories/account_repository.dart';
import 'plan_screen.dart';

class SettingsScreen extends StatefulWidget {
  final LocalStore store;
  final AccountRepository account;
  final ApiClient api;
  final String locale;
  final Function(String) onLocaleChanged;
  final Function(String) onThemeChanged;

  const SettingsScreen({
    super.key,
    required this.store,
    required this.account,
    required this.api,
    required this.locale,
    required this.onLocaleChanged,
    required this.onThemeChanged,
  });

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  late String _locale = widget.locale;
  String _theme = 'system';
  String _voice = 'phone';
  bool _proactive = true;


  @override
  void initState() {
    super.initState();
    _hydrate();
  }

  Future<void> _hydrate() async {
    final l = await widget.store.locale();
    final t = await widget.store.theme();
    final v = await widget.store.voiceEngine();
    final p = await widget.store.proactiveEnabled();
    if (!mounted) return;
    setState(() {
      _locale = l;
      _theme = t;
      _voice = v;
      _proactive = p;
    });
  }

  Future<void> _confirmDelete() async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: Text('Delete account?'),
        content: Text('This deletes your account, all chat history, memory, files and connected apps. It cannot be undone.'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: Text('Cancel'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: AppColors.of(context).danger),
            onPressed: () => Navigator.of(context).pop(true),
            child: Text('Delete'),
          ),
        ],
      ),
    );
    if (ok != true) return;
    try {
      await widget.account.deleteAccount();
      if (!mounted) return;
      Navigator.of(context).popUntil((r) => r.isFirst);
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Could not delete account.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final c = AppColors.of(context);
    return Scaffold(
      backgroundColor: c.background,
      appBar: AppBar(
        title: Text('Settings', style: AppText.h2(c.text)),
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          _section(c, 'Theme'),
          _choice(c, ['system', 'light', 'dark'], _theme, (v) async {
            setState(() => _theme = v);
            await widget.store.setTheme(v);
            widget.onThemeChanged(v);
          }, labels: {
            'system': 'System',
            'light': 'Light',
            'dark': 'Dark',
          }),

          _section(c, 'Voice engine'),
          _choice(c, ['phone', 'cloud'], _voice, (v) async {
            setState(() => _voice = v);
            await widget.store.setVoiceEngine(v);
          }, labels: {
            'phone': 'Phone (free)',
            'cloud': 'Cloud (Whisper + Google)',
          }),

          _section(c, 'Proactive mode'),
          SwitchListTile(
            title: Text(
              'Morning suggestions',
              style: AppText.bodyMedium(c.text),
            ),
            subtitle: Text(
              'The agent offers help on its own, never acts.',
              style: AppText.small(c.textMuted),
            ),
            value: _proactive,
            activeColor: c.accent,
            onChanged: (v) async {
              setState(() => _proactive = v);
              await widget.store.setProactiveEnabled(v);
            },
          ),

          _section(c, 'Plan'),
          ListTile(
            leading: Icon(Icons.workspace_premium_outlined, color: c.accent),
            title: Text('How it works and what it costs',
                style: AppText.bodyMedium(c.text)),
            trailing: Icon(Icons.chevron_right_rounded, color: c.textMuted),
            onTap: () => Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => PlanScreen(api: widget.api, locale: _locale)),
            ),
          ),

          _section(c, 'Danger zone'),
          ListTile(
            leading: Icon(Icons.delete_forever_rounded, color: c.danger),
            title: Text('Delete my account and data',
                style: AppText.bodyMedium(c.danger)),
            onTap: _confirmDelete,
          ),
        ],
      ),
    );
  }

  Widget _section(AppColors c, String label) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(4, 20, 4, 8),
      child: Text(label.toUpperCase(),
          style: AppText.small(c.textMuted).copyWith(letterSpacing: 1.1, fontWeight: FontWeight.w600)),
    );
  }

  Widget _choice(
    AppColors c,
    List<String> values,
    String current,
    void Function(String) onChanged, {
    required Map<String, String> labels,
  }) {
    return Wrap(
      spacing: 8,
      children: values.map((v) {
        final selected = v == current;
        return ChoiceChip(
          label: Text(labels[v] ?? v, style: AppText.small(selected ? c.onAccent : c.text)),
          selected: selected,
          selectedColor: c.accent,
          backgroundColor: c.surface,
          side: BorderSide(color: selected ? c.accent : c.border),
          onSelected: (_) => onChanged(v),
        );
      }).toList(),
    );
  }
}
