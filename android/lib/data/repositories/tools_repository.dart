import '../api_client.dart';

class ToolsRepository {
  final ApiClient _api;
  ToolsRepository(this._api);

  Future<List<HandSetting>> listHands() async {
    final res = await _api.get('/tools/settings');
    final hands = (res['hands'] as List? ?? [])
        .whereType<Map<String, dynamic>>()
        .map(HandSetting.fromJson)
        .toList();
    return hands;
  }

  Future<void> toggleHand(String hand, bool enabled) async {
    await _api.post('/tools/settings', body: {'hand': hand, 'enabled': enabled});
  }

  Future<void> connectGoogle({required String code, required String redirectUri}) async {
    await _api.post('/tools/connect/google', body: {
      'code': code,
      'redirect_uri': redirectUri,
    });
  }

  Future<void> connectProvider(String provider, {Map<String, dynamic>? body}) async {
    await _api.post('/tools/connect/$provider', body: body ?? {});
  }

  Future<void> disconnect(String provider) async {
    await _api.delete('/tools/connect/$provider');
  }

  Future<List<Map<String, dynamic>>> listMemory() async {
    final res = await _api.get('/tools/memory');
    return (res['items'] as List? ?? []).whereType<Map<String, dynamic>>().toList();
  }

  Future<void> deleteMemory(String memoryId) async {
    await _api.delete('/tools/memory/$memoryId');
  }

  Future<List<Map<String, dynamic>>> listFiles() async {
    final res = await _api.get('/tools/files');
    return (res['files'] as List? ?? []).whereType<Map<String, dynamic>>().toList();
  }

  Future<void> deleteFile(String docId) async {
    await _api.delete('/tools/files/$docId');
  }

  Future<Map<String, dynamic>> presignUpload(String name, String contentType) async {
    return await _api.post('/tools/files/upload-url', body: {
      'name': name,
      'content_type': contentType,
    });
  }

  Future<void> ingest(String s3Key, String name) async {
    await _api.post('/tools/files/ingest', body: {
      's3_key': s3Key,
      'name': name,
    });
  }

  Future<List<Map<String, dynamic>>> listActivity() async {
    final res = await _api.get('/tools/activity');
    return (res['items'] as List? ?? []).whereType<Map<String, dynamic>>().toList();
  }
}

class HandSetting {
  final String hand;
  final bool enabled;
  final bool connected;

  HandSetting({required this.hand, required this.enabled, required this.connected});

  factory HandSetting.fromJson(Map<String, dynamic> j) => HandSetting(
        hand: j['hand']?.toString() ?? '',
        enabled: j['enabled'] == true,
        connected: j['connected'] == true,
      );
}
