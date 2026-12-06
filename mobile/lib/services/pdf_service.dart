import 'dart:io';
import 'dart:typed_data';

import 'package:path_provider/path_provider.dart';
import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;
import 'package:printing/printing.dart';
import 'package:share_plus/share_plus.dart';

import '../models/scan_result.dart';

class PdfService {
  Future<Uint8List> buildReportPdf(ScanResult scan) async {
    final doc = pw.Document();
    pw.ImageProvider? leafImg;
    if (scan.imagePath != null && File(scan.imagePath!).existsSync()) {
      leafImg = pw.MemoryImage(await File(scan.imagePath!).readAsBytes());
    }

    doc.addPage(
      pw.MultiPage(
        pageFormat: PdfPageFormat.a4,
        build: (context) => [
          pw.Header(
            level: 0,
            child: pw.Text(
              'LeafScan AI – Plant Health Analysis Report',
              style: pw.TextStyle(fontSize: 20, fontWeight: pw.FontWeight.bold, color: PdfColors.green900),
            ),
          ),
          if (leafImg != null)
            pw.Center(
              child: pw.Container(
                height: 180,
                margin: const pw.EdgeInsets.only(bottom: 12),
                child: pw.Image(leafImg, fit: pw.BoxFit.contain),
              ),
            ),
          pw.TableHelper.fromTextArray(
            headers: ['Field', 'Result'],
            data: [
              ['Plant Name', scan.plantName],
              ['Scientific Name', scan.scientificName],
              ['Health Status', '${scan.healthStatus} (${scan.healthLabel})'],
              ['Detected Condition', scan.diseaseName],
              ['AI Confidence', '${scan.confidencePercentage}%'],
              if (scan.severitySupported && scan.severity != null) ['Severity', scan.severity!],
              ['Edibility Category', scan.edibilityInfo.category],
              ['Consumption Suitability', scan.edibilityInfo.consumptionSuitability],
              ['Scan Timestamp', scan.scanTimestamp],
            ],
          ),
          pw.SizedBox(height: 12),
          _bulletSection('Visible Symptoms', scan.visibleSymptoms),
          _bulletSection('Possible Causes', scan.possibleCauses),
          _bulletSection('Treatment Recommendations', scan.treatmentRecommendations),
          _bulletSection('Prevention Methods', scan.preventionMethods),
          pw.SizedBox(height: 10),
          pw.Container(
            padding: const pw.EdgeInsets.all(8),
            decoration: pw.BoxDecoration(
              color: PdfColors.amber50,
              border: pw.Border.all(color: PdfColors.amber700),
            ),
            child: pw.Text(
              'Food Safety Disclaimer: ${scan.edibilityInfo.safetyWarning}',
              style: const pw.TextStyle(fontSize: 10),
            ),
          ),
        ],
      ),
    );
    return doc.save();
  }

  pw.Widget _bulletSection(String title, List<String> items) {
    if (items.isEmpty) return pw.SizedBox();
    return pw.Column(
      crossAxisAlignment: pw.CrossAxisAlignment.start,
      children: [
        pw.Text(title, style: pw.TextStyle(fontSize: 13, fontWeight: pw.FontWeight.bold)),
        pw.SizedBox(height: 4),
        ...items.map((item) => pw.Bullet(text: item)),
        pw.SizedBox(height: 8),
      ],
    );
  }

  Future<void> printOrSavePdf(ScanResult scan) async {
    final bytes = await buildReportPdf(scan);
    await Printing.layoutPdf(onLayout: (_) async => bytes);
  }

  Future<void> sharePdfReport(ScanResult scan) async {
    final bytes = await buildReportPdf(scan);
    final dir = await getTemporaryDirectory();
    final file = File('${dir.path}/leafscan_report_${scan.id}.pdf');
    await file.writeAsBytes(bytes);
    await Share.shareXFiles([XFile(file.path)], text: 'LeafScan AI Report: ${scan.plantName} - ${scan.diseaseName}');
  }
}
