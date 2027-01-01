import 'package:flutter/material.dart';

import '../../core/colors.dart';
import '../../core/typography.dart';
import '../../data/repositories/tools_repository.dart';

class ActivityLogScreen extends StatefulWidget {
  final ToolsRepository repo;
  final String locale;

  const ActivityLogScreen({super.key, required this.repo, this.locale = 'en'});

  @override
  State<ActivityLogScreen> createState() => _ActivityLogScreenState();
}

class _ActivityLogScreenState extends State<ActivityLogScreen> {
  List<Map<String, dynamic>> _items = [];
  bool _loading = true;


  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final items = await widget.repo.listActivity();
      if (!mounted) return;
      setState(() {
        _items = items;
        _loading = false;
      });
    } catch (_) {
      if (mounted) setState(() => _loading = false);
    }
  }

  String _fmtTime(dynamic ts) {
    if (ts == null) return '';
    try {
      final d = DateTime.fromMillisecondsSinceEpoch((ts as num).toInt() * 1000);
      final now = DateTime.now();
      final diff = now.difference(d);
      if (diff.inMinutes < 1) return 'just now';
      if (diff.inHours < 1) return '${diff.inMinutes}m ago';
      if (diff.inDays < 1) return '${diff.inHours}h ago';
      return '${d.day}/${d.month} ${d.hour.toString().padLeft(2, '0')}:${d.minute.toString().padLeft(2, '0')}';
    } catch (_) {
      return '';
    }
  }

  @override
  Widget build(BuildContext context) {
    final c = AppColors.of(context);
    return Scaffold(
      backgroundColor: c.background,
      appBar: AppBar(
        title: Text('Activity', style: AppText.h2(c.text)),
        actions: [
          IconButton(
            icon: Icon(Icons.refresh_rounded, color: c.textMuted),
            onPressed: _load,
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _items.isEmpty
              ? Center(
                  child: Text(
                    'No activity yet.',
                    style: AppText.body(c.textMuted),
                  ),
                )
              : ListView.separated(
                  padding: const EdgeInsets.all(16),
                  itemCount: _items.length,
                  separatorBuilder: (_, __) => const SizedBox(height: 8),
                  itemBuilder: (_, i) {
                    final it = _items[i];
                    final status = it['status']?.toString() ?? '';
                    final color = status == 'ok'
                        ? c.success
                        : status == 'rejected'
                            ? c.warning
                            : c.danger;
                    return Container(
                      padding: const EdgeInsets.all(14),
                      decoration: BoxDecoration(
                        color: c.surface,
                        borderRadius: BorderRadius.circular(14),
                        border: Border.all(color: c.border),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Container(
                                width: 8, height: 8,
                                decoration: BoxDecoration(color: color, shape: BoxShape.circle),
                              ),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  it['tool']?.toString() ?? '',
                                  style: AppText.bodyMedium(c.text),
                                ),
                              ),
                              Text(_fmtTime(it['ts']), style: AppText.small(c.textMuted)),
                            ],
                          ),
                          if ((it['input_summary']?.toString() ?? '').isNotEmpty)
                            Padding(
                              padding: const EdgeInsets.only(top: 6),
                              child: Text(
                                it['input_summary']!.toString(),
                                maxLines: 2,
                                overflow: TextOverflow.ellipsis,
                                style: AppText.small(c.textMuted),
                              ),
                            ),
                          if ((it['result']?.toString() ?? '').isNotEmpty)
                            Padding(
                              padding: const EdgeInsets.only(top: 4),
                              child: Text(
                                it['result']!.toString(),
                                maxLines: 2,
                                overflow: TextOverflow.ellipsis,
                                style: AppText.small(c.text),
                              ),
                            ),
                        ],
                      ),
                    );
                  },
                ),
    );
  }
}
