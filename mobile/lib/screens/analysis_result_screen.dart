import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/l10n/app_localizations.dart';
import '../core/theme/app_theme.dart';
import '../models/scan_result.dart';
import '../providers/app_state_provider.dart';
import '../services/pdf_service.dart';
import '../services/tts_service.dart';
import 'assistant_screen.dart';
import 'scanner_screen.dart';

class AnalysisResultScreen extends StatefulWidget {
  final List<ScanResult> results;
  const AnalysisResultScreen({super.key, required this.results});

  @override
  State<AnalysisResultScreen> createState() => _AnalysisResultScreenState();
}

class _AnalysisResultScreenState extends State<AnalysisResultScreen> {
  int _selectedLeaf = 0;
  bool _showGradCam = false;
  final PdfService _pdfService = PdfService();
  final TtsService _ttsService = TtsService();

  @override
  void dispose() {
    _ttsService.stop();
    super.dispose();
  }

  Future<void> _submitFeedback(ScanResult scan) async {
    final plantCtrl = TextEditingController();
    final diseaseCtrl = TextEditingController();
    final notesCtrl = TextEditingController();

    final submitted = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Report Incorrect Prediction'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(controller: plantCtrl, decoration: const InputDecoration(labelText: 'Actual Plant Name')),
            TextField(controller: diseaseCtrl, decoration: const InputDecoration(labelText: 'Actual Disease / Healthy')),
            TextField(controller: notesCtrl, decoration: const InputDecoration(labelText: 'Comments (optional)')),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          ElevatedButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Submit')),
        ],
      ),
    );

    if (submitted == true && mounted) {
      try {
        final state = context.read<AppStateProvider>();
        final token = await state.firebase.getIdToken();
        await state.api.submitFeedback(
          predictedLabel: '${scan.plantName} - ${scan.diseaseName}',
          correctedPlant: plantCtrl.text.trim(),
          correctedDisease: diseaseCtrl.text.trim(),
          confidenceScore: scan.confidenceScore,
          comments: notesCtrl.text.trim(),
          idToken: token,
        );
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Feedback recorded. Thank you!')));
        }
      } catch (e) {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Could not send feedback: $e')));
        }
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final state = context.watch<AppStateProvider>();
    final scan = widget.results[_selectedLeaf];
    final statusColor = AppTheme.healthColor(scan.healthStatus);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Analysis Report'),
        actions: [
          IconButton(
            tooltip: 'Read Aloud',
            icon: const Icon(Icons.volume_up_rounded),
            onPressed: () => _ttsService.speakResult(scan, state.locale.languageCode),
          ),
          IconButton(
            tooltip: 'Report Incorrect Prediction',
            icon: const Icon(Icons.flag_outlined),
            onPressed: () => _submitFeedback(scan),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (widget.results.length > 1) ...[
            SizedBox(
              height: 44,
              child: ListView.separated(
                scrollDirection: Axis.horizontal,
                itemCount: widget.results.length,
                separatorBuilder: (_, __) => const SizedBox(width: 8),
                itemBuilder: (_, i) => ChoiceChip(
                  label: Text('Leaf ${i + 1}: ${widget.results[i].plantName}'),
                  selected: _selectedLeaf == i,
                  onSelected: (_) => setState(() => _selectedLeaf = i),
                ),
              ),
            ),
            const SizedBox(height: 12),
          ],

          // Captured Image + Grad-CAM Toggle
          if (scan.imagePath != null && File(scan.imagePath!).existsSync())
            Card(
              clipBehavior: Clip.antiAlias,
              child: Column(
                children: [
                  SizedBox(
                    height: 220,
                    width: double.infinity,
                    child: _showGradCam && scan.gradcamBase64 != null
                        ? Image.memory(base64Decode(scan.gradcamBase64!), fit: BoxFit.cover)
                        : Image.file(File(scan.imagePath!), fit: BoxFit.cover),
                  ),
                  if (scan.gradcamBase64 != null)
                    SwitchListTile(
                      title: const Text('Show Grad-CAM Disease Heatmap', style: TextStyle(fontSize: 13)),
                      value: _showGradCam,
                      onChanged: (v) => setState(() => _showGradCam = v),
                    ),
                ],
              ),
            ),
          const SizedBox(height: 12),

          // Health Status Banner (Color + Icon + Text for accessibility)
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: statusColor.withOpacity(0.12),
              borderRadius: BorderRadius.circular(18),
              border: Border.all(color: statusColor, width: 1.5),
            ),
            child: Row(
              children: [
                Icon(AppTheme.healthIcon(scan.healthStatus), color: statusColor, size: 36),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '${scan.healthStatus} – ${scan.healthLabel}',
                        style: TextStyle(color: statusColor, fontWeight: FontWeight.bold, fontSize: 17),
                      ),
                      Text(scan.diseaseName, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600)),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),

          // Identification & Confidence Card
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _kvRow('Plant Name', scan.plantName),
                  _kvRow('Scientific Name', scan.scientificName),
                  if (scan.severitySupported && scan.severity != null)
                    _kvRow('Disease Severity', scan.severity!),
                  const SizedBox(height: 8),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text('AI Confidence', style: TextStyle(fontWeight: FontWeight.w600)),
                      Text('${scan.confidencePercentage}%', style: const TextStyle(fontWeight: FontWeight.bold)),
                    ],
                  ),
                  const SizedBox(height: 6),
                  LinearProgressIndicator(
                    value: scan.confidenceScore.clamp(0.0, 1.0),
                    minHeight: 8,
                    borderRadius: BorderRadius.circular(6),
                    color: statusColor,
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),

          // Edibility & Suitability Checker Card
          Card(
            color: Colors.amber.shade50,
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Row(
                    children: [
                      Icon(Icons.restaurant_menu_rounded, color: Colors.deepOrange),
                      SizedBox(width: 8),
                      Text(
                        'Edibility & Suitability Checker',
                        style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15, color: Colors.black87),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Text('Category: ${scan.edibilityInfo.category}', style: const TextStyle(fontWeight: FontWeight.w600, color: Colors.black87)),
                  Text('Visible Damage: ${scan.edibilityInfo.visibleDamageDetected ? "Yes" : "No"}', style: const TextStyle(color: Colors.black87)),
                  Text('Further Inspection Required: ${scan.edibilityInfo.furtherInspectionRequired ? "Yes" : "No"}', style: const TextStyle(color: Colors.black87)),
                  const SizedBox(height: 6),
                  Text(scan.edibilityInfo.consumptionSuitability, style: const TextStyle(color: Colors.black87)),
                  const Divider(height: 16),
                  Text(
                    l10n.t('edibility_warning'),
                    style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: Colors.deepOrange),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),

          _bulletCard('Visible Symptoms', Icons.visibility_outlined, scan.visibleSymptoms),
          _bulletCard('Possible Causes', Icons.science_outlined, scan.possibleCauses),
          _bulletCard('Treatment Recommendations', Icons.medical_services_outlined, scan.treatmentRecommendations),
          _bulletCard('Prevention Methods', Icons.shield_outlined, scan.preventionMethods),
          _bulletCard('Environmental Factors', Icons.wb_sunny_outlined, scan.environmentalFactors),

          const SizedBox(height: 12),
          // Action buttons
          Wrap(
            spacing: 10,
            runSpacing: 10,
            children: [
              ElevatedButton.icon(
                onPressed: () async {
                  await state.saveScanResult(scan);
                  if (mounted) {
                    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Report saved to history.')));
                  }
                },
                icon: const Icon(Icons.save_alt_rounded),
                label: Text(l10n.t('save_report')),
              ),
              OutlinedButton.icon(
                onPressed: () => _pdfService.printOrSavePdf(scan),
                icon: const Icon(Icons.picture_as_pdf_outlined),
                label: Text(l10n.t('download_pdf')),
              ),
              OutlinedButton.icon(
                onPressed: () => _pdfService.sharePdfReport(scan),
                icon: const Icon(Icons.share_outlined),
                label: Text(l10n.t('share_report')),
              ),
              OutlinedButton.icon(
                onPressed: () => Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => AssistantScreen(initialPlant: scan.plantName, initialDisease: scan.diseaseName),
                  ),
                ),
                icon: const Icon(Icons.smart_toy_outlined),
                label: Text(l10n.t('ask_assistant')),
              ),
              TextButton.icon(
                onPressed: () => Navigator.of(context).pushReplacement(
                  MaterialPageRoute(builder: (_) => const ScannerScreen()),
                ),
                icon: const Icon(Icons.camera_alt_outlined),
                label: Text(l10n.t('scan_again')),
              ),
            ],
          ),
          const SizedBox(height: 24),
        ],
      ),
    );
  }

  Widget _kvRow(String k, String v) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(k, style: const TextStyle(color: Colors.grey)),
          Flexible(child: Text(v, textAlign: TextAlign.end, style: const TextStyle(fontWeight: FontWeight.w600))),
        ],
      ),
    );
  }

  Widget _bulletCard(String title, IconData icon, List<String> items) {
    if (items.isEmpty) return const SizedBox.shrink();
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(icon, size: 20, color: AppTheme.forestGreen),
                const SizedBox(width: 8),
                Text(title, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
              ],
            ),
            const SizedBox(height: 8),
            ...items.map(
              (item) => Padding(
                padding: const EdgeInsets.only(bottom: 4),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('• ', style: TextStyle(fontWeight: FontWeight.bold)),
                    Expanded(child: Text(item)),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
