"""REST API endpoints for LeafScan AI."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status

from app.core.security import AuthenticatedUser, get_current_user, validate_and_decode_image
from app.schemas.prediction import (
    AssistantChatRequest,
    AssistantChatResponse,
    FeedbackRequest,
    HistoryRecord,
    HistoryRecordCreate,
    PlantIdentifyResponse,
    PredictResponse,
)
from app.services.assistant import answer_plant_question
from app.services.firebase_service import persistence_service
from app.services.inference import ModelNotLoadedError, inference_service
from app.services.knowledge_base import SUPPORTED_PLANTS, get_all_diseases, get_all_plants, get_disease_by_id
from app.services.report_pdf import generate_scan_pdf

router = APIRouter()


@router.get("/health")
def health_check():
    return {
        "status": "ok",
        "model_loaded": inference_service.is_loaded,
        "model_version": inference_service.model_version,
    }


@router.post("/predict", response_model=PredictResponse)
async def predict_leaf_health(
    file: UploadFile = File(...),
    confidence_threshold: Optional[float] = Query(default=None, ge=0.1, le=0.99),
    multi_leaf: bool = Query(default=False),
    include_gradcam: bool = Query(default=True),
    user: AuthenticatedUser = Depends(get_current_user),
):
    img_bgr = await validate_and_decode_image(file)
    try:
        results, is_multi = inference_service.predict(
            img_bgr,
            confidence_threshold=confidence_threshold,
            multi_leaf=multi_leaf,
            include_gradcam=include_gradcam,
        )
    except ModelNotLoadedError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    return PredictResponse(
        results=results,
        multi_leaf_detected=is_multi,
        model_version=inference_service.model_version,
    )


@router.post("/identify-plant", response_model=PlantIdentifyResponse)
async def identify_plant(
    file: UploadFile = File(...),
    confidence_threshold: Optional[float] = Query(default=None, ge=0.1, le=0.99),
    user: AuthenticatedUser = Depends(get_current_user),
):
    img_bgr = await validate_and_decode_image(file)
    try:
        results, _ = inference_service.predict(
            img_bgr,
            confidence_threshold=confidence_threshold,
            multi_leaf=False,
            include_gradcam=False,
        )
    except ModelNotLoadedError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    top = results[0]
    is_supported = top.plant_name.lower() in SUPPORTED_PLANTS or any(
        p["plant_name"].lower() == top.plant_name.lower() for p in SUPPORTED_PLANTS.values()
    )
    return PlantIdentifyResponse(
        plant_name=top.plant_name,
        scientific_name=top.scientific_name,
        confidence_score=top.confidence_score,
        confidence_percentage=top.confidence_percentage,
        edibility_info=top.edibility_info,
        is_supported_species=is_supported and top.health_status != "GREY",
        guidance_message=top.quality_metrics.guidance_message,
    )


@router.get("/diseases")
def list_diseases():
    return {"diseases": get_all_diseases()}


@router.get("/diseases/{disease_id}")
def get_disease(disease_id: str):
    disease = get_disease_by_id(disease_id)
    if disease is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Disease not found.")
    return disease


@router.get("/plants")
def list_plants():
    return {"plants": get_all_plants()}


@router.get("/history", response_model=List[HistoryRecord])
def get_scan_history(
    limit: int = Query(default=50, ge=1, le=200),
    user: AuthenticatedUser = Depends(get_current_user),
):
    return persistence_service.list_history(user.uid, limit=limit)


@router.post("/history", response_model=HistoryRecord, status_code=status.HTTP_201_CREATED)
def create_scan_history(
    payload: HistoryRecordCreate,
    user: AuthenticatedUser = Depends(get_current_user),
):
    return persistence_service.save_history(user.uid, payload)


@router.delete("/history/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scan_history(
    record_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
):
    deleted = persistence_service.delete_history(user.uid, record_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="History record not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(
    payload: FeedbackRequest,
    user: AuthenticatedUser = Depends(get_current_user),
):
    fb_id = persistence_service.save_feedback(user.uid, payload)
    return {"id": fb_id, "status": "recorded"}


@router.post("/generate-report")
def generate_report(
    payload: HistoryRecordCreate,
    user: AuthenticatedUser = Depends(get_current_user),
):
    record = HistoryRecord(
        **payload.model_dump(exclude={"id"}),
        id=payload.id or "preview",
        user_id=user.uid,
    )
    pdf_bytes = generate_scan_pdf(record)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="leafscan_report.pdf"'},
    )


@router.post("/assistant/chat", response_model=AssistantChatResponse)
def assistant_chat(payload: AssistantChatRequest):
    return answer_plant_question(
        message=payload.message,
        plant_name=payload.plant_name,
        disease_name=payload.disease_name,
    )
