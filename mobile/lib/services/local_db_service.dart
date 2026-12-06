import 'dart:convert';
import 'package:path/path.dart';
import 'package:sqflite/sqflite.dart';

import '../models/scan_result.dart';

class LocalDbService {
  Database? _db;

  Future<Database> get database async {
    if (_db != null) return _db!;
    final dbPath = await getDatabasesPath();
    _db = await openDatabase(
      join(dbPath, 'leafscan_offline.db'),
      version: 1,
      onCreate: (db, version) async {
        await db.execute('''
          CREATE TABLE scan_history (
            id TEXT PRIMARY KEY,
            plant_name TEXT NOT NULL,
            scientific_name TEXT NOT NULL,
            disease_name TEXT NOT NULL,
            health_status TEXT NOT NULL,
            confidence_score REAL NOT NULL,
            payload_json TEXT NOT NULL,
            image_path TEXT,
            scan_timestamp TEXT NOT NULL,
            synced INTEGER NOT NULL DEFAULT 0
          )
        ''');
        await db.execute('''
          CREATE TABLE care_reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            plant_name TEXT NOT NULL,
            scheduled_at TEXT NOT NULL,
            completed INTEGER NOT NULL DEFAULT 0
          )
        ''');
      },
    );
    return _db!;
  }

  Future<void> saveScan(ScanResult scan) async {
    final db = await database;
    final payload = {
      'leaf_index': scan.leafIndex,
      'plant_name': scan.plantName,
      'scientific_name': scan.scientificName,
      'disease_name': scan.diseaseName,
      'health_status': scan.healthStatus,
      'health_label': scan.healthLabel,
      'confidence_score': scan.confidenceScore,
      'confidence_percentage': scan.confidencePercentage,
      'severity': scan.severity,
      'severity_supported': scan.severitySupported,
      'prediction_type': scan.predictionType,
      'visible_symptoms': scan.visibleSymptoms,
      'possible_causes': scan.possibleCauses,
      'treatment_recommendations': scan.treatmentRecommendations,
      'prevention_methods': scan.preventionMethods,
      'environmental_factors': scan.environmentalFactors,
      'edibility_info': {
        'category': scan.edibilityInfo.category,
        'visible_damage_detected': scan.edibilityInfo.visibleDamageDetected,
        'further_inspection_required': scan.edibilityInfo.furtherInspectionRequired,
        'consumption_suitability': scan.edibilityInfo.consumptionSuitability,
        'safety_warning': scan.edibilityInfo.safetyWarning,
      },
      'model_limitations': scan.modelLimitations,
      'gradcam_base64': scan.gradcamBase64,
      'scan_timestamp': scan.scanTimestamp,
    };

    await db.insert(
      'scan_history',
      {
        'id': scan.id,
        'plant_name': scan.plantName,
        'scientific_name': scan.scientificName,
        'disease_name': scan.diseaseName,
        'health_status': scan.healthStatus,
        'confidence_score': scan.confidenceScore,
        'payload_json': jsonEncode(payload),
        'image_path': scan.imagePath,
        'scan_timestamp': scan.scanTimestamp,
        'synced': scan.synced ? 1 : 0,
      },
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  Future<List<ScanResult>> getScans() async {
    final db = await database;
    final rows = await db.query('scan_history', orderBy: 'scan_timestamp DESC');
    return rows.map((r) {
      final map = jsonDecode(r['payload_json'] as String) as Map<String, dynamic>;
      return ScanResult.fromApiJson(
        map,
        id: r['id'] as String,
        imagePath: r['image_path'] as String?,
      );
    }).toList();
  }

  Future<void> deleteScan(String id) async {
    final db = await database;
    await db.delete('scan_history', where: 'id = ?', whereArgs: [id]);
  }

  Future<void> clearAllScans() async {
    final db = await database;
    await db.delete('scan_history');
  }

  Future<void> markSynced(String id) async {
    final db = await database;
    await db.update('scan_history', {'synced': 1}, where: 'id = ?', whereArgs: [id]);
  }

  Future<List<ScanResult>> getUnsyncedScans() async {
    final db = await database;
    final rows = await db.query('scan_history', where: 'synced = 0');
    return rows.map((r) {
      final map = jsonDecode(r['payload_json'] as String) as Map<String, dynamic>;
      return ScanResult.fromApiJson(
        map,
        id: r['id'] as String,
        imagePath: r['image_path'] as String?,
      );
    }).toList();
  }

  Future<void> addReminder(String title, String plantName, DateTime when) async {
    final db = await database;
    await db.insert('care_reminders', {
      'title': title,
      'plant_name': plantName,
      'scheduled_at': when.toIso8601String(),
      'completed': 0,
    });
  }

  Future<List<Map<String, dynamic>>> getReminders() async {
    final db = await database;
    return db.query('care_reminders', orderBy: 'scheduled_at ASC');
  }

  Future<void> deleteReminder(int id) async {
    final db = await database;
    await db.delete('care_reminders', where: 'id = ?', whereArgs: [id]);
  }
}
