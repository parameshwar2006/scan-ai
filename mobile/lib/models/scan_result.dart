class EdibilityInfo {
  final String category;
  final bool visibleDamageDetected;
  final bool furtherInspectionRequired;
  final String consumptionSuitability;
  final String safetyWarning;

  const EdibilityInfo({
    required this.category,
    required this.visibleDamageDetected,
    required this.furtherInspectionRequired,
    required this.consumptionSuitability,
    required this.safetyWarning,
  });

  factory EdibilityInfo.fromJson(Map<String, dynamic> json) {
    return EdibilityInfo(
      category: json['category'] ?? 'Edibility unknown',
      visibleDamageDetected: json['visible_damage_detected'] ?? false,
      furtherInspectionRequired: json['further_inspection_required'] ?? true,
      consumptionSuitability: json['consumption_suitability'] ?? 'Cannot be confirmed from an image.',
      safetyWarning: json['safety_warning'] ??
          'Camera-based analysis cannot confirm food safety, pesticide residues, toxins, or microbial contamination.',
    );
  }
}

class ScanResult {
  final String id;
  final int leafIndex;
  final String plantName;
  final String scientificName;
  final String diseaseName;
  final String healthStatus; // GREEN, ORANGE, RED, GREY
  final String healthLabel;
  final double confidenceScore;
  final int confidencePercentage;
  final String? severity;
  final bool severitySupported;
  final String predictionType;
  final List<String> visibleSymptoms;
  final List<String> possibleCauses;
  final List<String> treatmentRecommendations;
  final List<String> preventionMethods;
  final List<String> environmentalFactors;
  final EdibilityInfo edibilityInfo;
  final String modelLimitations;
  final String? gradcamBase64;
  final String? imagePath;
  final String scanTimestamp;
  final bool synced;

  const ScanResult({
    required this.id,
    this.leafIndex = 0,
    required this.plantName,
    required this.scientificName,
    required this.diseaseName,
    required this.healthStatus,
    required this.healthLabel,
    required this.confidenceScore,
    required this.confidencePercentage,
    this.severity,
    this.severitySupported = false,
    required this.predictionType,
    required this.visibleSymptoms,
    required this.possibleCauses,
    required this.treatmentRecommendations,
    required this.preventionMethods,
    required this.environmentalFactors,
    required this.edibilityInfo,
    required this.modelLimitations,
    this.gradcamBase64,
    this.imagePath,
    required this.scanTimestamp,
    this.synced = false,
  });

  factory ScanResult.fromApiJson(Map<String, dynamic> json, {String? id, String? imagePath}) {
    return ScanResult(
      id: id ?? DateTime.now().microsecondsSinceEpoch.toString(),
      leafIndex: json['leaf_index'] ?? 0,
      plantName: json['plant_name'] ?? 'Unknown',
      scientificName: json['scientific_name'] ?? 'Not identified',
      diseaseName: json['disease_name'] ?? 'Unknown',
      healthStatus: json['health_status'] ?? 'GREY',
      healthLabel: json['health_label'] ?? 'Unknown',
      confidenceScore: (json['confidence_score'] ?? 0.0).toDouble(),
      confidencePercentage: json['confidence_percentage'] ?? 0,
      severity: json['severity'],
      severitySupported: json['severity_supported'] ?? false,
      predictionType: json['prediction_type'] ?? 'unknown',
      visibleSymptoms: List<String>.from(json['visible_symptoms'] ?? []),
      possibleCauses: List<String>.from(json['possible_causes'] ?? []),
      treatmentRecommendations: List<String>.from(json['treatment_recommendations'] ?? []),
      preventionMethods: List<String>.from(json['prevention_methods'] ?? []),
      environmentalFactors: List<String>.from(json['environmental_factors'] ?? []),
      edibilityInfo: EdibilityInfo.fromJson(json['edibility_info'] ?? {}),
      modelLimitations: json['model_limitations'] ?? '',
      gradcamBase64: json['gradcam_base64'],
      imagePath: imagePath,
      scanTimestamp: json['scan_timestamp'] ?? DateTime.now().toUtc().toIso8601String(),
      synced: true,
    );
  }

  Map<String, dynamic> toHistoryPayload() {
    return {
      'id': id,
      'plant_name': plantName,
      'scientific_name': scientificName,
      'disease_name': diseaseName,
      'health_status': healthStatus,
      'confidence_score': confidenceScore,
      'severity': severity,
      'visible_symptoms': visibleSymptoms,
      'possible_causes': possibleCauses,
      'treatment_recommendations': treatmentRecommendations,
      'prevention_methods': preventionMethods,
      'edibility_category': edibilityInfo.category,
      'image_path_or_url': imagePath,
      'scan_timestamp': scanTimestamp,
    };
  }
}
