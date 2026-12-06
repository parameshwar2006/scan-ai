import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../models/scan_result.dart';
import '../services/api_service.dart';
import '../services/firebase_service.dart';
import '../services/local_db_service.dart';
import '../services/notification_service.dart';
import '../services/tflite_service.dart';

class AppStateProvider extends ChangeNotifier {
  final LocalDbService localDb = LocalDbService();
  final TfliteService tflite = TfliteService();
  final ApiService api = ApiService();
  final FirebaseService firebase = FirebaseService();
  final NotificationService notifications = NotificationService();

  ThemeMode _themeMode = ThemeMode.light;
  Locale _locale = const Locale('en');
  double _confidenceThreshold = 0.65;
  bool _notificationsEnabled = true;
  bool _uploadConsentGranted = false;
  bool _isGuest = false;
  bool _onboardingSeen = false;
  bool _isSyncing = false;
  List<ScanResult> _history = [];
  List<Map<String, dynamic>> _reminders = [];

  ThemeMode get themeMode => _themeMode;
  Locale get locale => _locale;
  double get confidenceThreshold => _confidenceThreshold;
  bool get notificationsEnabled => _notificationsEnabled;
  bool get uploadConsentGranted => _uploadConsentGranted;
  bool get isGuest => _isGuest;
  bool get onboardingSeen => _onboardingSeen;
  bool get isSyncing => _isSyncing;
  bool get isAuthenticated => _isGuest || firebase.currentUser != null;
  String get userDisplayName =>
      firebase.currentUser?.displayName ??
      firebase.currentUser?.email ??
      (_isGuest ? 'Guest Gardener' : 'LeafScan User');
  List<ScanResult> get history => _history;
  List<Map<String, dynamic>> get reminders => _reminders;

  Future<void> initialize() async {
    final prefs = await SharedPreferences.getInstance();
    _themeMode = (prefs.getBool('dark_mode') ?? false) ? ThemeMode.dark : ThemeMode.light;
    _locale = Locale(prefs.getString('language') ?? 'en');
    _confidenceThreshold = prefs.getDouble('confidence_threshold') ?? 0.65;
    _notificationsEnabled = prefs.getBool('notifications_enabled') ?? true;
    _uploadConsentGranted = prefs.getBool('upload_consent') ?? false;
    _isGuest = prefs.getBool('is_guest') ?? false;
    _onboardingSeen = prefs.getBool('onboarding_seen') ?? false;

    await firebase.init();
    await tflite.loadModel();
    await notifications.init();
    await refreshHistory();
    await refreshReminders();
    notifyListeners();
  }

  Future<void> markOnboardingSeen() async {
    _onboardingSeen = true;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool('onboarding_seen', true);
    notifyListeners();
  }

  Future<void> enterGuestMode() async {
    _isGuest = true;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool('is_guest', true);
    notifyListeners();
  }

  Future<void> setDarkMode(bool enabled) async {
    _themeMode = enabled ? ThemeMode.dark : ThemeMode.light;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool('dark_mode', enabled);
    notifyListeners();
  }

  Future<void> setLocale(String languageCode) async {
    _locale = Locale(languageCode);
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('language', languageCode);
    notifyListeners();
  }

  Future<void> setConfidenceThreshold(double value) async {
    _confidenceThreshold = value;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setDouble('confidence_threshold', value);
    notifyListeners();
  }

  Future<void> setNotificationsEnabled(bool enabled) async {
    _notificationsEnabled = enabled;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool('notifications_enabled', enabled);
    notifyListeners();
  }

  Future<void> setUploadConsent(bool granted) async {
    _uploadConsentGranted = granted;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool('upload_consent', granted);
    notifyListeners();
  }

  Future<void> signOut() async {
    _isGuest = false;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool('is_guest', false);
    await firebase.signOut();
    notifyListeners();
  }

  Future<List<ScanResult>> analyzeLeafImage(String imagePath, {bool multiLeaf = false}) async {
    final token = await firebase.getIdToken();
    final online = await api.checkHealth();
    if (online) {
      try {
        return await api.predictLeaf(
          imagePath,
          idToken: token,
          confidenceThreshold: _confidenceThreshold,
          multiLeaf: multiLeaf,
        );
      } catch (e) {
        if (tflite.isReady) {
          final offlineResult = await tflite.predictOffline(
            imagePath,
            confidenceThreshold: _confidenceThreshold,
          );
          return [offlineResult];
        }
        rethrow;
      }
    }

    final offlineResult = await tflite.predictOffline(
      imagePath,
      confidenceThreshold: _confidenceThreshold,
    );
    return [offlineResult];
  }

  Future<void> saveScanResult(ScanResult scan) async {
    await localDb.saveScan(scan);
    await refreshHistory();
    await syncPendingScans();
  }

  Future<void> refreshHistory() async {
    _history = await localDb.getScans();
    notifyListeners();
  }

  Future<void> deleteScan(String id) async {
    await localDb.deleteScan(id);
    await refreshHistory();
  }

  Future<void> deleteAllUserData() async {
    await localDb.clearAllScans();
    await firebase.deleteUserCloudData();
    await refreshHistory();
  }

  Future<void> syncPendingScans() async {
    if (_isSyncing) return;
    _isSyncing = true;
    notifyListeners();
    try {
      final pending = await localDb.getUnsyncedScans();
      final token = await firebase.getIdToken();
      for (final scan in pending) {
        try {
          await api.saveHistory(scan, idToken: token);
          if (firebase.currentUser != null) {
            await firebase.syncScanToCloud(scan, uploadImage: _uploadConsentGranted);
          }
          await localDb.markSynced(scan.id);
        } catch (_) {
          // Will retry on next connectivity window
        }
      }
      await refreshHistory();
    } finally {
      _isSyncing = false;
      notifyListeners();
    }
  }

  Future<void> refreshReminders() async {
    _reminders = await localDb.getReminders();
    notifyListeners();
  }

  Future<void> addCareReminder(String title, String plantName, DateTime when) async {
    await localDb.addReminder(title, plantName, when);
    if (_notificationsEnabled) {
      await notifications.showCareReminder(
        DateTime.now().millisecondsSinceEpoch % 100000,
        'LeafScan Care Reminder: $plantName',
        title,
      );
    }
    await refreshReminders();
  }

  Future<void> deleteReminder(int id) async {
    await localDb.deleteReminder(id);
    await refreshReminders();
  }
}
