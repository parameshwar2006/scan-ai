import 'dart:convert';
import 'package:http/http.dart' as http;

import '../core/constants/api_config.dart';
import '../models/scan_result.dart';

class ApiService {
  final String baseUrl;
  ApiService({this.baseUrl = ApiConfig.baseUrl});

  Future<bool> checkHealth() async {
    try {
      final res = await http
          .get(Uri.parse('$baseUrl/health'))
          .timeout(const Duration(seconds: 4));
      return res.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  Future<List<ScanResult>> predictLeaf(
    String imagePath, {
    String? idToken,
    double confidenceThreshold = 0.65,
    bool multiLeaf = false,
  }) async {
    final uri = Uri.parse(
      '$baseUrl/predict?confidence_threshold=$confidenceThreshold&multi_leaf=$multiLeaf&include_gradcam=true',
    );
    final req = http.MultipartRequest('POST', uri);
    if (idToken != null && idToken.isNotEmpty) {
      req.headers['Authorization'] = 'Bearer $idToken';
    }
    req.files.add(await http.MultipartFile.fromPath('file', imagePath));

    final streamed = await req.send().timeout(const Duration(seconds: 25));
    final body = await streamed.stream.bytesToString();

    if (streamed.statusCode != 200) {
      final detail = _extractError(body);
      throw Exception('API Error (${streamed.statusCode}): $detail');
    }

    final decoded = jsonDecode(body) as Map<String, dynamic>;
    final list = (decoded['results'] as List<dynamic>)
        .map((e) => ScanResult.fromApiJson(e as Map<String, dynamic>, imagePath: imagePath))
        .toList();
    return list;
  }

  Future<void> saveHistory(ScanResult scan, {String? idToken}) async {
    final headers = {'Content-Type': 'application/json'};
    if (idToken != null && idToken.isNotEmpty) {
      headers['Authorization'] = 'Bearer $idToken';
    }
    final res = await http
        .post(
          Uri.parse('$baseUrl/history'),
          headers: headers,
          body: jsonEncode(scan.toHistoryPayload()),
        )
        .timeout(const Duration(seconds: 10));
    if (res.statusCode >= 400) {
      throw Exception('Failed to sync history (${res.statusCode})');
    }
  }

  Future<void> submitFeedback({
    required String predictedLabel,
    String? correctedPlant,
    String? correctedDisease,
    double? confidenceScore,
    String? comments,
    String? idToken,
  }) async {
    final headers = {'Content-Type': 'application/json'};
    if (idToken != null && idToken.isNotEmpty) {
      headers['Authorization'] = 'Bearer $idToken';
    }
    final res = await http
        .post(
          Uri.parse('$baseUrl/feedback'),
          headers: headers,
          body: jsonEncode({
            'predicted_label': predictedLabel,
            'corrected_plant': correctedPlant,
            'corrected_disease': correctedDisease,
            'confidence_score': confidenceScore,
            'comments': comments,
          }),
        )
        .timeout(const Duration(seconds: 10));
    if (res.statusCode >= 400) {
      throw Exception('Failed to submit feedback');
    }
  }

  Future<Map<String, dynamic>> chatAssistant({
    required String message,
    String? plantName,
    String? diseaseName,
    String language = 'en',
  }) async {
    final res = await http
        .post(
          Uri.parse('$baseUrl/assistant/chat'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'message': message,
            'plant_name': plantName,
            'disease_name': diseaseName,
            'language': language,
          }),
        )
        .timeout(const Duration(seconds: 12));
    if (res.statusCode != 200) {
      throw Exception('Assistant request failed (${res.statusCode})');
    }
    return jsonDecode(res.body) as Map<String, dynamic>;
  }

  String _extractError(String body) {
    try {
      final map = jsonDecode(body) as Map<String, dynamic>;
      return map['detail']?.toString() ?? body;
    } catch (_) {
      return body;
    }
  }
}
