import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/constants/botanical_data.dart';
import '../core/theme/app_theme.dart';
import '../providers/app_state_provider.dart';

class AssistantScreen extends StatefulWidget {
  final String? initialPlant;
  final String? initialDisease;
  const AssistantScreen({super.key, this.initialPlant, this.initialDisease});

  @override
  State<AssistantScreen> createState() => _AssistantScreenState();
}

class _AssistantScreenState extends State<AssistantScreen> {
  final TextEditingController _ctrl = TextEditingController();
  final List<({bool isUser, String text})> _messages = [];
  bool _sending = false;

  @override
  void initState() {
    super.initState();
    final intro = widget.initialPlant != null
        ? 'Ask me anything about ${widget.initialPlant} (${widget.initialDisease ?? "plant care"})!'
        : 'Hello! I am the LeafScan AI Plant Assistant. Ask about plant diseases, care, prevention, or edibility.';
    _messages.add((isUser: false, text: intro));
  }

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  Future<void> _send() async {
    final text = _ctrl.text.trim();
    if (text.isEmpty || _sending) return;
    _ctrl.clear();
    setState(() {
      _messages.add((isUser: true, text: text));
      _sending = true;
    });

    try {
      final state = context.read<AppStateProvider>();
      final res = await state.api.chatAssistant(
        message: text,
        plantName: widget.initialPlant,
        diseaseName: widget.initialDisease,
        language: state.locale.languageCode,
      );
      setState(() {
        _messages.add((isUser: false, text: '${res['reply']}\n\nNote: ${res['disclaimer']}'));
      });
    } catch (_) {
      // Offline verified-KB fallback
      final reply = _offlineKbAnswer(text);
      setState(() => _messages.add((isUser: false, text: reply)));
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  String _offlineKbAnswer(String q) {
    final low = q.toLowerCase();
    for (final p in BotanicalData.supportedPlants) {
      if (low.contains(p.id) || low.contains(p.plantName.toLowerCase())) {
        return '${p.plantName} (${p.scientificName})\n'
            'Edibility: ${p.edibilityCategory}. ${p.edibilityNotes}\n'
            'Care: ${p.careSummary}\n\n'
            'Disclaimer: Never consume a plant based solely on camera analysis.';
      }
    }
    for (final d in BotanicalData.diseases.values) {
      if (low.contains(d.diseaseName.toLowerCase()) || low.contains(d.id.replaceAll('_', ' '))) {
        return '${d.diseaseName} (${d.healthLabel}):\n'
            'Symptoms: ${d.visibleSymptoms.join("; ")}\n'
            'Care: ${d.treatmentRecommendations.join("; ")}\n'
            'Prevention: ${d.preventionMethods.join("; ")}';
      }
    }
    return 'Offline Reference: Ask about supported crops (Tomato, Potato, Apple, Mango, Banana, Grape, Rice, Wheat, Maize, Chilli, Cotton, Lemon, Strawberry, Pepper, Cucumber) or diseases like Early Blight, Late Blight, Powdery Mildew, or Leaf Rust.';
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('AI Plant Assistant')),
      body: Column(
        children: [
          Expanded(
            child: ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: _messages.length,
              itemBuilder: (_, i) {
                final m = _messages[i];
                return Align(
                  alignment: m.isUser ? Alignment.centerRight : Alignment.centerLeft,
                  child: Container(
                    margin: const EdgeInsets.only(bottom: 10),
                    padding: const EdgeInsets.all(12),
                    constraints: const BoxConstraints(maxWidth: 310),
                    decoration: BoxDecoration(
                      color: m.isUser ? AppTheme.forestGreen : AppTheme.mintSurface,
                      borderRadius: BorderRadius.circular(14),
                    ),
                    child: Text(
                      m.text,
                      style: TextStyle(color: m.isUser ? Colors.white : Colors.black87),
                    ),
                  ),
                );
              },
            ),
          ),
          SafeArea(
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _ctrl,
                      decoration: const InputDecoration(
                        hintText: 'Ask about symptoms, care, or edibility...',
                        border: OutlineInputBorder(),
                      ),
                      onSubmitted: (_) => _send(),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton.filled(
                    onPressed: _sending ? null : _send,
                    icon: const Icon(Icons.send_rounded),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
