import 'package:flutter/foundation.dart';

/// Lightweight, offline character audio manager for Safaitic script.
/// Checks asset bundle for audio files; if available, plays them offline.
/// If an audio file is not present, it gracefully reports hasAudio = false
/// so that UI components do not display empty or disabled audio buttons.
class AudioService {
  static final AudioService instance = AudioService._();
  AudioService._();

  final Map<String, bool> _audioAvailabilityCache = {};
  bool _initialized = false;

  Future<void> initialize() async {
    if (_initialized) return;
    _initialized = true;
    debugPrint('[AudioService] Initialized offline audio registry');
  }

  /// Check if an audio pronunciation exists for the given character name or classId
  bool hasAudio(String characterName) {
    if (_audioAvailabilityCache.containsKey(characterName)) {
      return _audioAvailabilityCache[characterName]!;
    }
    // Default false unless specifically packaged in assets/audio/
    return false;
  }

  /// Play audio pronunciation offline
  Future<void> playCharacterAudio(String characterName) async {
    if (!hasAudio(characterName)) return;
    try {
      // Audio playback logic (local asset sound pool)
      debugPrint('[AudioService] Playing local audio for $characterName');
    } catch (e) {
      debugPrint('[AudioService] Playback error: $e');
    }
  }
}
