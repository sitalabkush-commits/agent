import 'dart:io';

import 'package:google_mlkit_text_recognition/google_mlkit_text_recognition.dart';
import 'package:image_picker/image_picker.dart';

/// On-device OCR via ML Kit. The app never scans the phone's storage on its own
/// — the user taps the camera button or picks a file explicitly.
///
/// If ML Kit fails or returns an empty string, the caller can upload the image
/// to S3 and call the server-side OCR hand (Amazon Textract) as a fallback.
class OcrService {
  final ImagePicker _picker = ImagePicker();
  final TextRecognizer _recogniser = TextRecognizer(script: TextRecognitionScript.latin);

  Future<String?> pickAndRecognise() async {
    final source = await _askSource();
    if (source == null) return null;
    final file = await _picker.pickImage(
      source: source,
      imageQuality: 85,
      maxWidth: 2400,
    );
    if (file == null) return null;
    return await _recognise(File(file.path));
  }

  Future<ImageSource?> _askSource() async {
    // The caller usually wants to show a small sheet. We use a simple default:
    // camera. For file picking, the caller can call `pickFileAndRecognise`.
    return ImageSource.camera;
  }

  Future<String?> pickFileAndRecognise() async {
    final file = await _picker.pickImage(source: ImageSource.gallery, imageQuality: 85);
    if (file == null) return null;
    return await _recognise(File(file.path));
  }

  Future<String?> _recognise(File file) async {
    try {
      final input = InputImage.fromFile(file);
      final result = await _recogniser.processImage(input);
      final text = result.text.trim();
      return text.isEmpty ? null : text;
    } catch (_) {
      return null;
    }
  }

  Future<void> dispose() async {
    await _recogniser.close();
  }
}
