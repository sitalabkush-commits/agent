import 'package:flutter/material.dart';

import '../../core/colors.dart';
import '../../core/typography.dart';
import '../../data/models/message.dart';

class MessageBubble extends StatelessWidget {
  final ChatMessage message;

  const MessageBubble({super.key, required this.message});

  @override
  Widget build(BuildContext context) {
    final c = AppColors.of(context);
    final isUser = message.isUser;
    final bg = isUser ? c.accent : c.surface;
    final fg = isUser ? c.onAccent : c.text;
    final align = isUser ? CrossAxisAlignment.end : CrossAxisAlignment.start;

    return Column(
      crossAxisAlignment: align,
      children: [
        if (message.source != null && message.source != 'chat')
          Padding(
            padding: const EdgeInsets.only(bottom: 4, left: 4, right: 4),
            child: Text(
              _sourceLabel(message.source!),
              style: AppText.small(c.textMuted),
            ),
          ),
        Container(
          constraints: BoxConstraints(
            maxWidth: MediaQuery.of(context).size.width * 0.82,
          ),
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          decoration: BoxDecoration(
            color: bg,
            borderRadius: BorderRadius.only(
              topLeft: const Radius.circular(18),
              topRight: const Radius.circular(18),
              bottomLeft: Radius.circular(isUser ? 18 : 4),
              bottomRight: Radius.circular(isUser ? 4 : 18),
            ),
            border: isUser ? null : Border.all(color: c.border),
          ),
          child: Text(message.content, style: AppText.body(fg)),
        ),
      ],
    );
  }

  String _sourceLabel(String s) {
    switch (s) {
      case 'telegram':
        return 'Telegram';
      case 'whatsapp':
        return 'WhatsApp';
      case 'proactive':
        return 'Proactive';
      case 'razorpay':
        return 'Razorpay';
      case 'reminder':
        return 'Reminder';
      default:
        return s;
    }
  }
}
