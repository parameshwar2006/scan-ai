import 'package:flutter_tts/flutter_tts.dart';
import '../models/scan_result.dart';

class TtsService {
  final FlutterTts _tts = FlutterTts();

  Future<void> speakResult(ScanResult scan, String languageCode) async {
    final localeMap = {
      'en': 'en-US',
      'kn': 'kn-IN',
      'hi': 'hi-IN',
      'ta': 'ta-IN',
      'te': 'te-IN',
    };
    await _tts.setLanguage(localeMap[languageCode] ?? 'en-US');
    await _tts.setSpeechRate(0.48);

    final text =
        'Plant: ${scan.plantName}. Health status: ${scan.healthLabel}. '
        'Condition: ${scan.diseaseName}. Confidence: ${scan.confidencePercentage} percent. '
        '${scan.treatmentRecommendations.isNotEmpty ? "Recommended action: ${scan.treatmentRecommendations.first}. " : ""}'
        'Warning: Camera analysis cannot confirm food safety.';
    await _tts.speak(text);
  }

  Future<void> stop() async => _tts.stop();
}
