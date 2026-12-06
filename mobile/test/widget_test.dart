import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:image/image.dart' as img;
import 'package:leafscan_ai/core/l10n/app_localizations.dart';
import 'package:leafscan_ai/services/tflite_service.dart';

void main() {
  test('AppLocalizations supports English, Kannada, Hindi, Tamil, and Telugu', () {
    for (final code in ['en', 'kn', 'hi', 'ta', 'te']) {
      final l10n = AppLocalizations(Locale(code));
      expect(l10n.t('app_name').isNotEmpty, isTrue);
      expect(l10n.t('edibility_warning').isNotEmpty, isTrue);
    }
  });

  test('TfliteService quality check rejects dark/non-leaf image', () {
    final service = TfliteService();
    final dark = img.Image(width: 160, height: 160);
    img.fill(dark, color: img.ColorRgb8(5, 5, 5));
    final q = service.evaluateImageQuality(dark);
    expect(q.isDark, isTrue);
    expect(q.isLeafDetected, isFalse);
    expect(q.passed, isFalse);
  });
}
