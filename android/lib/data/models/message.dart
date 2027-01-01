class ChatMessage {
  final String role;          // 'user' | 'assistant'
  final String content;
  final DateTime ts;
  final String? source;       // 'telegram' | 'whatsapp' | 'proactive' | 'razorpay' | null
  final bool pending;         // a pending confirmation marker

  ChatMessage({
    required this.role,
    required this.content,
    DateTime? ts,
    this.source,
    this.pending = false,
  }) : ts = ts ?? DateTime.now();

  bool get isUser => role == 'user';
}
