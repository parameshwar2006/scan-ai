"""Verified agricultural Q&A assistant grounded in the LeafScan AI knowledge base."""

from __future__ import annotations

from typing import List, Optional

from app.schemas.prediction import AssistantChatResponse
from app.services.knowledge_base import DISEASE_LIBRARY, SUPPORTED_PLANTS


SAFETY_DISCLAIMER = (
    "Information is based on general agricultural reference data. LeafScan AI never "
    "prescribes unverified chemical dosages or guarantees edibility from photos. "
    "Consult a local agricultural extension expert for field treatment."
)


def answer_plant_question(
    message: str,
    plant_name: Optional[str] = None,
    disease_name: Optional[str] = None,
) -> AssistantChatResponse:
    """Answer user questions using verified plant and disease records."""
    q = message.lower()
    sources: List[str] = []
    parts: List[str] = []

    matched_plant = None
    for key, pdata in SUPPORTED_PLANTS.items():
        if key in q or pdata["plant_name"].lower() in q or (plant_name and key in plant_name.lower()):
            matched_plant = pdata
            break

    matched_disease = None
    for key, ddata in DISEASE_LIBRARY.items():
        if key.replace("_", " ") in q or ddata["disease_name"].lower() in q or (
            disease_name and ddata["disease_name"].lower() in disease_name.lower()
        ):
            matched_disease = ddata
            break

    if any(word in q for word in ("eat", "edible", "toxic", "poison", "consume", "safe")):
        if matched_plant:
            parts.append(
                f"{matched_plant['plant_name']} ({matched_plant['scientific_name']}) is classified as "
                f"**{matched_plant['edibility_category']}**. {matched_plant['edibility_notes']}"
            )
            sources.append(f"Botanical Database: {matched_plant['scientific_name']}")
        else:
            parts.append(
                "Edibility depends on exact botanical species and plant part. Even on edible plants, "
                "leaves may carry pesticide residues, pathogens, or toxins."
            )
        parts.append(
            "Never consume a plant based solely on camera analysis; always verify with a qualified botanist."
        )

    if matched_disease:
        parts.append(
            f"**{matched_disease['disease_name']}** ({matched_disease['health_label']}):\n"
            f"- Symptoms: {'; '.join(matched_disease['visible_symptoms'])}\n"
            f"- Possible causes: {'; '.join(matched_disease['possible_causes'])}\n"
            f"- Recommended care: {'; '.join(matched_disease['treatment_recommendations'])}\n"
            f"- Prevention: {'; '.join(matched_disease['prevention_methods'])}"
        )
        sources.append(f"Plant Pathology Library: {matched_disease['disease_name']}")

    if matched_plant and ("care" in q or "water" in q or "soil" in q or not matched_disease):
        parts.append(f"**{matched_plant['plant_name']} Care Guide**: {matched_plant['care_summary']}")
        sources.append(f"Crop Care Guide: {matched_plant['plant_name']}")

    if not parts:
        parts.append(
            "I can help with supported crops (Tomato, Potato, Apple, Mango, Banana, Grape, Rice, "
            "Wheat, Maize, Chilli, Cotton, Lemon, Strawberry, Pepper, Cucumber) and common leaf "
            "conditions (Early Blight, Late Blight, Bacterial Spot, Powdery Mildew, Leaf Rust, "
            "Mosaic Virus, Yellow Leaf Curl, Nutrient Deficiency, Pest Damage). "
            "Ask about a specific plant, symptom, care routine, or edibility status."
        )
        sources.append("LeafScan AI Verified Agricultural Reference")

    return AssistantChatResponse(
        reply="\n\n".join(parts),
        sources=list(dict.fromkeys(sources)),
        disclaimer=SAFETY_DISCLAIMER,
    )
