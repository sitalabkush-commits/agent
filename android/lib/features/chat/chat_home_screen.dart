import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/animations.dart';
import '../../core/colors.dart';
import '../../core/typography.dart';
import '../../data/api_client.dart';
import '../../data/local_store.dart';
import '../../data/models/confirmation.dart';
import '../../data/models/message.dart';
import '../../data/repositories/chat_repository.dart';
import '../../services/ocr_service.dart';
import '../../services/voice_service.dart';
import 'confirmation_sheet.dart';
import 'message_bubble.dart';

class ChatHomeScreen extends StatefulWidget {
  final ChatRepository chat;
  final ApiClient api;
  final LocalStore store;
  final String locale;

  const ChatHomeScreen({
    super.key,
    required this.chat,
    required this.api,
    required this.store,
    this.locale = 'en',
  });

  @override
  State<ChatHomeScreen> createState() => _ChatHomeScreenState();
}

class _ChatHomeScreenState extends State<ChatHomeScreen> {
  final _input = TextEditingController();
  final _scroll = ScrollController();
  final List<ChatMessage> _messages = [];
  bool _busy = false;
  bool _listening = false;

  late final VoiceService _voice;
  late final OcrService _ocr;

  @override
  void initState() {
    super.initState();
    _voice = VoiceService(widget.api);
    _ocr = OcrService();
    _greet();
  }

  @override
  void dispose() {
    _voice.dispose();
    _ocr.dispose();
    _input.dispose();
    _scroll.dispose();
    super.dispose();
  }

  void _greet() {
    _messages.add(ChatMessage(
      role: 'assistant',
      content: 'Hi! Ask me to do something, or tap the mic to talk.',
    ));
  }


  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_scroll.hasClients) return;
      _scroll.animateTo(
        _scroll.position.maxScrollExtent,
        duration: const Duration(milliseconds: 250),
        curve: Curves.easeOut,
      );
    });
  }

  Future<void> _send(String text) async {
    if (text.trim().isEmpty || _busy) return;
    setState(() {
      _messages.add(ChatMessage(role: 'user', content: text));
      _busy = true;
      _input.clear();
    });
    _scrollToBottom();

    try {
      final res = await widget.chat.send(message: text, locale: widget.locale);
      await _handleResult(res);
    } catch (e) {
      _addAssistantError(e);
    } finally {
      if (mounted) setState(() => _busy = false);
      _scrollToBottom();
    }
  }

  Future<void> _handleResult(dynamic res) async {
    if (res.type == 'confirmation') {
      final pending = PendingConfirmation(
        callId: res.callId ?? '',
        tool: res.tool ?? '',
        args: res.args ?? {},
        preview: res.preview ?? {},
      );
      final accepted = await ConfirmationSheet.show(
        context: context,
        confirmation: pending,
        locale: widget.locale,
      );
      if (accepted == null) return;
      final dec = accepted ? 'yes' : 'no';
      try {
        final follow = await widget.chat.confirm(
          callId: pending.callId,
          decision: dec,
          locale: widget.locale,
        );
        if (follow.content != null) {
          _messages.add(ChatMessage(role: 'assistant', content: follow.content!));
        }
      } catch (e) {
        _addAssistantError(e);
      }
    } else if (res.type == 'error') {
      _messages.add(ChatMessage(
        role: 'assistant',
        content: res.error ?? 'Something went wrong.',
      ));
    } else if (res.content != null) {
      _messages.add(ChatMessage(role: 'assistant', content: res.content!));
    }
  }

  void _addAssistantError(Object e) {
    final msg = e is ApiException ? e.message : e.toString();
    _messages.add(ChatMessage(role: 'assistant', content: msg));
  }

  Future<void> _toggleMic() async {
    if (_listening) {
      await _voice.stop();
      return;
    }
    if (_busy) return;
    final engine = await widget.store.voiceEngine();
    if (!mounted) return;
    setState(() => _listening = true);
    String? text;
    try {
      text = await _voice.listen(locale: widget.locale, engine: engine);
    } catch (e) {
      if (mounted) setState(() => _addAssistantError(e is StateError ? e.message : e));
    }
    if (!mounted) return;
    setState(() => _listening = false);
    if (text == null) return;
    final before = _messages.length;
    await _send(text);
    // Read the reply aloud when the question was asked by voice.
    if (!mounted || _messages.length <= before) return;
    final reply = _messages.last;
    if (reply.role == 'assistant') {
      await _voice.speak(reply.content, locale: widget.locale, engine: engine);
    }
  }

  Future<void> _pickAndOcr() async {
    if (_busy) return;
    final text = await _ocr.pickAndRecognise();
    if (text == null || text.trim().isEmpty) return;
    // Always read the interpreted result back before saving.
    if (!mounted) return;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: Text('I read this'),
        content: SingleChildScrollView(
          child: Text(text, style: AppText.body(AppColors.of(context).text)),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: Text('Use this'),
          ),
        ],
      ),
    );
    if (confirmed == true) {
      await _send('I scanned a bill. Here is what it says:\n' + text);
    }
  }

  @override
  Widget build(BuildContext context) {
    final c = AppColors.of(context);
    return Scaffold(
      backgroundColor: c.background,
      appBar: AppBar(
        title: Text('Multi-Hand Agent', style: AppText.h3(c.text)),
        actions: [
          IconButton(
            icon: Icon(Icons.settings_outlined, color: c.textMuted),
            onPressed: () => context.read<Function>()('settings'),
          ),
        ],
      ),
      body: Column(
        children: [
          Expanded(
            child: ListView.separated(
              controller: _scroll,
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
              itemCount: _messages.length + (_busy ? 1 : 0),
              separatorBuilder: (_, __) => const SizedBox(height: 10),
              itemBuilder: (_, i) {
                if (i >= _messages.length) {
                  return Align(
                    alignment: Alignment.centerLeft,
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                      decoration: BoxDecoration(
                        color: c.surface,
                        borderRadius: BorderRadius.circular(18),
                        border: Border.all(color: c.border),
                      ),
                      child: ThinkingDots(color: c.textMuted),
                    ),
                  );
                }
                return FadeSlide(child: MessageBubble(message: _messages[i]));
              },
            ),
          ),
          SafeArea(
            top: false,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(12, 4, 12, 8),
              child: Row(
                children: [
                  IconButton(
                    onPressed: _pickAndOcr,
                    icon: Icon(Icons.camera_alt_outlined, color: c.accent),
                  ),
                  IconButton(
                    onPressed: _toggleMic,
                    icon: Icon(
                      _listening ? Icons.stop_circle_rounded : Icons.mic_none_rounded,
                      color: _listening ? c.danger : c.accent,
                    ),
                  ),
                  Expanded(
                    child: TextField(
                      controller: _input,
                      onSubmitted: _send,
                      minLines: 1,
                      maxLines: 4,
                      decoration: InputDecoration(
                        hintText: 'Ask me anything…',
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton(
                    onPressed: _busy ? null : () => _send(_input.text),
                    icon: Icon(Icons.arrow_upward_rounded, color: c.accent),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
