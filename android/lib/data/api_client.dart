import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../core/env.dart';

/// Thin API client. Attaches the Cognito access token as Bearer auth.
/// Maps server error payloads (AppError) into typed exceptions the UI can
/// localize using the message already provided by the server.
class ApiClient {
  final http.Client _http;
  String? _accessToken;
  String locale = 'en';

  ApiClient({http.Client? client}) : _http = client ?? http.Client();

  void setToken(String? token) => _accessToken = token;
  String? get token => _accessToken;

  Map<String, String> _headers({Map<String, String>? extra}) {
    final h = <String, String>{'Content-Type': 'application/json'};
    if (_accessToken != null) h['Authorization'] = 'Bearer $_accessToken';
    if (extra != null) h.addAll(extra);
    return h;
  }

  Uri _uri(String path, [Map<String, String>? qs]) {
    final base = Uri.parse(Env.apiBase);
    final segments = path.split('?');
    final uri = base.replace(
      path: '${base.path}${segments.first.startsWith('/') ? '' : '/'}${segments.first}',
    );
    if (segments.length > 1) {
      return Uri.parse('$uri?${segments[1]}');
    }
    return qs == null ? uri : uri.replace(queryParameters: qs);
  }

  Future<Map<String, dynamic>> get(String path) async {
    final resp = await _http.get(_uri(path), headers: _headers());
    return _handle(resp);
  }

  Future<Map<String, dynamic>> post(String path, {Map<String, dynamic>? body}) async {
    final resp = await _http.post(
      _uri(path),
      headers: _headers(),
      body: jsonEncode(body ?? {}),
    );
    return _handle(resp);
  }

  Future<Map<String, dynamic>> delete(String path) async {
    final resp = await _http.delete(_uri(path), headers: _headers());
    return _handle(resp);
  }

  Map<String, dynamic> _handle(http.Response resp) {
    Map<String, dynamic> data;
    try {
      data = resp.body.isEmpty ? {} : jsonDecode(resp.body) as Map<String, dynamic>;
    } catch (_) {
      data = {'error': 'bad_response', 'message': resp.body};
    }
    if (resp.statusCode >= 400) {
      throw ApiException(
        status: resp.statusCode,
        code: data['error']?.toString() ?? 'unknown',
        message: data['message']?.toString() ?? 'Something went wrong.',
        nextStep: data['next_step']?.toString() ?? '',
      );
    }
    return data;
  }
}

class ApiException implements Exception {
  final int status;
  final String code;
  final String message;
  final String nextStep;

  ApiException({
    required this.status,
    required this.code,
    required this.message,
    this.nextStep = '',
  });

  @override
  String toString() => 'ApiException($status, $code): $message';
}
