import 'package:flutter/material.dart';

import '../../core/colors.dart';
import '../../core/typography.dart';
import '../../data/repositories/tools_repository.dart';

class MemoryFilesScreen extends StatefulWidget {
  final ToolsRepository repo;
  final String locale;

  const MemoryFilesScreen({super.key, required this.repo, this.locale = 'en'});

  @override
  State<MemoryFilesScreen> createState() => _MemoryFilesScreenState();
}

class _MemoryFilesScreenState extends State<MemoryFilesScreen>
    with SingleTickerProviderStateMixin {
  late final TabController _tabs = TabController(length: 2, vsync: this);
  List<Map<String, dynamic>> _memories = [];
  List<Map<String, dynamic>> _files = [];
  bool _loading = true;


  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _tabs.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final m = await widget.repo.listMemory();
      final f = await widget.repo.listFiles();
      if (!mounted) return;
      setState(() {
        _memories = m;
        _files = f;
        _loading = false;
      });
    } catch (_) {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _deleteMemory(String id) async {
    await widget.repo.deleteMemory(id);
    _load();
  }

  Future<void> _deleteFile(String docId) async {
    await widget.repo.deleteFile(docId);
    _load();
  }

  @override
  Widget build(BuildContext context) {
    final c = AppColors.of(context);
    return Scaffold(
      backgroundColor: c.background,
      appBar: AppBar(
        title: Text('Memory & files',
            style: AppText.h2(c.text)),
        bottom: TabBar(
          controller: _tabs,
          indicatorColor: c.accent,
          labelColor: c.text,
          unselectedLabelColor: c.textMuted,
          tabs: [
            Tab(text: 'Memory'),
            Tab(text: 'Files'),
          ],
        ),
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : TabBarView(
              controller: _tabs,
              children: [
                _list(c, _memories, (m) => _deleteMemory(m['memory_id'].toString()),
                    empty: 'Nothing remembered yet.',
                    title: (m) => m['text']?.toString() ?? ''),
                _list(c, _files, (f) => _deleteFile(f['doc_id'].toString()),
                    empty: 'No files uploaded yet.',
                    title: (f) => f['source_name']?.toString() ?? ''),
              ],
            ),
    );
  }

  Widget _list(
    AppColors c,
    List<Map<String, dynamic>> items,
    void Function(Map<String, dynamic>) onDelete, {
    required String empty,
    required String Function(Map<String, dynamic>) title,
  }) {
    if (items.isEmpty) {
      return Center(
        child: Text(empty, style: AppText.body(c.textMuted)),
      );
    }
    return ListView.separated(
      padding: const EdgeInsets.all(16),
      itemCount: items.length,
      separatorBuilder: (_, __) => const SizedBox(height: 8),
      itemBuilder: (_, i) {
        final item = items[i];
        return Container(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          decoration: BoxDecoration(
            color: c.surface,
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: c.border),
          ),
          child: Row(
            children: [
              Expanded(child: Text(title(item), style: AppText.body(c.text))),
              IconButton(
                icon: Icon(Icons.delete_outline_rounded, color: c.danger),
                onPressed: () => onDelete(item),
              ),
            ],
          ),
        );
      },
    );
  }
}
