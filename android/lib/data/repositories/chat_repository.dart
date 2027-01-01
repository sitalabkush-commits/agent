import '../api_client.dart';
import '../models/confirmation.dart';
import '../models/message.dart';

class ChatRepository {
  final ApiClient _api;
  ChatRepository(this._api);

  Future<ChatTurnResult> send({
    required String message,
    required String locale,
  }) async {
    final res = await _api.post('/agent', body: {
      'message': message,
      'locale': locale,
    });
    return ChatTurnResult.fromJson(res);
  }

  Future<ChatTurnResult> confirm({
    required String callId,
    required String decision,
    required String locale,
  }) async {
    final res = await _api.post('/agent', body: {
      'confirmed_call_id': callId,
      'decision': decision,
      'locale': locale,
    });
    return ChatTurnResult.fromJson(res);
  }
}

class ChatTurnResult {
  final String type;                 // 'message' | 'confirmation' | 'error'
  final String? content;
  final String? callId;
  final String? tool;
  final Map<String, dynamic>? args;
  final Map<String, dynamic>? preview;
  final String? error;
  final Map<String, dynamic>? limit;

  ChatTurnResult({
    required this.type,
    this.content,
    this.callId,
    this.tool,
    this.args,
    this.preview,
    this.error,
    this.limit,
  });

  factory ChatTurnResult.fromJson(Map<String, dynamic> j) {
    return ChatTurnResult(
      type: j['type']?.toString() ?? 'message',
      content: j['content']?.toString(),
      callId: j['call_id']?.toString(),
      tool: j['tool']?.toString(),
      args: j['args'] is Map ? Map<String, dynamic>.from(j['args']) : null,
      preview: j['preview'] is Map ? Map<String, dynamic>.from(j['preview']) : null,
      error: j['error']?.toString(),
      limit: j['limit'] is Map ? Map<String, dynamic>.from(j['limit']) : null,
    );
  }

  String previewFor(String locale) {
    if (preview == null) return '';
    return (preview![locale] ?? preview!['en'] ?? '').toString();
  }
}
