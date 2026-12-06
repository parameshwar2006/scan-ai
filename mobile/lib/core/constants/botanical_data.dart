class PlantSpeciesInfo {
  final String id;
  final String plantName;
  final String scientificName;
  final String edibilityCategory;
  final String edibilityNotes;
  final String careSummary;

  const PlantSpeciesInfo({
    required this.id,
    required this.plantName,
    required this.scientificName,
    required this.edibilityCategory,
    required this.edibilityNotes,
    required this.careSummary,
  });
}

class DiseaseInfo {
  final String id;
  final String diseaseName;
  final String healthStatus;
  final String healthLabel;
  final List<String> visibleSymptoms;
  final List<String> possibleCauses;
  final List<String> treatmentRecommendations;
  final List<String> preventionMethods;
  final List<String> environmentalFactors;

  const DiseaseInfo({
    required this.id,
    required this.diseaseName,
    required this.healthStatus,
    required this.healthLabel,
    required this.visibleSymptoms,
    required this.possibleCauses,
    required this.treatmentRecommendations,
    required this.preventionMethods,
    required this.environmentalFactors,
  });
}

class BotanicalData {
  static const List<PlantSpeciesInfo> supportedPlants = [
    PlantSpeciesInfo(
      id: 'tomato',
      plantName: 'Tomato',
      scientificName: 'Solanum lycopersicum',
      edibilityCategory: 'Potentially toxic plant',
      edibilityNotes: 'Tomato fruits are edible when ripe, but leaves and stems contain glycoalkaloids.',
      careSummary: 'Full sun (6-8 hours), consistent root-zone moisture, good air circulation.',
    ),
    PlantSpeciesInfo(
      id: 'potato',
      plantName: 'Potato',
      scientificName: 'Solanum tuberosum',
      edibilityCategory: 'Potentially toxic plant',
      edibilityNotes: 'Potato leaves and stems contain solanine and must not be consumed.',
      careSummary: 'Well-drained loamy soil, hilling around stems, avoid overhead watering.',
    ),
    PlantSpeciesInfo(
      id: 'apple',
      plantName: 'Apple',
      scientificName: 'Malus domestica',
      edibilityCategory: 'Generally non-edible plant',
      edibilityNotes: 'Fruits are edible; apple leaves are generally non-edible.',
      careSummary: 'Annual dormant pruning for airflow, balanced fertilization, orchard sanitation.',
    ),
    PlantSpeciesInfo(
      id: 'mango',
      plantName: 'Mango',
      scientificName: 'Mangifera indica',
      edibilityCategory: 'Generally non-edible plant',
      edibilityNotes: 'Fruits are edible; mango leaves and sap may cause contact irritation.',
      careSummary: 'Well-drained deep soil, prune dead wood, avoid waterlogging during flowering.',
    ),
    PlantSpeciesInfo(
      id: 'banana',
      plantName: 'Banana',
      scientificName: 'Musa acuminata',
      edibilityCategory: 'Generally non-edible plant',
      edibilityNotes: 'Leaves are used as food wraps after washing, not typically eaten directly.',
      careSummary: 'Organic mulch, high potassium nutrition, remove infected lower leaves.',
    ),
    PlantSpeciesInfo(
      id: 'grape',
      plantName: 'Grape',
      scientificName: 'Vitis vinifera',
      edibilityCategory: 'Generally edible plant',
      edibilityNotes: 'Young grape leaves are culinary-edible when clean and untreated.',
      careSummary: 'Trellis training for sunlight and airflow, morning root irrigation.',
    ),
    PlantSpeciesInfo(
      id: 'rice',
      plantName: 'Rice',
      scientificName: 'Oryza sativa',
      edibilityCategory: 'Generally non-edible plant',
      edibilityNotes: 'Rice grain is edible; leaves are fibrous and generally non-edible.',
      careSummary: 'Balanced nitrogen management, water level control, resistant varieties.',
    ),
    PlantSpeciesInfo(
      id: 'wheat',
      plantName: 'Wheat',
      scientificName: 'Triticum aestivum',
      edibilityCategory: 'Generally non-edible plant',
      edibilityNotes: 'Wheat grain is edible; mature leaves are generally non-edible.',
      careSummary: 'Crop rotation, timely sowing, avoid excessive nitrogen.',
    ),
    PlantSpeciesInfo(
      id: 'maize',
      plantName: 'Maize (Corn)',
      scientificName: 'Zea mays',
      edibilityCategory: 'Generally non-edible plant',
      edibilityNotes: 'Kernels are edible; leaves and husks are generally non-edible.',
      careSummary: 'Adequate spacing, crop rotation, balanced phosphorus and nitrogen.',
    ),
    PlantSpeciesInfo(
      id: 'chilli',
      plantName: 'Chilli',
      scientificName: 'Capsicum annuum',
      edibilityCategory: 'Generally edible plant',
      edibilityNotes: 'Fruits are edible; leaves are eaten cooked in some cuisines only when uncontaminated.',
      careSummary: 'Well-drained soil, vector control for thrips/whiteflies, keep foliage dry.',
    ),
    PlantSpeciesInfo(
      id: 'cotton',
      plantName: 'Cotton',
      scientificName: 'Gossypium hirsutum',
      edibilityCategory: 'Potentially toxic plant',
      edibilityNotes: 'Cotton leaves and seeds contain gossypol and are not edible.',
      careSummary: 'Integrated pest management, crop residue destruction after harvest.',
    ),
    PlantSpeciesInfo(
      id: 'lemon',
      plantName: 'Lemon',
      scientificName: 'Citrus limon',
      edibilityCategory: 'Generally non-edible plant',
      edibilityNotes: 'Fruit is edible; leaves are aromatic and not typically eaten whole.',
      careSummary: 'Slightly acidic well-drained soil, monitor micronutrients (zinc/iron).',
    ),
    PlantSpeciesInfo(
      id: 'strawberry',
      plantName: 'Strawberry',
      scientificName: 'Fragaria × ananassa',
      edibilityCategory: 'Generally non-edible plant',
      edibilityNotes: 'Fruits are edible; leaves are only brewed when verified clean and healthy.',
      careSummary: 'Straw mulch to prevent soil splash, drip irrigation.',
    ),
    PlantSpeciesInfo(
      id: 'pepper',
      plantName: 'Bell Pepper',
      scientificName: 'Capsicum annuum',
      edibilityCategory: 'Generally edible plant',
      edibilityNotes: 'Fruits are edible; leaves must never be eaten if diseased or sprayed.',
      careSummary: 'Consistent watering, calcium availability, good ventilation.',
    ),
    PlantSpeciesInfo(
      id: 'cucumber',
      plantName: 'Cucumber',
      scientificName: 'Cucumis sativus',
      edibilityCategory: 'Generally non-edible plant',
      edibilityNotes: 'Fruits are edible; mature leaves are bristly and generally non-edible.',
      careSummary: 'Trellising to keep leaves dry, morning base watering.',
    ),
  ];

  static const Map<String, DiseaseInfo> diseases = {
    'healthy': DiseaseInfo(
      id: 'healthy',
      diseaseName: 'Healthy Leaf',
      healthStatus: 'GREEN',
      healthLabel: 'Healthy',
      visibleSymptoms: ['No visible disease spots or abnormal discoloration detected.'],
      possibleCauses: ['Normal healthy plant physiology.'],
      treatmentRecommendations: [
        'Continue regular plant-care routine and monitor leaves weekly.',
        'Water at the base of the plant to keep foliage dry.',
      ],
      preventionMethods: [
        'Maintain proper spacing for airflow.',
        'Use clean, sanitized pruning tools.',
      ],
      environmentalFactors: ['Balanced sunlight, moderate humidity, well-drained soil.'],
    ),
    'early_blight': DiseaseInfo(
      id: 'early_blight',
      diseaseName: 'Early Blight',
      healthStatus: 'RED',
      healthLabel: 'Unhealthy',
      visibleSymptoms: ['Dark brown concentric-ring spots with yellow halo on older leaves.'],
      possibleCauses: ['Fungal infection (Alternaria species).'],
      treatmentRecommendations: [
        'Remove and dispose of affected lower leaves safely.',
        'Avoid overhead watering to limit spore splash.',
        'Consult an agricultural expert before using approved fungicides.',
      ],
      preventionMethods: [
        'Rotate crops for 2-3 years.',
        'Apply organic mulch to prevent soil splash.',
      ],
      environmentalFactors: ['Warm temperatures (24-29°C) with high humidity.'],
    ),
    'late_blight': DiseaseInfo(
      id: 'late_blight',
      diseaseName: 'Late Blight',
      healthStatus: 'RED',
      healthLabel: 'Unhealthy',
      visibleSymptoms: ['Water-soaked dark lesions and white mold on leaf undersides.'],
      possibleCauses: ['Oomycete pathogen (Phytophthora infestans).'],
      treatmentRecommendations: [
        'Remove infected tissue immediately and stop overhead irrigation.',
        'Consult an agricultural specialist urgently.',
      ],
      preventionMethods: [
        'Plant certified disease-free seed or transplants.',
        'Ensure rapid foliage drying.',
      ],
      environmentalFactors: ['Cool, wet, or foggy weather.'],
    ),
    'bacterial_spot': DiseaseInfo(
      id: 'bacterial_spot',
      diseaseName: 'Bacterial Spot',
      healthStatus: 'RED',
      healthLabel: 'Unhealthy',
      visibleSymptoms: ['Small dark water-soaked circular spots with yellow halos.'],
      possibleCauses: ['Bacterial infection (Xanthomonas species).'],
      treatmentRecommendations: [
        'Avoid handling wet foliage and sanitize tools.',
        'Consult an agricultural specialist for approved management.',
      ],
      preventionMethods: ['Use pathogen-free seed and drip irrigation.'],
      environmentalFactors: ['Warm rainy weather with wind splash.'],
    ),
    'leaf_spot': DiseaseInfo(
      id: 'leaf_spot',
      diseaseName: 'Leaf Spot',
      healthStatus: 'RED',
      healthLabel: 'Unhealthy',
      visibleSymptoms: ['Distinct brown, tan, or black circular spots across leaf blade.'],
      possibleCauses: ['Fungal or bacterial leaf spot pathogens.'],
      treatmentRecommendations: [
        'Prune affected leaves and clear fallen debris.',
        'Water early in the day at soil level.',
      ],
      preventionMethods: ['Improve airflow and rotate susceptible crops.'],
      environmentalFactors: ['Prolonged leaf wetness and warm humidity.'],
    ),
    'powdery_mildew': DiseaseInfo(
      id: 'powdery_mildew',
      diseaseName: 'Powdery Mildew',
      healthStatus: 'RED',
      healthLabel: 'Unhealthy',
      visibleSymptoms: ['White or grayish powdery patches on leaf surfaces.'],
      possibleCauses: ['Obligate fungal pathogens (Erysiphales).'],
      treatmentRecommendations: [
        'Prune heavily coated leaves and increase sunlight/airflow.',
        'Avoid excess nitrogen fertilizer.',
      ],
      preventionMethods: ['Choose resistant varieties and avoid overcrowding.'],
      environmentalFactors: ['Warm days, cool nights, moderate-to-high humidity.'],
    ),
    'leaf_rust': DiseaseInfo(
      id: 'leaf_rust',
      diseaseName: 'Leaf Rust',
      healthStatus: 'RED',
      healthLabel: 'Unhealthy',
      visibleSymptoms: ['Orange or reddish-brown powdery pustules on leaves.'],
      possibleCauses: ['Rust fungi (Puccinia species).'],
      treatmentRecommendations: [
        'Remove severely rusted leaves and consult local extension services.',
      ],
      preventionMethods: ['Grow rust-resistant cultivars and clear crop residue.'],
      environmentalFactors: ['Moderate temperatures, high humidity, windborne spores.'],
    ),
    'mosaic_virus': DiseaseInfo(
      id: 'mosaic_virus',
      diseaseName: 'Mosaic Virus',
      healthStatus: 'RED',
      healthLabel: 'Unhealthy',
      visibleSymptoms: ['Mottled light and dark green mosaic pattern and leaf distortion.'],
      possibleCauses: ['Plant viral infection spread by insects or tools.'],
      treatmentRecommendations: [
        'Remove severely infected plants; sanitize hands and tools thoroughly.',
        'Consult an agricultural expert for confirmation.',
      ],
      preventionMethods: ['Control aphids/thrips and use virus-resistant varieties.'],
      environmentalFactors: ['High insect vector activity.'],
    ),
    'yellow_leaf_curl': DiseaseInfo(
      id: 'yellow_leaf_curl',
      diseaseName: 'Yellow Leaf Curl',
      healthStatus: 'RED',
      healthLabel: 'Unhealthy',
      visibleSymptoms: ['Upward leaf curling, yellow margins, and stunted shoots.'],
      possibleCauses: ['Begomovirus transmitted by whiteflies.'],
      treatmentRecommendations: [
        'Control whitefly vectors and remove badly stunted plants.',
        'Consult a local agricultural officer.',
      ],
      preventionMethods: ['Use fine insect netting in nurseries and resistant hybrids.'],
      environmentalFactors: ['Warm, dry weather favoring whiteflies.'],
    ),
    'nutrient_deficiency': DiseaseInfo(
      id: 'nutrient_deficiency',
      diseaseName: 'Possible Nutrient Deficiency',
      healthStatus: 'ORANGE',
      healthLabel: 'Possible Disease',
      visibleSymptoms: ['Interveinal yellowing or pale foliage without fungal pustules.'],
      possibleCauses: ['Possible nitrogen, magnesium, or iron deficiency or soil pH imbalance.'],
      treatmentRecommendations: [
        'Perform a soil pH and nutrient test before fertilizing.',
        'Check root drainage.',
      ],
      preventionMethods: ['Maintain optimal soil pH and organic matter.'],
      environmentalFactors: ['Waterlogged or nutrient-leached soil.'],
    ),
    'pest_damage': DiseaseInfo(
      id: 'pest_damage',
      diseaseName: 'Possible Pest Damage',
      healthStatus: 'ORANGE',
      healthLabel: 'Possible Disease',
      visibleSymptoms: ['Chewed edges, stippling, or leaf-miner trails.'],
      possibleCauses: ['Possible insect or mite feeding.'],
      treatmentRecommendations: [
        'Inspect leaf undersides and encourage beneficial predators.',
        'Consult an agricultural advisor before applying treatments.',
      ],
      preventionMethods: ['Weekly scouting and physical barriers.'],
      environmentalFactors: ['Hot, dry conditions or tender new growth.'],
    ),
  };

  static PlantSpeciesInfo? findPlant(String keyOrName) {
    final low = keyOrName.toLowerCase();
    for (final p in supportedPlants) {
      if (p.id == low || p.plantName.toLowerCase() == low) return p;
    }
    return null;
  }
}
