"""Verified botanical, edibility, and plant pathology knowledge base for LeafScan AI."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple


SUPPORTED_PLANTS: Dict[str, Dict] = {
    "tomato": {
        "id": "tomato",
        "plant_name": "Tomato",
        "scientific_name": "Solanum lycopersicum",
        "edibility_category": "Potentially toxic plant",
        "edibility_notes": (
            "Tomato fruits are edible when ripe, but tomato leaves and stems contain "
            "glycoalkaloids (tomatine/solanine) and are not recommended for consumption."
        ),
        "care_summary": "Full sun (6-8 hours), consistent soil moisture at the root zone, good air circulation.",
    },
    "potato": {
        "id": "potato",
        "plant_name": "Potato",
        "scientific_name": "Solanum tuberosum",
        "edibility_category": "Potentially toxic plant",
        "edibility_notes": (
            "Potato leaves, stems, and green tubers contain toxic glycoalkaloids (solanine) "
            "and must not be consumed."
        ),
        "care_summary": "Well-drained loamy soil, hilling around stems, avoid overhead irrigation.",
    },
    "apple": {
        "id": "apple",
        "plant_name": "Apple",
        "scientific_name": "Malus domestica",
        "edibility_category": "Generally non-edible plant",
        "edibility_notes": (
            "Apple fruits are edible, whereas apple leaves are generally non-edible and "
            "seeds contain cyanogenic compounds."
        ),
        "care_summary": "Annual dormant pruning for airflow, balanced fertilization, orchard sanitation.",
    },
    "mango": {
        "id": "mango",
        "plant_name": "Mango",
        "scientific_name": "Mangifera indica",
        "edibility_category": "Generally non-edible plant",
        "edibility_notes": (
            "Mango fruit is edible; mango leaves and sap can cause contact irritation "
            "(urushiol-like compounds) in sensitive individuals."
        ),
        "care_summary": "Well-drained deep soil, prune dead wood, avoid waterlogging during flowering.",
    },
    "banana": {
        "id": "banana",
        "plant_name": "Banana",
        "scientific_name": "Musa acuminata",
        "edibility_category": "Generally non-edible plant",
        "edibility_notes": (
            "Banana leaves are commonly used for wrapping food after thorough washing, "
            "but the fibrous leaf blade itself is generally not eaten directly."
        ),
        "care_summary": "Rich organic mulch, high potassium nutrition, good drainage, remove infected lower leaves.",
    },
    "grape": {
        "id": "grape",
        "plant_name": "Grape",
        "scientific_name": "Vitis vinifera",
        "edibility_category": "Generally edible plant",
        "edibility_notes": (
            "Grapevine leaves (Vitis vinifera) are culinary-edible when young and clean, "
            "but must be washed and verified free of agricultural sprays or disease."
        ),
        "care_summary": "Trellis training for sunlight and airflow, morning irrigation, canopy management.",
    },
    "rice": {
        "id": "rice",
        "plant_name": "Rice",
        "scientific_name": "Oryza sativa",
        "edibility_category": "Generally non-edible plant",
        "edibility_notes": "Rice grain is a staple food; rice leaves are fibrous and generally non-edible.",
        "care_summary": "Balanced nitrogen management, proper water level control, resistant varieties.",
    },
    "wheat": {
        "id": "wheat",
        "plant_name": "Wheat",
        "scientific_name": "Triticum aestivum",
        "edibility_category": "Generally non-edible plant",
        "edibility_notes": "Wheat grain is edible; mature wheat leaves are generally non-edible.",
        "care_summary": "Crop rotation, timely sowing, avoid excessive nitrogen that promotes rusts.",
    },
    "maize": {
        "id": "maize",
        "plant_name": "Maize (Corn)",
        "scientific_name": "Zea mays",
        "edibility_category": "Generally non-edible plant",
        "edibility_notes": "Maize kernels are edible; maize leaves and husks are generally non-edible.",
        "care_summary": "Adequate spacing, crop rotation, balanced phosphorus and nitrogen.",
    },
    "chilli": {
        "id": "chilli",
        "plant_name": "Chilli",
        "scientific_name": "Capsicum annuum",
        "edibility_category": "Generally edible plant",
        "edibility_notes": (
            "Capsicum fruits are edible and young leaves are eaten cooked in some cuisines, "
            "but must never be consumed if diseased or sprayed."
        ),
        "care_summary": "Well-drained soil, vector control for thrips/whiteflies, avoid wet foliage.",
    },
    "cotton": {
        "id": "cotton",
        "plant_name": "Cotton",
        "scientific_name": "Gossypium hirsutum",
        "edibility_category": "Potentially toxic plant",
        "edibility_notes": (
            "Cotton leaves and seeds contain gossypol, a toxic polyphenol, and are not edible."
        ),
        "care_summary": "Integrated pest management, crop residue destruction after harvest.",
    },
    "lemon": {
        "id": "lemon",
        "plant_name": "Lemon",
        "scientific_name": "Citrus limon",
        "edibility_category": "Generally non-edible plant",
        "edibility_notes": (
            "Lemon fruit and zest are edible; citrus leaves are aromatic and used for infusion "
            "only when verified clean and untreated, not typically eaten whole."
        ),
        "care_summary": "Well-drained slightly acidic soil, micronutrient monitoring (zinc/iron), prune suckers.",
    },
    "strawberry": {
        "id": "strawberry",
        "plant_name": "Strawberry",
        "scientific_name": "Fragaria × ananassa",
        "edibility_category": "Generally non-edible plant",
        "edibility_notes": (
            "Strawberry fruits are edible; leaves are sometimes brewed as herbal tea when "
            "verified clean and disease-free, but wilting leaves can accumulate compounds."
        ),
        "care_summary": "Straw mulch to prevent soil splash, drip irrigation, remove runners as needed.",
    },
    "pepper": {
        "id": "pepper",
        "plant_name": "Bell Pepper",
        "scientific_name": "Capsicum annuum",
        "edibility_category": "Generally edible plant",
        "edibility_notes": (
            "Bell pepper fruits are edible; leaves are cooked in some culinary traditions "
            "only when verified healthy and uncontaminated."
        ),
        "care_summary": "Consistent watering, calcium availability, good ventilation in greenhouses.",
    },
    "cucumber": {
        "id": "cucumber",
        "plant_name": "Cucumber",
        "scientific_name": "Cucumis sativus",
        "edibility_category": "Generally non-edible plant",
        "edibility_notes": (
            "Cucumber fruits are edible; mature cucumber leaves are bristly and generally non-edible."
        ),
        "care_summary": "Trellising to keep leaves dry, morning watering at base, powdery mildew resistant cultivars.",
    },
}


DISEASE_LIBRARY: Dict[str, Dict] = {
    "healthy": {
        "id": "healthy",
        "disease_name": "Healthy Leaf",
        "health_status": "GREEN",
        "health_label": "Healthy",
        "visible_symptoms": ["No visible disease lesions, spots, or abnormal discoloration detected."],
        "possible_causes": ["Normal healthy plant physiology."],
        "treatment_recommendations": [
            "Continue regular plant-care routine and monitor leaves weekly.",
            "Water consistently at the base of the plant to keep foliage dry.",
        ],
        "prevention_methods": [
            "Maintain proper plant spacing for airflow.",
            "Use clean, sanitized gardening tools.",
            "Apply balanced organic compost or nutrients appropriate for the crop.",
        ],
        "environmental_factors": ["Balanced sunlight, moderate humidity, and well-drained soil."],
    },
    "early_blight": {
        "id": "early_blight",
        "disease_name": "Early Blight",
        "health_status": "RED",
        "health_label": "Unhealthy",
        "visible_symptoms": [
            "Dark brown to black concentric-ring ('target-like') spots on older leaves.",
            "Yellowing (chlorosis) halo surrounding necrotic lesions.",
        ],
        "possible_causes": ["Fungal infection (Alternaria solani or related Alternaria species)."],
        "treatment_recommendations": [
            "Remove and safely dispose of severely affected lower leaves (do not compost).",
            "Avoid overhead watering to limit spore splash.",
            "Consult a local agricultural extension officer before applying any approved fungicide.",
        ],
        "prevention_methods": [
            "Rotate crops with non-solanaceous plants for 2-3 years.",
            "Apply organic mulch around the base to prevent soil splash.",
            "Space plants adequately to improve airflow and dry foliage quickly.",
        ],
        "environmental_factors": ["Warm temperatures (24-29°C) combined with high humidity or heavy dew."],
    },
    "late_blight": {
        "id": "late_blight",
        "disease_name": "Late Blight",
        "health_status": "RED",
        "health_label": "Unhealthy",
        "visible_symptoms": [
            "Water-soaked, pale-green to dark-brown irregular lesions on leaves.",
            "White cottony or velvety mold growth on leaf undersides in humid conditions.",
        ],
        "possible_causes": ["Oomycete water-mold pathogen (Phytophthora infestans)."],
        "treatment_recommendations": [
            "Isolate and remove infected plant tissue immediately to slow rapid spread.",
            "Stop overhead irrigation immediately.",
            "Contact an agricultural expert urgently, as late blight spreads rapidly in cool, wet weather.",
        ],
        "prevention_methods": [
            "Plant certified disease-free seed tubers or transplants.",
            "Choose late-blight-resistant cultivars when available.",
            "Ensure rapid foliage drying and avoid dense canopies.",
        ],
        "environmental_factors": ["Cool, wet, or foggy weather with prolonged leaf wetness."],
    },
    "bacterial_spot": {
        "id": "bacterial_spot",
        "disease_name": "Bacterial Spot",
        "health_status": "RED",
        "health_label": "Unhealthy",
        "visible_symptoms": [
            "Small, dark, water-soaked circular spots that may turn dark brown/black.",
            "Yellowing around spots and occasional shot-hole tearing of dead tissue.",
        ],
        "possible_causes": ["Bacterial infection (Xanthomonas species)."],
        "treatment_recommendations": [
            "Avoid working with plants when foliage is wet to prevent mechanical spread.",
            "Remove heavily infected leaves and sanitize pruning tools.",
            "Consult an agricultural specialist for region-approved bactericide/copper guidance.",
        ],
        "prevention_methods": [
            "Use pathogen-free certified seeds and transplants.",
            "Practice drip irrigation instead of overhead sprinklers.",
            "Rotate crops away from pepper and tomato for at least 2 years.",
        ],
        "environmental_factors": ["Warm, rainy, and windy weather that spreads bacteria via splash."],
    },
    "leaf_spot": {
        "id": "leaf_spot",
        "disease_name": "Leaf Spot",
        "health_status": "RED",
        "health_label": "Unhealthy",
        "visible_symptoms": [
            "Distinct circular or irregular brown, tan, or black spots scattered across the leaf blade.",
            "Surrounding leaf tissue may turn yellow and drop prematurely.",
        ],
        "possible_causes": ["Fungal (e.g., Septoria, Cercospora) or bacterial leaf spot pathogens."],
        "treatment_recommendations": [
            "Prune affected leaves and clear fallen debris from around the plant base.",
            "Water early in the day at soil level.",
            "Seek local agronomic advice if spotting spreads to upper canopy.",
        ],
        "prevention_methods": [
            "Improve air circulation via pruning and spacing.",
            "Avoid wetting foliage during irrigation.",
            "Rotate susceptible crops annually.",
        ],
        "environmental_factors": ["Prolonged leaf wetness, dense foliage, and warm humid conditions."],
    },
    "powdery_mildew": {
        "id": "powdery_mildew",
        "disease_name": "Powdery Mildew",
        "health_status": "RED",
        "health_label": "Unhealthy",
        "visible_symptoms": [
            "White to grayish powdery fungal patches on upper or lower leaf surfaces.",
            "Curling, stunting, or yellowing of heavily coated leaves.",
        ],
        "possible_causes": ["Obligate fungal pathogens (Erysiphales order)."],
        "treatment_recommendations": [
            "Prune heavily infected leaves and improve sunlight penetration.",
            "Avoid excess nitrogen fertilizer, which stimulates tender susceptible growth.",
            "Consult an agricultural advisor regarding approved sulfur or biological controls.",
        ],
        "prevention_methods": [
            "Select powdery-mildew-resistant varieties.",
            "Maintain good airflow and avoid overcrowding.",
            "Monitor shaded lower leaves regularly.",
        ],
        "environmental_factors": ["Warm days, cool nights, moderate-to-high humidity without free water."],
    },
    "leaf_rust": {
        "id": "leaf_rust",
        "disease_name": "Leaf Rust",
        "health_status": "RED",
        "health_label": "Unhealthy",
        "visible_symptoms": [
            "Orange, reddish-brown, or yellow powdery pustules on leaf surfaces.",
            "Premature leaf yellowing and drying.",
        ],
        "possible_causes": ["Rust fungi (Puccinia or related basidiomycete species)."],
        "treatment_recommendations": [
            "Remove severely rusted leaves where practical in small gardens.",
            "Consult an agricultural extension service for regional rust management protocols.",
        ],
        "prevention_methods": [
            "Grow rust-resistant cultivars.",
            "Eliminate volunteer host plants and crop residue between seasons.",
            "Avoid excessive nitrogen application.",
        ],
        "environmental_factors": ["Moderate temperatures, high humidity, and windborne spore dispersal."],
    },
    "mosaic_virus": {
        "id": "mosaic_virus",
        "disease_name": "Mosaic Virus",
        "health_status": "RED",
        "health_label": "Unhealthy",
        "visible_symptoms": [
            "Mottled light-green and dark-green mosaic patterning on leaves.",
            "Leaf curling, distortion, or stunted plant growth.",
        ],
        "possible_causes": ["Plant viral infection (e.g., Tobacco Mosaic Virus, Cucumber Mosaic Virus)."],
        "treatment_recommendations": [
            "There is no chemical cure for viral infections; remove severely infected plants to protect nearby crops.",
            "Wash hands and sanitize tools thoroughly with soap/disinfectant after handling.",
            "Consult an agricultural expert to confirm virus identity via lab/field testing.",
        ],
        "prevention_methods": [
            "Control sap-sucking vectors such as aphids and thrips.",
            "Use virus-resistant varieties and certified clean seed.",
            "Avoid tobacco use before handling susceptible solanaceous plants.",
        ],
        "environmental_factors": ["High insect vector activity and mechanical transmission via tools/hands."],
    },
    "yellow_leaf_curl": {
        "id": "yellow_leaf_curl",
        "disease_name": "Yellow Leaf Curl",
        "health_status": "RED",
        "health_label": "Unhealthy",
        "visible_symptoms": [
            "Upward cupping and curling of leaf margins.",
            "Yellowing of leaf edges and stunted upper shoots.",
        ],
        "possible_causes": ["Begomovirus (e.g., Tomato Yellow Leaf Curl Virus) transmitted by whiteflies."],
        "treatment_recommendations": [
            "Manage whitefly populations using integrated pest management (yellow sticky traps, neem/insecticidal soaps per local guidance).",
            "Remove badly stunted plants early to reduce viral reservoir.",
            "Consult a local agricultural officer for resistant varieties.",
        ],
        "prevention_methods": [
            "Use fine insect-proof netting in nurseries.",
            "Remove weeds that harbor whiteflies around fields.",
            "Plant TYLCV-resistant hybrids.",
        ],
        "environmental_factors": ["Warm, dry weather favoring rapid whitefly reproduction."],
    },
    "nutrient_deficiency": {
        "id": "nutrient_deficiency",
        "disease_name": "Possible Nutrient Deficiency",
        "health_status": "ORANGE",
        "health_label": "Possible Disease",
        "visible_symptoms": [
            "Interveinal chlorosis (yellowing between green veins) or uniform pale yellowing.",
            "Purplish or scorched leaf margins without distinct fungal pustules.",
        ],
        "possible_causes": [
            "Possible nitrogen, magnesium, iron, or potassium deficiency.",
            "Soil pH imbalance limiting nutrient uptake, or root stress.",
        ],
        "treatment_recommendations": [
            "Perform a soil pH and nutrient test before adding fertilizers.",
            "Check root zone drainage and watering consistency.",
            "Apply balanced compost or targeted nutrients guided by soil test results.",
        ],
        "prevention_methods": [
            "Maintain optimal soil pH for the specific crop.",
            "Incorporate organic matter regularly to improve nutrient retention.",
        ],
        "environmental_factors": ["Waterlogged soil, extreme soil pH, or sandy nutrient-leached soils."],
    },
    "pest_damage": {
        "id": "pest_damage",
        "disease_name": "Possible Pest Damage",
        "health_status": "ORANGE",
        "health_label": "Possible Disease",
        "visible_symptoms": [
            "Chewed leaf edges, stippling, silvery trails, or mined tunnels.",
            "Localized curling or webbing on leaf undersides.",
        ],
        "possible_causes": ["Possible insect/mite feeding (aphids, spider mites, leaf miners, caterpillars)."],
        "treatment_recommendations": [
            "Inspect leaf undersides with a magnifier to identify the pest.",
            "Rinse foliage gently with water or encourage beneficial predators (ladybugs, lacewings).",
            "Consult an agricultural advisor before using any pest control products.",
        ],
        "prevention_methods": [
            "Monitor crops weekly for early pest colonies.",
            "Use companion planting and physical barriers/netting where appropriate.",
        ],
        "environmental_factors": ["Hot, dry conditions (mites) or lush new growth attracting aphids."],
    },
}


def parse_model_label(raw_label: str) -> Tuple[str, str, str]:
    """Parse dataset label such as 'Tomato___Early_blight' into (plant_key, disease_key, display_disease)."""
    normalized = raw_label.strip()
    if "___" in normalized:
        plant_part, disease_part = normalized.split("___", 1)
    elif "__" in normalized:
        plant_part, disease_part = normalized.split("__", 1)
    elif "_" in normalized:
        parts = normalized.split("_", 1)
        plant_part, disease_part = parts[0], parts[1]
    else:
        plant_part, disease_part = normalized, "healthy"

    plant_key = plant_part.lower().replace(" ", "_").split(",")[0]
    # Map common aliases
    if "pepper" in plant_key and "chilli" not in plant_key:
        plant_key = "pepper"
    elif "corn" in plant_key:
        plant_key = "maize"

    d_low = disease_part.lower()
    if "healthy" in d_low:
        disease_key = "healthy"
    elif "early_blight" in d_low:
        disease_key = "early_blight"
    elif "late_blight" in d_low:
        disease_key = "late_blight"
    elif "bacterial_spot" in d_low:
        disease_key = "bacterial_spot"
    elif "powdery_mildew" in d_low:
        disease_key = "powdery_mildew"
    elif "rust" in d_low:
        disease_key = "leaf_rust"
    elif "mosaic" in d_low:
        disease_key = "mosaic_virus"
    elif "yellow_leaf_curl" in d_low or "leaf_curl" in d_low:
        disease_key = "yellow_leaf_curl"
    elif "spot" in d_low or "scab" in d_low or "blight" in d_low:
        disease_key = "leaf_spot"
    elif "mite" in d_low or "pest" in d_low:
        disease_key = "pest_damage"
    elif "deficien" in d_low or "chlorosis" in d_low:
        disease_key = "nutrient_deficiency"
    else:
        disease_key = "leaf_spot"

    display_disease = disease_part.replace("_", " ").strip().title()
    return plant_key, disease_key, display_disease


def get_all_plants() -> List[Dict]:
    return list(SUPPORTED_PLANTS.values())


def get_all_diseases() -> List[Dict]:
    return list(DISEASE_LIBRARY.values())


def get_disease_by_id(disease_id: str) -> Optional[Dict]:
    return DISEASE_LIBRARY.get(disease_id.lower())
