class PendingConfirmation {
  final String callId;
  final String tool;
  final Map<String, dynamic> args;
  final Map<String, dynamic> preview;

  PendingConfirmation({
    required this.callId,
    required this.tool,
    required this.args,
    required this.preview,
  });

  factory PendingConfirmation.fromJson(Map<String, dynamic> j) => PendingConfirmation(
        callId: j['call_id']?.toString() ?? '',
        tool: j['tool']?.toString() ?? '',
        args: Map<String, dynamic>.from(j['args'] ?? {}),
        preview: Map<String, dynamic>.from(j['preview'] ?? {}),
      );

  String previewFor(String locale) =>
      (preview[locale] ?? preview['en'] ?? '').toString();
}
