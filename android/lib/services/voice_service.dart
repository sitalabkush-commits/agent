import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:audioplayers/audioplayers.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:path_provider/path_provider.dart';
import 'package:record/record.dart';
import 'package:speech_to_text/speech_to_text.dart' as stt;

import '../data/api_client.dart';

/// Voice service with two engines:
///   - phone: on-device SpeechRecognizer + TTS (free, default)
///   - cloud: Whisper (STT) + Google Cloud TTS, through the voice Lambda
///
/// Cloud cost is logged server-side on every call.
class VoiceService {
  VoiceService(this._api);

  static const _maxRecording = Duration(seconds: 30);

  final ApiClient _api;
  final stt.SpeechToText _stt = stt.SpeechToText();
  final FlutterTts _tts = FlutterTts();
  final AudioRecorder _recorder = AudioRecorder();
  final AudioPlayer _player = AudioPlayer();
  bool _sttReady = false;
  Completer<void>? _stopRecording;

  Future<bool> _initPhoneStt() async {
    try {
      if (!_sttReady) _sttReady = await _stt.initialize();
    } catch (_) {
      // No on-device recogniser on this platform; use the cloud engine.
    }
    return _sttReady;
  }

  /// Returns the recognised text, or null if nothing was heard.
  /// Throws [ApiException] if the cloud call fails, and [StateError] if the
  /// microphone cannot be used.
  Future<String?> listen({String locale = 'en', String engine = 'phone'}) async {
    await _silence();
    if (engine != 'cloud' && await _initPhoneStt()) return _listenPhone();
    return _listenCloud(locale);
  }

  Future<String?> _listenPhone() async {
    await _stt.listen(
      localeId: 'en-IN',
      partialResults: false,
      listenFor: _maxRecording,
      pauseFor: const Duration(seconds: 3),
    );
    for (var i = 0; i < 120; i++) {
      await Future.delayed(const Duration(milliseconds: 250));
      if (!_stt.isListening) break;
    }
    final last = _stt.lastRecognizedWords.trim();
    return last.isEmpty ? null : last;
  }

  /// Records until [stop] is called or 30 seconds pass, then transcribes.
  Future<String?> _listenCloud(String locale) async {
    if (!await _recorder.hasPermission()) {
      throw StateError('Microphone is not available.');
    }
    final dir = await getTemporaryDirectory();
    final path = '${dir.path}/voice.wav';
    final stopped = _stopRecording = Completer<void>();
    await _recorder.start(
      const RecordConfig(
        encoder: AudioEncoder.wav,
        sampleRate: 16000,
        numChannels: 1,
      ),
      path: path,
    );
    await stopped.future.timeout(_maxRecording, onTimeout: () {});
    _stopRecording = null;
    await _recorder.stop();

    final file = File(path);
    final bytes = await file.readAsBytes();
    await file.delete();
    final res = await _api.post('/voice/transcribe', body: {
      'audio_base64': base64Encode(bytes),
      'content_type': 'audio/wav',
      'locale': locale,
    });
    final text = (res['text'] as String? ?? '').trim();
    return text.isEmpty ? null : text;
  }

  Future<void> stop() async {
    final recording = _stopRecording;
    if (recording != null && !recording.isCompleted) recording.complete();
    if (_stt.isListening) await _stt.stop();
  }

  /// Speaks [text]. Falls back to the phone voice if the cloud voice fails.
  Future<void> speak(String text, {String locale = 'en', String engine = 'phone'}) async {
    await _silence();
    if (engine == 'cloud') {
      try {
        final res = await _api.post('/voice/speak', body: {'text': text, 'locale': locale});
        await _player.play(BytesSource(
          base64Decode(res['audio_base64'] as String),
          mimeType: res['content_type'] as String?,
        ));
        return;
      } catch (_) {
        // Use the phone voice below.
      }
    }
    await _tts.setLanguage('en-IN');
    await _tts.setSpeechRate(0.45);
    await _tts.speak(text);
  }

  Future<void> _silence() async {
    await _player.stop();
    await _tts.stop();
  }

  Future<void> dispose() async {
    await stop();
    await _silence();
    await _player.dispose();
    await _recorder.dispose();
  }
}
