# LeafScan AI – Database Structure

## 1. Local Offline SQLite (`leafscan_offline.db`)

### `scan_history`
| Column | Type | Notes |
|---|---|---|
| `id` | TEXT PRIMARY KEY | Unique scan ID |
| `plant_name` | TEXT NOT NULL | Identified plant name |
| `scientific_name` | TEXT NOT NULL | Botanical scientific name |
| `disease_name` | TEXT NOT NULL | Detected condition |
| `health_status` | TEXT NOT NULL | `GREEN`, `ORANGE`, `RED`, or `GREY` |
| `confidence_score` | REAL NOT NULL | Calibrated confidence `[0.0, 1.0]` |
| `payload_json` | TEXT NOT NULL | Full serialized prediction payload |
| `image_path` | TEXT | Local file path |
| `scan_timestamp` | TEXT NOT NULL | ISO-8601 UTC timestamp |
| `synced` | INTEGER NOT NULL | `0` pending sync, `1` synced |

### `care_reminders`
| Column | Type | Notes |
|---|---|---|
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | Reminder ID |
| `title` | TEXT NOT NULL | Care instruction |
| `plant_name` | TEXT NOT NULL | Target plant |
| `scheduled_at` | TEXT NOT NULL | ISO-8601 timestamp |
| `completed` | INTEGER NOT NULL | `0` or `1` |

## 2. Cloud Firestore
- `users/{uid}/scan_history/{scanId}` — user-owned scan history documents (protected by `firebase/firestore.rules`).
- `prediction_feedback/{feedbackId}` — write-only user correction reports for model improvement.

## 3. Firebase Storage
- `users/{uid}/scans/{scanId}.jpg` — uploaded only when user explicitly enables cloud image upload consent.
