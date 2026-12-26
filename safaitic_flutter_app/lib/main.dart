import 'package:flutter/material.dart';
import 'screens/home_screen.dart';
import 'screens/scanner_screen.dart';
import 'screens/alphabet_screen.dart';
import 'screens/developer_screen.dart';
import 'services/detector_service.dart';
import 'services/audio_service.dart';
import 'utils/character_mapping.dart';
import 'theme/app_theme.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Pre-initialize on-device mapping, detector model, and audio registry
  await CharacterMapping.instance.initialize();
  await AudioService.instance.initialize();
  await DetectorService.instance.loadModel();

  runApp(const SafaiticOcrApp());
}

class SafaiticOcrApp extends StatelessWidget {
  const SafaiticOcrApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Safaitic OCR - النقوش الصفائية',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.lightTheme,
      initialRoute: '/',
      routes: {
        '/': (context) => const HomeScreen(),
        '/scanner': (context) => const ScannerScreen(),
        '/alphabet': (context) => const AlphabetScreen(),
        '/developer': (context) => const DeveloperScreen(),
      },
    );
  }
}
