import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/theme/app_theme.dart';
import '../providers/app_state_provider.dart';
import 'auth_screen.dart';
import 'main_shell.dart';
import 'onboarding_screen.dart';

class SplashScreen extends StatefulWidget {
  const SplashScreen({super.key});

  @override
  State<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends State<SplashScreen> with SingleTickerProviderStateMixin {
  late final AnimationController _controller;
  late final Animation<double> _scaleAnim;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(vsync: this, duration: const Duration(milliseconds: 1100))..forward();
    _scaleAnim = CurvedAnimation(parent: _controller, curve: Curves.easeOutBack);
    _boot();
  }

  Future<void> _boot() async {
    final state = context.read<AppStateProvider>();
    await Future.wait([
      state.initialize(),
      Future.delayed(const Duration(milliseconds: 1600)),
    ]);
    if (!mounted) return;

    Widget next;
    if (!state.onboardingSeen) {
      next = const OnboardingScreen();
    } else if (!state.isAuthenticated) {
      next = const AuthScreen();
    } else {
      next = const MainShell();
    }
    Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => next));
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Container(
        width: double.infinity,
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [AppTheme.forestGreen, AppTheme.leafGreen],
          ),
        ),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            ScaleTransition(
              scale: _scaleAnim,
              child: Container(
                padding: const EdgeInsets.all(24),
                decoration: BoxDecoration(
                  color: Colors.white.withOpacity(0.16),
                  shape: BoxShape.circle,
                ),
                child: const Icon(Icons.eco_rounded, size: 76, color: Colors.white),
              ),
            ),
            const SizedBox(height: 20),
            const Text(
              'LeafScan AI',
              style: TextStyle(fontSize: 32, fontWeight: FontWeight.bold, color: Colors.white),
            ),
            const SizedBox(height: 8),
            const Text(
              'Scan. Detect. Protect.',
              style: TextStyle(fontSize: 16, color: Colors.white70, letterSpacing: 1.1),
            ),
          ],
        ),
      ),
    );
  }
}
