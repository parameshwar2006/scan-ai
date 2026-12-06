import 'dart:io';

import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_storage/firebase_storage.dart';
import 'package:google_sign_in/google_sign_in.dart';

import '../models/scan_result.dart';

class FirebaseService {
  bool _initialized = false;
  bool get isAvailable => _initialized;

  Future<void> init() async {
    try {
      await Firebase.initializeApp();
      _initialized = true;
    } catch (_) {
      // Firebase google-services.json / options not configured yet.
      // App gracefully supports Guest Mode and local SQLite storage.
      _initialized = false;
    }
  }

  User? get currentUser => _initialized ? FirebaseAuth.instance.currentUser : null;

  Future<String?> getIdToken() async {
    if (!_initialized) return null;
    return await FirebaseAuth.instance.currentUser?.getIdToken();
  }

  Future<User?> signInWithEmail(String email, String password) async {
    if (!_initialized) throw StateError('Firebase is not configured. Use Guest Mode or add google-services.json.');
    final cred = await FirebaseAuth.instance.signInWithEmailAndPassword(email: email, password: password);
    return cred.user;
  }

  Future<User?> registerWithEmail(String email, String password) async {
    if (!_initialized) throw StateError('Firebase is not configured.');
    final cred = await FirebaseAuth.instance.createUserWithEmailAndPassword(email: email, password: password);
    return cred.user;
  }

  Future<void> sendPasswordReset(String email) async {
    if (!_initialized) throw StateError('Firebase is not configured.');
    await FirebaseAuth.instance.sendPasswordResetEmail(email: email);
  }

  Future<User?> signInWithGoogle() async {
    if (!_initialized) throw StateError('Firebase is not configured.');
    final googleUser = await GoogleSignIn().signIn();
    if (googleUser == null) return null;
    final googleAuth = await googleUser.authentication;
    final cred = GoogleAuthProvider.credential(
      accessToken: googleAuth.accessToken,
      idToken: googleAuth.idToken,
    );
    final result = await FirebaseAuth.instance.signInWithCredential(cred);
    return result.user;
  }

  Future<void> signOut() async {
    if (!_initialized) return;
    await FirebaseAuth.instance.signOut();
  }

  Future<void> syncScanToCloud(ScanResult scan, {bool uploadImage = false}) async {
    final user = currentUser;
    if (!_initialized || user == null) return;

    String? remoteImageUrl;
    if (uploadImage && scan.imagePath != null && File(scan.imagePath!).existsSync()) {
      final ref = FirebaseStorage.instance.ref('users/${user.uid}/scans/${scan.id}.jpg');
      await ref.putFile(File(scan.imagePath!));
      remoteImageUrl = await ref.getDownloadURL();
    }

    final payload = scan.toHistoryPayload();
    if (remoteImageUrl != null) {
      payload['image_path_or_url'] = remoteImageUrl;
    }

    await FirebaseFirestore.instance
        .collection('users')
        .doc(user.uid)
        .collection('scan_history')
        .doc(scan.id)
        .set(payload);
  }

  Future<void> deleteUserCloudData() async {
    final user = currentUser;
    if (!_initialized || user == null) return;
    final col = FirebaseFirestore.instance.collection('users').doc(user.uid).collection('scan_history');
    final snap = await col.get();
    for (final doc in snap.docs) {
      await doc.reference.delete();
    }
  }
}
