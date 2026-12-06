import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';

import '../core/theme/app_theme.dart';
import '../providers/app_state_provider.dart';
import '../services/pdf_service.dart';
import 'analysis_result_screen.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  String _search = '';
  String _statusFilter = 'ALL';
  final PdfService _pdfService = PdfService();

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final filtered = state.history.where((item) {
      final matchesStatus = _statusFilter == 'ALL' || item.healthStatus == _statusFilter;
      final q = _search.toLowerCase();
      final matchesSearch = q.isEmpty ||
          item.plantName.toLowerCase().contains(q) ||
          item.diseaseName.toLowerCase().contains(q);
      return matchesStatus && matchesSearch;
    }).toList();

    return Scaffold(
      appBar: AppBar(
        title: const Text('Scan History'),
        actions: [
          IconButton(
            tooltip: 'Sync Pending Scans',
            icon: state.isSyncing
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.cloud_sync_outlined),
            onPressed: state.isSyncing ? null : () => state.syncPendingScans(),
          ),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
            child: TextField(
              decoration: const InputDecoration(
                hintText: 'Search plant or disease...',
                prefixIcon: Icon(Icons.search),
                border: OutlineInputBorder(),
              ),
              onChanged: (v) => setState(() => _search = v),
            ),
          ),
          SizedBox(
            height: 40,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 16),
              children: ['ALL', 'GREEN', 'ORANGE', 'RED', 'GREY']
                  .map(
                    (s) => Padding(
                      padding: const EdgeInsets.only(right: 8),
                      child: ChoiceChip(
                        label: Text(s),
                        selected: _statusFilter == s,
                        onSelected: (_) => setState(() => _statusFilter = s),
                      ),
                    ),
                  )
                  .toList(),
            ),
          ),
          const SizedBox(height: 8),
          Expanded(
            child: filtered.isEmpty
                ? const Center(child: Text('No matching scans found.'))
                : ListView.builder(
                    padding: const EdgeInsets.fromLTRB(16, 4, 16, 90),
                    itemCount: filtered.length,
                    itemBuilder: (context, index) {
                      final scan = filtered[index];
                      final color = AppTheme.healthColor(scan.healthStatus);
                      String formattedDate = scan.scanTimestamp;
                      try {
                        formattedDate = DateFormat.yMMMd().add_jm().format(DateTime.parse(scan.scanTimestamp).toLocal());
                      } catch (_) {}

                      return Card(
                        child: ListTile(
                          leading: CircleAvatar(
                            backgroundColor: color.withOpacity(0.15),
                            child: Icon(AppTheme.healthIcon(scan.healthStatus), color: color),
                          ),
                          title: Text('${scan.plantName} – ${scan.diseaseName}'),
                          subtitle: Text('${scan.healthLabel} (${scan.confidencePercentage}%)\n$formattedDate'),
                          isThreeLine: true,
                          trailing: PopupMenuButton<String>(
                            onSelected: (val) async {
                              if (val == 'share') {
                                await _pdfService.sharePdfReport(scan);
                              } else if (val == 'delete') {
                                await state.deleteScan(scan.id);
                              }
                            },
                            itemBuilder: (_) => const [
                              PopupMenuItem(value: 'share', child: Text('Share PDF')),
                              PopupMenuItem(value: 'delete', child: Text('Delete')),
                            ],
                          ),
                          onTap: () => Navigator.of(context).push(
                            MaterialPageRoute(builder: (_) => AnalysisResultScreen(results: [scan])),
                          ),
                        ),
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }
}
