# LeafScan AI – REST API Documentation

Base URL (local): `http://localhost:8000` (Android emulator: `http://10.0.2.2:8000`)

Interactive OpenAPI docs: `GET /docs`

## Authentication
Pass `Authorization: Bearer <Firebase_ID_Token>` when signed in. Unauthenticated requests operate in isolated `guest` scope.

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Service health and `model_loaded` status |
| `POST` | `/predict` | Multipart image upload (`file`), optional query `confidence_threshold`, `multi_leaf`, `include_gradcam`. Returns 503 if trained weights are not loaded. |
| `POST` | `/identify-plant` | Multipart image upload (`file`), returns plant species + edibility suitability |
| `GET` | `/diseases` | List all disease profiles in the verified library |
| `GET` | `/diseases/{id}` | Get specific disease details |
| `GET` | `/plants` | List all supported plant species & edibility classifications |
| `GET` | `/history` | List user's saved scan history |
| `POST` | `/history` | Save a scan record to Firestore / SQLite |
| `DELETE` | `/history/{id}` | Delete a scan record |
| `POST` | `/feedback` | Submit prediction correction feedback |
| `POST` | `/generate-report` | Generate and download PDF report (`application/pdf`) |
| `POST` | `/assistant/chat` | Verified agricultural Q&A chatbot |
