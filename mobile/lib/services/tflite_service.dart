import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;

import 'package:flutter/services.dart';
import 'package:image/image.dart' as img;
import 'package:tflite_flutter/tflite_flutter.dart';

import '../core/constants/botanical_data.dart';
import '../models/scan_result.dart';

class OfflineQualityCheck {
  final bool isBlurry;
  final bool isDark;
  final bool isOverexposed;
  final bool isLeafDetected;
  final double leafRatio;
  final String guidanceKey;

  const OfflineQualityCheck({
    required this.isBlurry,
    required this.isDark,
    required this.isOverexposed,
    required this.isLeafDetected,
    required this.leafRatio,
    required this.guidanceKey,
  });

  bool get passed => !isBlurry && !isDark && !isOverexposed && isLeafDetected;
}

class TfliteService {
  Interpreter? _interpreter;
  Map<int, String> _labels = {};
  double _temperature = 1.0;

  bool get isReady => _interpreter != null && _labels.isNotEmpty;

  Future<void> loadModel() async {
    try {
      _interpreter = await Interpreter.fromAsset('assets/ml/leafscan_model.tflite');
      final labelsRaw = await rootBundle.loadString('assets/ml/labels.json');
      final decoded = jsonDecode(labelsRaw) as Map<String, dynamic>;
      _labels = decoded.map((k, v) => MapEntry(int.parse(k), v.toString()));

      try {
        final calRaw = await rootBundle.loadString('assets/ml/calibration.json');
        final cal = jsonDecode(calRaw) as Map<String, dynamic>;
        _temperature = (cal['temperature'] ?? 1.0).toDouble();
      } catch (_) {
        _temperature = 1.0;
      }
    } catch (_) {
      // Trained TFLite model not yet bundled in assets/ml/.
      // Never fall back to fake predictions; isReady remains false.
      _interpreter = null;
      _labels = {};
    }
  }

  OfflineQualityCheck evaluateImageQuality(img.Image decoded) {
    final resized = img.copyResize(decoded, width: 160, height: 160);
    int leafPixels = 0;
    double lumaSum = 0;
    double edgeEnergy = 0;
    final total = resized.width * resized.height;

    for (int y = 1; y < resized.height - 1; y++) {
      for (int x = 1; x < resized.width - 1; x++) {
        final p = resized.getPixel(x, y);
        final r = p.r.toDouble();
        final g = p.g.toDouble();
        final b = p.b.toDouble();
        final luma = 0.299 * r + 0.587 * g + 0.114 * b;
        lumaSum += luma;

        // Green or yellow-brown foliage heuristic
        if ((g > r * 1.05 && g > b * 1.08 && g > 40) ||
            (g > 60 && r > 60 && b < g * 0.75)) {
          leafPixels++;
        }

        final pRight = resized.getPixel(x + 1, y);
        final pDown = resized.getPixel(x, y + 1);
        final lRight = 0.299 * pRight.r + 0.587 * pRight.g + 0.114 * pRight.b;
        final lDown = 0.299 * pDown.r + 0.587 * pDown.g + 0.114 * pDown.b;
        edgeEnergy += (luma - lRight).abs() + (luma - lDown).abs();
      }
    }

    final meanLuma = lumaSum / total;
    final meanEdge = edgeEnergy / total;
    final leafRatio = leafPixels / total;

    final isBlurry = meanEdge < 7.5;
    final isDark = meanLuma < 38.0;
    final isOverexposed = meanLuma > 235.0;
    final isLeafDetected = leafRatio >= 0.08;

    String guidance = 'leaf_detected';
    if (!isLeafDetected) {
      guidance = 'pos_leaf';
    } else if (isBlurry) {
      guidance = 'pos_leaf';
    } else if (isDark) {
      guidance = 'improve_light';
    } else if (leafRatio < 0.15) {
      guidance = 'move_closer';
    }

    return OfflineQualityCheck(
      isBlurry: isBlurry,
      isDark: isDark,
      isOverexposed: isOverexposed,
      isLeafDetected: isLeafDetected,
      leafRatio: leafRatio,
      guidanceKey: guidance,
    );
  }

  Future<ScanResult> predictOffline(
    String imagePath, {
    double confidenceThreshold = 0.65,
  }) async {
    if (!isReady) {
      throw StateError(
        'Offline TFLite model (assets/ml/leafscan_model.tflite) is not bundled. '
        'Train and sync the model or connect to the LeafScan AI backend.',
      );
    }

    final bytes = await File(imagePath).readAsBytes();
    final decoded = img.decodeImage(bytes);
    if (decoded == null) {
      throw FormatException('Unable to decode image file.');
    }

    final quality = evaluateImageQuality(decoded);
    final timestamp = DateTime.now().toUtc().toIso8601String();
    if (!quality.passed) {
      return _unknownScan(
        imagePath: imagePath,
        confidence: 0.0,
        reason: quality.isBlurry
            ? 'Image is blurry. Hold steady and capture again.'
            : quality.isDark
                ? 'Lighting is too dark. Enable flashlight or move to brighter light.'
                : 'No recognizable leaf detected inside the frame.',
        timestamp: timestamp,
      );
    }

    final resized = img.copyResize(decoded, width: 224, height: 224);
    final input = List.generate(
      1,
      (_) => List.generate(
        224,
        (y) => List.generate(224, (x) {
          final p = resized.getPixel(x, y);
          return [p.r.toDouble(), p.g.toDouble(), p.b.toDouble()];
        }),
      ),
    );

    final numClasses = _labels.length;
    final output = List.generate(1, (_) => List.filled(numClasses, 0.0));
    _interpreter!.run(input, output);

    final rawProbs = output[0];
    // Apply temperature scaling if logits/probs calibrated
    final probs = _applyTemperature(rawProbs, _temperature);
    int topIdx = 0;
    double topProb = probs[0];
    for (int i = 1; i < probs.length; i++) {
      if (probs[i] > topProb) {
        topProb = probs[i];
        topIdx = i;
      }
    }

    if (topProb < confidenceThreshold || !_labels.containsKey(topIdx)) {
      return _unknownScan(
        imagePath: imagePath,
        confidence: topProb,
        reason: 'Low AI prediction confidence (${(topProb * 100).round()}%).',
        timestamp: timestamp,
      );
    }

    final rawLabel = _labels[topIdx]!;
    final parsed = _parseLabel(rawLabel);
    final plant = BotanicalData.findPlant(parsed.$1);
    final disease = BotanicalData.diseases[parsed.$2] ?? BotanicalData.diseases['leaf_spot']!;

    final isHealthy = parsed.$2 == 'healthy';
    final status = isHealthy
        ? 'GREEN'
        : (parsed.$2 == 'nutrient_deficiency' || parsed.$2 == 'pest_damage' || topProb < 0.80)
            ? 'ORANGE'
            : 'RED';

    return ScanResult(
      id: DateTime.now().microsecondsSinceEpoch.toString(),
      plantName: plant?.plantName ?? parsed.$1,
      scientificName: plant?.scientificName ?? 'Unknown species',
      diseaseName: disease.diseaseName,
      healthStatus: status,
      healthLabel: status == 'GREEN'
          ? 'Healthy'
          : status == 'ORANGE'
              ? 'Possible Disease'
              : 'Unhealthy',
      confidenceScore: topProb,
      confidencePercentage: (topProb * 100).round(),
      severity: null,
      severitySupported: false,
      predictionType: status == 'ORANGE' ? 'suspected_visual_symptom' : 'confirmed_model_class',
      visibleSymptoms: disease.visibleSymptoms,
      possibleCauses: disease.possibleCauses,
      treatmentRecommendations: disease.treatmentRecommendations,
      preventionMethods: disease.preventionMethods,
      environmentalFactors: disease.environmentalFactors,
      edibilityInfo: EdibilityInfo(
        category: plant?.edibilityCategory ?? 'Edibility unknown',
        visibleDamageDetected: !isHealthy,
        furtherInspectionRequired: true,
        consumptionSuitability: plant != null
            ? 'Cannot be confirmed from an image. ${plant.edibilityNotes}'
            : 'Cannot be confirmed from an image.',
        safetyWarning:
            'Camera-based analysis cannot confirm food safety, pesticide residues, toxins, or microbial contamination.',
      ),
      modelLimitations:
          'Offline TFLite screening only. Consult an agricultural expert for definitive diagnosis.',
      imagePath: imagePath,
      scanTimestamp: timestamp,
      synced: false,
    );
  }

  List<double> _applyTemperature(List<double> probs, double temp) {
    if ((temp - 1.0).abs() < 1e-3) return probs;
    final scaled = probs.map((p) => math.pow(math.max(p, 1e-9), 1.0 / temp).toDouble()).toList();
    final sum = scaled.fold<double>(0.0, (a, b) => a + b);
    return scaled.map((v) => v / (sum > 0 ? sum : 1.0)).toList();
  }

  (String, String) _parseLabel(String raw) {
    final parts = raw.split('___');
    final plant = parts[0].toLowerCase().replaceAll(' ', '_');
    final diseaseRaw = (parts.length > 1 ? parts[1] : 'healthy').toLowerCase();
    String dKey = 'leaf_spot';
    if (diseaseRaw.contains('healthy')) {
      dKey = 'healthy';
    } else if (diseaseRaw.contains('early_blight')) {
      dKey = 'early_blight';
    } else if (diseaseRaw.contains('late_blight')) {
      dKey = 'late_blight';
    } else if (diseaseRaw.contains('bacterial_spot')) {
      dKey = 'bacterial_spot';
    } else if (diseaseRaw.contains('powdery_mildew')) {
      dKey = 'powdery_mildew';
    } else if (diseaseRaw.contains('rust')) {
      dKey = 'leaf_rust';
    } else if (diseaseRaw.contains('mosaic')) {
      dKey = 'mosaic_virus';
    } else if (diseaseRaw.contains('yellow_leaf_curl')) {
      dKey = 'yellow_leaf_curl';
    }
    return (plant, dKey);
  }

  ScanResult _unknownScan({
    required String imagePath,
    required double confidence,
    required String reason,
    required String timestamp,
  }) {
    return ScanResult(
      id: DateTime.now().microsecondsSinceEpoch.toString(),
      plantName: 'Unknown',
      scientificName: 'Not identified',
      diseaseName: 'Unknown / Insufficient Information',
      healthStatus: 'GREY',
      healthLabel: 'Unknown',
      confidenceScore: confidence,
      confidencePercentage: (confidence * 100).round(),
      severity: null,
      severitySupported: false,
      predictionType: 'unknown',
      visibleSymptoms: [reason],
      possibleCauses: ['Unsupported species, poor image quality, or low confidence.'],
      treatmentRecommendations: ['Capture a clear, well-lit close-up of a single leaf.'],
      preventionMethods: ['Ensure the plant is in the supported species list.'],
      environmentalFactors: ['Capture conditions prevented reliable screening.'],
      edibilityInfo: const EdibilityInfo(
        category: 'Edibility unknown',
        visibleDamageDetected: false,
        furtherInspectionRequired: true,
        consumptionSuitability: 'Cannot be confirmed — plant species not reliably identified.',
        safetyWarning:
            'Camera-based analysis cannot confirm food safety, pesticide residues, toxins, or microbial contamination.',
      ),
      modelLimitations: 'Result classified as GREY (Unknown).',
      imagePath: imagePath,
      scanTimestamp: timestamp,
      synced: false,
    );
  }
}
