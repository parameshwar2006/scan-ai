import 'dart:async';
import 'dart:math' as math;

import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:provider/provider.dart';

import '../core/l10n/app_localizations.dart';
import '../core/theme/app_theme.dart';
import '../providers/app_state_provider.dart';
import 'analysis_result_screen.dart';

class ScannerScreen extends StatefulWidget {
  const ScannerScreen({super.key});

  @override
  State<ScannerScreen> createState() => _ScannerScreenState();
}

class _ScannerScreenState extends State<ScannerScreen> with SingleTickerProviderStateMixin {
  CameraController? _controller;
  late final AnimationController _scanAnim;
  bool _permissionDenied = false;
  bool _torchOn = false;
  bool _autoCapture = true;
  bool _multiLeaf = false;
  bool _isAnalyzing = false;
  bool _leafReady = false;
  double _zoom = 1.0;
  double _maxZoom = 4.0;
  String _guidanceKey = 'pos_leaf';
  int _stableFrames = 0;
  DateTime _lastFrameCheck = DateTime.fromMillisecondsSinceEpoch(0);

  @override
  void initState() {
    super.initState();
    _scanAnim = AnimationController(vsync: this, duration: const Duration(seconds: 2))..repeat(reverse: true);
    _initCamera();
  }

  Future<void> _initCamera() async {
    final status = await Permission.camera.request();
    if (!status.isGranted) {
      if (mounted) setState(() => _permissionDenied = true);
      return;
    }

    final cameras = await availableCameras();
    if (cameras.isEmpty) return;
    final rear = cameras.firstWhere(
      (c) => c.lensDirection == CameraLensDirection.back,
      orElse: () => cameras.first,
    );

    final ctrl = CameraController(rear, ResolutionPreset.high, enableAudio: false, imageFormatGroup: ImageFormatGroup.yuv420);
    await ctrl.initialize();
    _maxZoom = await ctrl.getMaxZoomLevel();
    await ctrl.startImageStream(_onCameraFrame);
    if (mounted) setState(() => _controller = ctrl);
  }

  void _onCameraFrame(CameraImage frame) {
    final now = DateTime.now();
    if (now.difference(_lastFrameCheck).inMilliseconds < 650 || _isAnalyzing) return;
    _lastFrameCheck = now;

    // Fast Y-plane brightness & center edge variance heuristic from live YUV420 frame
    final yBytes = frame.planes[0].bytes;
    int sum = 0;
    int diffSum = 0;
    final step = math.max(1, yBytes.length ~/ 1500);
    for (int i = step; i < yBytes.length; i += step) {
      final v = yBytes[i];
      sum += v;
      diffSum += (v - yBytes[i - step]).abs();
    }
    final samples = yBytes.length ~/ step;
    final meanLuma = sum / math.max(1, samples);
    final meanEdge = diffSum / math.max(1, samples);

    String nextKey = 'leaf_detected';
    bool ready = false;
    if (meanLuma < 42) {
      nextKey = 'improve_light';
      _stableFrames = 0;
    } else if (meanEdge < 7.0) {
      nextKey = 'pos_leaf';
      _stableFrames = 0;
    } else {
      nextKey = 'leaf_detected';
      ready = true;
      _stableFrames++;
    }

    if (mounted) {
      setState(() {
        _guidanceKey = nextKey;
        _leafReady = ready;
      });
    }

    if (_autoCapture && _stableFrames >= 3 && !_isAnalyzing) {
      _stableFrames = 0;
      _captureAndAnalyze();
    }
  }

  Future<void> _captureAndAnalyze() async {
    if (_controller == null || !_controller!.value.isInitialized || _isAnalyzing) return;
    setState(() {
      _isAnalyzing = true;
      _guidanceKey = 'analyzing';
    });

    try {
      await _controller!.stopImageStream();
      final xfile = await _controller!.takePicture();
      await _analyzePath(xfile.path);
    } catch (e) {
      _showError('Capture failed: $e');
      if (_controller != null && _controller!.value.isInitialized) {
        await _controller!.startImageStream(_onCameraFrame);
      }
    } finally {
      if (mounted) setState(() => _isAnalyzing = false);
    }
  }

  Future<void> _pickFromGallery() async {
    final picker = ImagePicker();
    final picked = await picker.pickImage(source: ImageSource.gallery, imageQuality: 92);
    if (picked == null) return;
    setState(() {
      _isAnalyzing = true;
      _guidanceKey = 'analyzing';
    });
    try {
      await _analyzePath(picked.path);
    } finally {
      if (mounted) setState(() => _isAnalyzing = false);
    }
  }

  Future<void> _analyzePath(String path) async {
    try {
      final results = await context.read<AppStateProvider>().analyzeLeafImage(path, multiLeaf: _multiLeaf);
      if (!mounted) return;
      setState(() => _guidanceKey = 'analysis_done');
      await Navigator.of(context).pushReplacement(
        MaterialPageRoute(builder: (_) => AnalysisResultScreen(results: results)),
      );
    } catch (e) {
      _showError('AI Analysis Unavailable: $e');
    }
  }

  void _showError(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(msg), backgroundColor: AppTheme.statusRed, duration: const Duration(seconds: 5)),
    );
  }

  Future<void> _toggleTorch() async {
    if (_controller == null) return;
    _torchOn = !_torchOn;
    await _controller!.setFlashMode(_torchOn ? FlashMode.torch : FlashMode.off);
    setState(() {});
  }

  @override
  void dispose() {
    _scanAnim.dispose();
    _controller?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);

    if (_permissionDenied) {
      return Scaffold(
        appBar: AppBar(title: const Text('Leaf Scanner')),
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.no_photography_outlined, size: 64, color: AppTheme.statusOrange),
                const SizedBox(height: 16),
                const Text('Camera permission is required to scan plant leaves.', textAlign: TextAlign.center),
                const SizedBox(height: 16),
                ElevatedButton(onPressed: openAppSettings, child: const Text('Open App Settings')),
                TextButton(onPressed: _pickFromGallery, child: Text(l10n.t('upload_image'))),
              ],
            ),
          ),
        ),
      );
    }

    return Scaffold(
      backgroundColor: Colors.black,
      body: Stack(
        fit: StackFit.expand,
        children: [
          if (_controller != null && _controller!.value.isInitialized)
            GestureDetector(
              onTapUp: (d) {
                final size = MediaQuery.of(context).size;
                _controller?.setFocusPoint(Offset(d.localPosition.dx / size.width, d.localPosition.dy / size.height));
              },
              child: CameraPreview(_controller!),
            )
          else
            const Center(child: CircularProgressIndicator(color: Colors.white)),

          // Green scanning boundary + laser animation
          Center(
            child: AnimatedBuilder(
              animation: _scanAnim,
              builder: (_, __) => Container(
                width: 270,
                height: 320,
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(24),
                  border: Border.all(
                    color: _leafReady ? AppTheme.lightGreen : Colors.white70,
                    width: _leafReady ? 3.5 : 2.0,
                  ),
                ),
                child: Stack(
                  children: [
                    Positioned(
                      top: 290 * _scanAnim.value,
                      left: 12,
                      right: 12,
                      child: Container(
                        height: 3,
                        decoration: BoxDecoration(
                          color: AppTheme.lightGreen.withOpacity(0.85),
                          borderRadius: BorderRadius.circular(2),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),

          // Top bar
          SafeArea(
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  IconButton(
                    icon: const Icon(Icons.close_rounded, color: Colors.white),
                    onPressed: () => Navigator.of(context).pop(),
                  ),
                  Row(
                    children: [
                      FilterChip(
                        label: const Text('Multi-Leaf', style: TextStyle(fontSize: 12)),
                        selected: _multiLeaf,
                        onSelected: (v) => setState(() => _multiLeaf = v),
                      ),
                      const SizedBox(width: 6),
                      FilterChip(
                        label: const Text('Auto', style: TextStyle(fontSize: 12)),
                        selected: _autoCapture,
                        onSelected: (v) => setState(() => _autoCapture = v),
                      ),
                      IconButton(
                        icon: Icon(_torchOn ? Icons.flash_on_rounded : Icons.flash_off_rounded, color: Colors.white),
                        onPressed: _toggleTorch,
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),

          // Guidance + Controls
          Positioned(
            left: 16,
            right: 16,
            bottom: 24,
            child: Column(
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                  decoration: BoxDecoration(
                    color: Colors.black.withOpacity(0.68),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Text(
                    l10n.t(_guidanceKey),
                    style: const TextStyle(color: Colors.white, fontSize: 14, fontWeight: FontWeight.w500),
                    textAlign: TextAlign.center,
                  ),
                ),
                const SizedBox(height: 10),
                Slider(
                  value: _zoom,
                  min: 1.0,
                  max: math.max(1.5, _maxZoom),
                  activeColor: AppTheme.lightGreen,
                  onChanged: (v) {
                    setState(() => _zoom = v);
                    _controller?.setZoomLevel(v);
                  },
                ),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                  children: [
                    IconButton.filledTonal(
                      onPressed: _isAnalyzing ? null : _pickFromGallery,
                      icon: const Icon(Icons.photo_library_outlined),
                    ),
                    GestureDetector(
                      onTap: _isAnalyzing ? null : _captureAndAnalyze,
                      child: Container(
                        width: 74,
                        height: 74,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          border: Border.all(color: Colors.white, width: 4),
                          color: _isAnalyzing ? Colors.grey : AppTheme.forestGreen,
                        ),
                        child: _isAnalyzing
                            ? const Padding(
                                padding: EdgeInsets.all(18),
                                child: CircularProgressIndicator(color: Colors.white, strokeWidth: 3),
                              )
                            : const Icon(Icons.camera_alt_rounded, color: Colors.white, size: 32),
                      ),
                    ),
                    const SizedBox(width: 48),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
