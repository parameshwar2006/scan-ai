import 'package:flutter/material.dart';

import '../core/constants/botanical_data.dart';
import '../core/theme/app_theme.dart';

class LibraryScreen extends StatefulWidget {
  const LibraryScreen({super.key});

  @override
  State<LibraryScreen> createState() => _LibraryScreenState();
}

class _LibraryScreenState extends State<LibraryScreen> with SingleTickerProviderStateMixin {
  late final TabController _tabCtrl;

  @override
  void initState() {
    super.initState();
    _tabCtrl = TabController(length: 2, vsync: this);
  }

  @override
  void dispose() {
    _tabCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final diseases = BotanicalData.diseases.values.toList();

    return Scaffold(
      appBar: AppBar(
        title: const Text('Plant & Disease Library'),
        bottom: TabBar(
          controller: _tabCtrl,
          tabs: const [
            Tab(text: 'Diseases'),
            Tab(text: 'Supported Plants'),
          ],
        ),
      ),
      body: TabBarView(
        controller: _tabCtrl,
        children: [
          ListView.builder(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 90),
            itemCount: diseases.length,
            itemBuilder: (context, index) {
              final d = diseases[index];
              final color = AppTheme.healthColor(d.healthStatus);
              return Card(
                child: ExpansionTile(
                  leading: Icon(AppTheme.healthIcon(d.healthStatus), color: color),
                  title: Text(d.diseaseName, style: const TextStyle(fontWeight: FontWeight.bold)),
                  subtitle: Text('${d.healthStatus} • ${d.healthLabel}'),
                  childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 14),
                  children: [
                    _section('Symptoms', d.visibleSymptoms),
                    _section('Possible Causes', d.possibleCauses),
                    _section('Prevention', d.preventionMethods),
                  ],
                ),
              );
            },
          ),
          ListView.builder(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 90),
            itemCount: BotanicalData.supportedPlants.length,
            itemBuilder: (context, index) {
              final p = BotanicalData.supportedPlants[index];
              return Card(
                child: ExpansionTile(
                  leading: const Icon(Icons.eco_rounded, color: AppTheme.forestGreen),
                  title: Text(p.plantName, style: const TextStyle(fontWeight: FontWeight.bold)),
                  subtitle: Text(p.scientificName, style: const TextStyle(fontStyle: FontStyle.italic)),
                  childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 14),
                  children: [
                    Align(
                      alignment: Alignment.centerLeft,
                      child: Text('Edibility: ${p.edibilityCategory}', style: const TextStyle(fontWeight: FontWeight.w600)),
                    ),
                    const SizedBox(height: 4),
                    Text(p.edibilityNotes),
                    const SizedBox(height: 8),
                    Text('Care Summary: ${p.careSummary}'),
                  ],
                ),
              );
            },
          ),
        ],
      ),
    );
  }

  Widget _section(String title, List<String> items) {
    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
          ...items.map((e) => Text('• $e', style: const TextStyle(fontSize: 13))),
        ],
      ),
    );
  }
}
