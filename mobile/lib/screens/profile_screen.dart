import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/l10n/app_localizations.dart';
import '../core/theme/app_theme.dart';
import '../providers/app_state_provider.dart';
import 'auth_screen.dart';

class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key});

  Future<void> _addReminderDialog(BuildContext context, AppStateProvider state) async {
    final plantCtrl = TextEditingController();
    final taskCtrl = TextEditingController(text: 'Check leaf health & water root zone');
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('New Plant Care Reminder'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(controller: plantCtrl, decoration: const InputDecoration(labelText: 'Plant Name')),
            TextField(controller: taskCtrl, decoration: const InputDecoration(labelText: 'Reminder Note')),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          ElevatedButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Save')),
        ],
      ),
    );
    if (ok == true) {
      await state.addCareReminder(
        taskCtrl.text.trim(),
        plantCtrl.text.trim().isEmpty ? 'My Plant' : plantCtrl.text.trim(),
        DateTime.now().add(const Duration(days: 1)),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final state = context.watch<AppStateProvider>();

    return Scaffold(
      appBar: AppBar(title: Text(l10n.t('profile'))),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 96),
        children: [
          Card(
            child: ListTile(
              leading: const CircleAvatar(
                backgroundColor: AppTheme.mintSurface,
                child: Icon(Icons.person_rounded, color: AppTheme.forestGreen),
              ),
              title: Text(state.userDisplayName, style: const TextStyle(fontWeight: FontWeight.bold)),
              subtitle: Text(state.isGuest ? 'Guest Mode (Local SQLite)' : 'Authenticated Account'),
              trailing: TextButton(
                onPressed: () async {
                  await state.signOut();
                  if (context.mounted) {
                    Navigator.of(context).pushAndRemoveUntil(
                      MaterialPageRoute(builder: (_) => const AuthScreen()),
                      (_) => false,
                    );
                  }
                },
                child: const Text('Sign Out'),
              ),
            ),
          ),
          const SizedBox(height: 12),

          Card(
            child: Column(
              children: [
                SwitchListTile(
                  title: Text(l10n.t('dark_mode')),
                  value: state.themeMode == ThemeMode.dark,
                  onChanged: state.setDarkMode,
                ),
                ListTile(
                  title: Text(l10n.t('language')),
                  trailing: DropdownButton<String>(
                    value: state.locale.languageCode,
                    underline: const SizedBox.shrink(),
                    items: AppLocalizations.languageNames.entries
                        .map((e) => DropdownMenuItem(value: e.key, child: Text(e.value)))
                        .toList(),
                    onChanged: (v) {
                      if (v != null) state.setLocale(v);
                    },
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('${l10n.t('confidence_threshold')}: ${(state.confidenceThreshold * 100).round()}%'),
                      Slider(
                        value: state.confidenceThreshold,
                        min: 0.40,
                        max: 0.90,
                        divisions: 10,
                        onChanged: state.setConfidenceThreshold,
                      ),
                    ],
                  ),
                ),
                SwitchListTile(
                  title: const Text('Plant Care Notifications'),
                  value: state.notificationsEnabled,
                  onChanged: state.setNotificationsEnabled,
                ),
                SwitchListTile(
                  title: const Text('Allow Cloud Image Upload'),
                  subtitle: const Text('Required only if you want scan photos backed up to Firebase Storage.'),
                  value: state.uploadConsentGranted,
                  onChanged: state.setUploadConsent,
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),

          Card(
            child: Column(
              children: [
                ListTile(
                  title: const Text('Plant Care Reminders', style: TextStyle(fontWeight: FontWeight.bold)),
                  trailing: IconButton(
                    icon: const Icon(Icons.add_alert_outlined),
                    onPressed: () => _addReminderDialog(context, state),
                  ),
                ),
                if (state.reminders.isEmpty)
                  const Padding(
                    padding: EdgeInsets.only(bottom: 14),
                    child: Text('No reminders scheduled.'),
                  )
                else
                  ...state.reminders.map(
                    (r) => ListTile(
                      leading: const Icon(Icons.alarm_on_outlined, color: AppTheme.forestGreen),
                      title: Text('${r['plant_name']}: ${r['title']}'),
                      trailing: IconButton(
                        icon: const Icon(Icons.delete_outline),
                        onPressed: () => state.deleteReminder(r['id'] as int),
                      ),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 12),

          Card(
            child: Column(
              children: [
                ListTile(
                  leading: const Icon(Icons.privacy_tip_outlined),
                  title: const Text('Privacy Policy'),
                  subtitle: const Text('Camera images are never uploaded without your explicit consent.'),
                  onTap: () => showDialog(
                    context: context,
                    builder: (_) => const AlertDialog(
                      title: Text('Privacy Policy'),
                      content: Text(
                        'LeafScan AI requests camera permission only for leaf scanning and storage permission '
                        'only when selecting gallery images. You can delete all local and cloud scan history anytime.',
                      ),
                    ),
                  ),
                ),
                ListTile(
                  leading: const Icon(Icons.delete_forever_outlined, color: AppTheme.statusRed),
                  title: const Text('Delete All My Data', style: TextStyle(color: AppTheme.statusRed)),
                  onTap: () async {
                    await state.deleteAllUserData();
                    if (context.mounted) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(content: Text('All local and cloud scan history deleted.')),
                      );
                    }
                  },
                ),
                const ListTile(
                  leading: Icon(Icons.info_outline),
                  title: Text('About LeafScan AI'),
                  subtitle: Text('Version 1.0.0 • MobileNetV3 + TensorFlow Lite + FastAPI'),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
