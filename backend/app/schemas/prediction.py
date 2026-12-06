"""Pydantic request and response schemas for LeafScan AI API."""

from __future__ import annotations

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


HealthStatus = Literal["GREEN", "ORANGE", "RED", "GREY"]


class EdibilityInfo(BaseModel):
    category: Literal[
        "Generally edible plant",
        "Generally non-edible plant",
        "Potentially toxic plant",
        "Edibility unknown",
    ]
    visible_damage_detected: bool
    further_inspection_required: bool = True
    consumption_suitability: str
    safety_warning: str = (
        "Camera-based analysis cannot confirm food safety, pesticide residues, "
        "toxins, or microbial contamination. Never consume a plant based solely on "
        "camera identification."
    )


class QualityMetrics(BaseModel):
    blur_score: float
    brightness: float
    leaf_area_ratio: float
    is_blurry: bool
    is_lighting_poor: bool
    is_leaf_detected: bool
    guidance_message: str


class LeafPredictionResult(BaseModel):
    leaf_index: int = 0
    plant_name: str
    scientific_name: str
    disease_name: str
    health_status: HealthStatus
    health_label: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    confidence_percentage: int = Field(ge=0, le=100)
    severity: Optional[Literal["mild", "moderate", "severe"]] = None
    severity_supported: bool = False
    prediction_type: Literal["confirmed_model_class", "suspected_visual_symptom", "unknown"]
    visible_symptoms: List[str]
    possible_causes: List[str]
    treatment_recommendations: List[str]
    prevention_methods: List[str]
    environmental_factors: List[str]
    edibility_info: EdibilityInfo
    model_limitations: str
    gradcam_base64: Optional[str] = None
    quality_metrics: QualityMetrics
    scan_timestamp: str


class PredictResponse(BaseModel):
    results: List[LeafPredictionResult]
    multi_leaf_detected: bool = False
    model_version: str


class PlantIdentifyResponse(BaseModel):
    plant_name: str
    scientific_name: str
    confidence_score: float
    confidence_percentage: int
    edibility_info: EdibilityInfo
    is_supported_species: bool
    guidance_message: str


class HistoryRecordCreate(BaseModel):
    id: Optional[str] = None
    plant_name: str
    scientific_name: str
    disease_name: str
    health_status: HealthStatus
    confidence_score: float
    severity: Optional[str] = None
    visible_symptoms: List[str] = []
    possible_causes: List[str] = []
    treatment_recommendations: List[str] = []
    prevention_methods: List[str] = []
    edibility_category: str = "Edibility unknown"
    image_path_or_url: Optional[str] = None
    scan_timestamp: str
    notes: Optional[str] = None


class HistoryRecord(HistoryRecordCreate):
    id: str
    user_id: str


class FeedbackRequest(BaseModel):
    scan_id: Optional[str] = None
    predicted_label: str
    corrected_plant: Optional[str] = None
    corrected_disease: Optional[str] = None
    confidence_score: Optional[float] = None
    comments: Optional[str] = None


class AssistantChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1500)
    plant_name: Optional[str] = None
    disease_name: Optional[str] = None
    language: str = "en"


class AssistantChatResponse(BaseModel):
    reply: str
    sources: List[str]
    disclaimer: str
