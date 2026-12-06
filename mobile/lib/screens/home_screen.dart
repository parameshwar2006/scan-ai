import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../core/constants/botanical_data.dart';
import '../core/l10n/app_localizations.dart';
import '../core/theme/app_theme.dart';
import '../providers/app_state_provider.dart';
import 'analysis_result_screen.dart';
import 'assistant_screen.dart';

class HomeScreen extends StatelessWidget {
  final VoidCallback onOpenScanner;
  const HomeScreen({super.key, required this.onOpenScanner});

  Future<void> _pickAndAnalyze(BuildContext context) async {
    final picker = ImagePicker();
    final picked = await picker.pickImage(source: ImageSource.gallery, imageQuality: 92);
    if (picked == null || !context.mounted) return;

    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (_) => const Center(child: CircularProgressIndicator()),
    );

    try {
      final results = await context.read<AppStateProvider>().analyzeLeafImage(picked.path);
      if (!context.mounted) return;
      Navigator.of(context).pop();
      Navigator.of(context).push(
        MaterialPageRoute(builder: (_) => AnalysisResultScreen(results: results)),
      );
    } catch (e) {
      if (!context.mounted) return;
      Navigator.of(context).pop();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Analysis unavailable: $e'), backgroundColor: AppTheme.statusRed),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final state = context.watch<AppStateProvider>();
    final scans = state.history;

    final healthyCount = scans.where((s) => s.healthStatus == 'GREEN').length;
    final possibleCount = scans.where((s) => s.healthStatus == 'ORANGE').length;
    final unhealthyCount = scans.where((s) => s.healthStatus == 'RED').length;
    final unknownCount = scans.where((s) => s.healthStatus == 'GREY').length;

    return Scaffold(
      appBar: AppBar(
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(l10n.t('app_name'), style: const TextStyle(fontWeight: FontWeight.bold)),
            Text(l10n.t('tagline'), style: const TextStyle(fontSize: 12, color: AppTheme.leafGreen)),
          ],
        ),
        actions: [
          IconButton(
            tooltip: l10n.t('ask_assistant'),
            icon: const Icon(Icons.smart_toy_outlined),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => const AssistantScreen()),
            ),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 96),
        children: [
          // Primary CTA Card
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              gradient: const LinearGradient(
                colors: [AppTheme.forestGreen, AppTheme.leafGreen],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              borderRadius: BorderRadius.circular(22),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Hello, ${state.userDisplayName}',
                  style: const TextStyle(color: Colors.white70, fontSize: 13),
                ),
                const SizedBox(height: 6),
                const Text(
                  'Check Your Plant Health in Seconds',
                  style: TextStyle(color: Colors.white, fontSize: 20, fontWeight: FontWeight.bold),
                ),
                const SizedBox(height: 16),
                Row(
                  children: [
                    Expanded(
                      child: ElevatedButton.icon(
                        style: ElevatedButton.styleFrom(
                          backgroundColor: Colors.white,
                          foregroundColor: AppTheme.forestGreen,
                        ),
                        onPressed: onOpenScanner,
                        icon: const Icon(Icons.camera_alt_rounded),
                        label: Text(l10n.t('scan_leaf')),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: OutlinedButton.icon(
                        style: OutlinedButton.styleFrom(
                          foregroundColor: Colors.white,
                          side: const BorderSide(color: Colors.white70),
                        ),
                        onPressed: () => _pickAndAnalyze(context),
                        icon: const Icon(Icons.photo_library_outlined),
                        label: Text(l10n.t('upload_image')),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),

          // Plant Health Statistics + Chart
          Text(l10n.t('health_stats'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
          const SizedBox(height: 10),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceAround,
                    children: [
                      _StatChip(label: 'Healthy', count: healthyCount, color: AppTheme.statusGreen),
                      _StatChip(label: 'Possible', count: possibleCount, color: AppTheme.statusOrange),
                      _StatChip(label: 'Unhealthy', count: unhealthyCount, color: AppTheme.statusRed),
                      _StatChip(label: 'Unknown', count: unknownCount, color: AppTheme.statusGrey),
                    ],
                  ),
                  if (scans.isNotEmpty) ...[
                    const SizedBox(height: 16),
                    SizedBox(
                      height: 110,
                      child: BarChart(
                        BarChartData(
                          borderData: FlBorderData(show: false),
                          titlesData: const FlTitlesData(show: false),
                          gridData: const FlGridData(show: false),
                          barGroups: [
                            BarChartGroupData(x: 0, barRods: [BarChartRodData(toY: healthyCount.toDouble(), color: AppTheme.statusGreen, width: 18)]),
                            BarChartGroupData(x: 1, barRods: [BarChartRodData(toY: possibleCount.toDouble(), color: AppTheme.statusOrange, width: 18)]),
                            BarChartGroupData(x: 2, barRods: [BarChartRodData(toY: unhealthyCount.toDouble(), color: AppTheme.statusRed, width: 18)]),
                            BarChartGroupData(x: 3, barRods: [BarChartRodData(toY: unknownCount.toDouble(), color: AppTheme.statusGrey, width: 18)]),
                          ],
                        ),
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ),
          const SizedBox(height: 20),

          // Recent Scans
          Text(l10n.t('recent_scans'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          if (scans.isEmpty)
            const Card(
              child: Padding(
                padding: EdgeInsets.all(18),
                child: Text('No scans yet. Tap Scan Leaf or Upload Image to analyze your first plant leaf.'),
              ),
            )
          else
            ...scans.take(4).map(
                  (scan) => Card(
                    child: ListTile(
                      leading: CircleAvatar(
                        backgroundColor: AppTheme.healthColor(scan.healthStatus).withOpacity(0.15),
                        child: Icon(AppTheme.healthIcon(scan.healthStatus), color: AppTheme.healthColor(scan.healthStatus)),
                      ),
                      title: Text('${scan.plantName} • ${scan.diseaseName}', style: const TextStyle(fontWeight: FontWeight.w600)),
                      subtitle: Text('${scan.healthLabel} (${scan.confidencePercentage}%)'),
                      trailing: const Icon(Icons.chevron_right_rounded),
                      onTap: () => Navigator.of(context).push(
                        MaterialPageRoute(builder: (_) => AnalysisResultScreen(results: [scan])),
                      ),
                    ),
                  ),
                ),

          const SizedBox(height: 20),
          Text(l10n.t('care_tips'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          Card(
            child: ListTile(
              leading: const Icon(Icons.water_drop_outlined, color: AppTheme.forestGreen),
              title: const Text('Water at the root zone early in the morning'),
              subtitle: const Text('Keeping leaves dry reduces fungal and bacterial disease spread.'),
              trailing: TextButton(
                onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const AssistantScreen())),
                child: const Text('Ask AI'),
              ),
            ),
          ),

          const SizedBox(height: 20),
          Text(l10n.t('supported_plants'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: BotanicalData.supportedPlants
                .map(
                  (p) => Chip(
                    avatar: const Icon(Icons.spa_outlined, size: 16, color: AppTheme.forestGreen),
                    label: Text(p.plantName),
                  ),
                )
                .toList(),
          ),
        ],
      ),
    );
  }
}

class _StatChip extends StatelessWidget {
  final String label;
  final int count;
  final Color color;
  const _StatChip({required this.label, required this.count, required this.color});

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Text('$count', style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold, color: color)),
        Text(label, style: const TextStyle(fontSize: 12)),
      ],
    );
  }
}
