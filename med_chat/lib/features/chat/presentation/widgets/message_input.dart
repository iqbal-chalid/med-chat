import 'package:flutter/material.dart';

import '../../../../core/speech/speech_to_text_service.dart';
import '../../../../core/speech/text_to_speech_service.dart';
import '../../../../core/speech/voice_level_monitor.dart';
import '../../../../core/storage/preferences_service.dart';
import '../../../../core/storage/app_strings.dart';
import '../../../../core/theme/app_colors.dart';

class MessageInput extends StatefulWidget {
  const MessageInput({
    required this.onSend,
    required this.preferencesService,
    this.isSending = false,
    super.key,
  });

  final ValueChanged<String> onSend;
  final PreferencesService preferencesService;
  final bool isSending;

  @override
  State<MessageInput> createState() => _MessageInputState();
}

class _MessageInputState extends State<MessageInput> {
  static const int _waveformBars = 20;
  final TextEditingController _controller = TextEditingController();
  final SpeechToTextService _speech = SpeechToTextService.instance;
  final VoiceLevelMonitor _voiceLevelMonitor = VoiceLevelMonitor();
  late String _voiceLanguageCode;
  List<double> _waveformLevels = List<double>.filled(_waveformBars, 0.025);
  bool _startingMonitor = false;
  bool _voiceActionInProgress = false;
  bool _voiceModeActive = false;

  bool get _listening => _speech.isListening;
  bool get _controlsLocked =>
      widget.isSending || _listening || _voiceActionInProgress;
  String get _speechLocale => _voiceLanguageCode == 'en' ? 'en_US' : 'id_ID';
  String get _voiceLanguageFlag => _voiceLanguageCode == 'en' ? '🇬🇧' : '🇮🇩';

  @override
  void initState() {
    super.initState();
    _voiceLanguageCode = widget.preferencesService.voiceLanguageCode;
    _speech.addListener(_onSpeechChanged);
  }

  void _onSpeechChanged() {
    if (!mounted) return;
    final recognized = _speech.recognizedText;
    // Ignore delayed recognition/status callbacks after leaving voice mode.
    // Without this guard, a late callback can repopulate the cleared text field.
    if (_voiceModeActive &&
        recognized.isNotEmpty &&
        recognized != _controller.text) {
      _controller.value = TextEditingValue(
        text: recognized,
        selection: TextSelection.collapsed(offset: recognized.length),
      );
    }
    if (_speech.isListening && !_startingMonitor) {
      _startLevelMonitor();
    } else if (!_speech.isListening) {
      _stopLevelMonitor();
    }
    setState(() {});
  }

  Future<void> _startLevelMonitor() async {
    if (_startingMonitor) return;
    _startingMonitor = true;
    try {
      await _voiceLevelMonitor.start((levels) {
        if (!mounted || !_speech.isListening) return;
        setState(() => _waveformLevels = levels);
      });
    } catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Microphone level display unavailable: $error')),
        );
      }
    } finally {
      _startingMonitor = false;
    }
  }

  Future<void> _stopLevelMonitor() async {
    await _voiceLevelMonitor.stop();
    if (mounted) {
      setState(() => _waveformLevels = List<double>.filled(_waveformBars, 0.025));
    }
  }

  Future<void> _selectVoiceLanguage(String languageCode) async {
    if (_controlsLocked || languageCode == _voiceLanguageCode) return;
    setState(() => _voiceLanguageCode = languageCode);
    await widget.preferencesService.setVoiceLanguageCode(languageCode);
  }

  Future<void> _sendMessage() async {
    if (_controlsLocked) return;
    final text = _controller.text.trim();
    if (text.isEmpty) return;
    _controller.clear();
    widget.onSend(text);
  }

  Future<void> _startListening() async {
    if (_controlsLocked) return;

    // Keep text and voice drafts separate. Entering voice mode always starts
    // with a fresh transcript instead of carrying over an unsent text draft.
    _controller.clear();
    _voiceModeActive = true;
    await TextToSpeechService.instance.stop();
    try {
      final started = await _speech.startListening(localeId: _speechLocale);
      if (!mounted) return;
      if (!started) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(
            _speech.errorMessage ?? 'Unable to start speech recognition.',
          )),
        );
      } else {
        await _startLevelMonitor();
      }
    } catch (error) {
      _voiceModeActive = false;
      _controller.clear();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Speech recognition failed: $error')),
        );
      }
    }
  }

  Future<void> _discardVoiceInput() async {
    if (_voiceActionInProgress) return;
    setState(() {
      _voiceActionInProgress = true;
      _voiceModeActive = false;
      _controller.clear();
    });
    try {
      await _speech.cancelListening();
      await _stopLevelMonitor();
      if (!mounted) return;
      // Clear again after cancellation to protect against any final callback.
    } finally {
      if (mounted) setState(() => _voiceActionInProgress = false);
    }
  }

  Future<void> _submitVoiceInput() async {
    if (_voiceActionInProgress) return;
    setState(() => _voiceActionInProgress = true);
    try {
      // Stop first so the recognizer can deliver its final result.
      await _speech.stopListening();
      await _stopLevelMonitor();
      if (!mounted) return;
      final recognized = _speech.recognizedText;
      final text = (recognized.isNotEmpty ? recognized : _controller.text).trim();
      // Disable transcript updates before clearing: browsers can deliver a
      // delayed result callback after stop() completes.
      _voiceModeActive = false;
      _controller.clear();
      if (text.isNotEmpty) widget.onSend(text);
    } finally {
      if (mounted) setState(() => _voiceActionInProgress = false);
    }
  }

  @override
  void dispose() {
    _speech.removeListener(_onSpeechChanged);
    if (_speech.isListening) _speech.stopListening();
    _voiceLevelMonitor.stop();
    _controller.dispose();
    super.dispose();
  }

  Widget _buildLanguageSelector() {
    return PopupMenuButton<String>(
      tooltip: 'Voice recognition language',
      enabled: !_controlsLocked,
      onSelected: _selectVoiceLanguage,
      itemBuilder: (context) => [
        CheckedPopupMenuItem(
          value: 'id', checked: _voiceLanguageCode == 'id',
          child: const Text('🇮🇩  Bahasa Indonesia'),
        ),
        CheckedPopupMenuItem(
          value: 'en', checked: _voiceLanguageCode == 'en',
          child: const Text('🇬🇧  English'),
        ),
      ],
      child: Container(
        height: 44,
        padding: const EdgeInsets.symmetric(horizontal: 12),
        decoration: BoxDecoration(
          color: _controlsLocked ? AppColors.surfaceSecondary : AppColors.surface,
          border: Border.all(color: AppColors.border, width: 1.2),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          Text(_voiceLanguageFlag, style: const TextStyle(fontSize: 20)),
          const SizedBox(width: 5),
          Icon(Icons.keyboard_arrow_down_rounded, size: 19,
            color: _controlsLocked ? AppColors.textDisabled : AppColors.textPrimary),
        ]),
      ),
    );
  }

  Widget _buildWaveform(BuildContext context) {
    final theme = Theme.of(context);
    return SizedBox(
      height: 42,
      child: Row(
        mainAxisAlignment: MainAxisAlignment.center,
        crossAxisAlignment: CrossAxisAlignment.center,
        children: List.generate(_waveformBars, (index) {
          final level = index < _waveformLevels.length
              ? _waveformLevels[index].clamp(0.0, 1.0) : 0.025;
          return AnimatedContainer(
            duration: const Duration(milliseconds: 65),
            curve: Curves.easeOut,
            width: 2.5,
            height: 4 + (level * 34),
            margin: const EdgeInsets.symmetric(horizontal: 1),
            decoration: BoxDecoration(
              color: Color.lerp(
                theme.colorScheme.primary.withValues(alpha: 0.30),
                theme.colorScheme.primary, level,
              ),
              borderRadius: BorderRadius.circular(4),
            ),
          );
        }),
      ),
    );
  }

  Widget _buildListeningActions() {
    final actionDisabled = _voiceActionInProgress;
    return Row(mainAxisSize: MainAxisSize.min, children: [
      OutlinedButton.icon(
        onPressed: actionDisabled ? null : _discardVoiceInput,
        icon: const Icon(Icons.delete_outline_rounded, size: 17),
        label: const Text('Discard'),
        style: OutlinedButton.styleFrom(
          foregroundColor: AppColors.error,
          backgroundColor: AppColors.surface,
          side: BorderSide(color: AppColors.error.withValues(alpha: 0.35)),
          padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 8),
          minimumSize: const Size(0, 40),
          visualDensity: VisualDensity.compact,
          textStyle: const TextStyle(fontSize: 12),
        ),
      ),
      const SizedBox(width: 5),
      FilledButton.icon(
        onPressed: actionDisabled ? null : _submitVoiceInput,
        icon: const Icon(Icons.send_rounded, size: 17),
        label: const Text('Submit'),
        style: FilledButton.styleFrom(
          backgroundColor: AppColors.primary,
          foregroundColor: Colors.white,
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 8),
          minimumSize: const Size(0, 40),
          visualDensity: VisualDensity.compact,
          textStyle: const TextStyle(fontSize: 12),
        ),
      ),
    ]);
  }

  Widget _buildListeningIndicator(BuildContext context) {
    return Row(children: [
      Container(width: 10, height: 10, decoration: const BoxDecoration(
        color: AppColors.error, shape: BoxShape.circle,
      )),
      const SizedBox(width: 7),
      Text('Listening...', style: Theme.of(context).textTheme.labelLarge?.copyWith(
        color: AppColors.textPrimary, fontWeight: FontWeight.w600,
      )),
    ]);
  }

  Widget _buildListeningRow(BuildContext context) {
    return LayoutBuilder(builder: (context, constraints) {
      final narrow = constraints.maxWidth < 460;
      if (narrow) {
        return Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 9),
          decoration: BoxDecoration(
            color: AppColors.primaryLight.withValues(alpha: 0.8),
            borderRadius: BorderRadius.circular(14),
          ),
          child: Column(children: [
            Row(children: [
              _buildListeningIndicator(context),
              const SizedBox(width: 8),
              Expanded(child: _buildWaveform(context)),
            ]),
            const SizedBox(height: 4),
            Align(alignment: Alignment.centerRight, child: _buildListeningActions()),
          ]),
        );
      }
      return Container(
        height: 76,
        padding: const EdgeInsets.symmetric(horizontal: 10),
        decoration: BoxDecoration(
          color: AppColors.primaryLight.withValues(alpha: 0.8),
          borderRadius: BorderRadius.circular(14),
        ),
        child: Row(children: [
          _buildListeningIndicator(context),
          const SizedBox(width: 8),
          Expanded(child: _buildWaveform(context)),
          const SizedBox(width: 8),
          _buildListeningActions(),
        ]),
      );
    });
  }

  Widget _buildTapToSpeak(BuildContext context) {
    return OutlinedButton.icon(
      onPressed: _controlsLocked ? null : _startListening,
      icon: const Icon(Icons.mic_rounded, size: 21),
      label: Text(context.tr('tap_to_speak')),
      style: OutlinedButton.styleFrom(
        foregroundColor: AppColors.primaryDark,
        backgroundColor: AppColors.primaryLight,
        disabledForegroundColor: AppColors.textDisabled,
        disabledBackgroundColor: AppColors.surfaceSecondary,
        side: BorderSide.none,
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        minimumSize: const Size(0, 44),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final listening = _listening;
    return SafeArea(
      top: false,
      child: Container(
        margin: const EdgeInsets.fromLTRB(10, 8, 10, 10),
        padding: const EdgeInsets.fromLTRB(12, 12, 12, 10),
        decoration: BoxDecoration(
          color: AppColors.surface,
          border: Border.all(color: AppColors.border),
          borderRadius: BorderRadius.circular(20),
          boxShadow: [BoxShadow(
            color: Colors.black.withValues(alpha: 0.04),
            blurRadius: 12, offset: const Offset(0, 3),
          )],
        ),
        child: AnimatedSize(
          alignment: Alignment.topCenter,
          duration: const Duration(milliseconds: 300),
          curve: Curves.easeInOut,
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            TextField(
              controller: _controller,
              enabled: !widget.isSending,
              readOnly: listening,
              minLines: listening ? 6 : 2,
              maxLines: listening ? 6 : 5,
              scrollPhysics: const NeverScrollableScrollPhysics(),
              textCapitalization: TextCapitalization.sentences,
              textInputAction: TextInputAction.newline,
              textAlignVertical: TextAlignVertical.top,
              decoration: InputDecoration(
                hintText: listening
                    ? 'Listening — your latest words will appear here'
                    : widget.isSending ? 'Waiting for MedChat...' : 'Type your message...',
                alignLabelWithHint: true,
                contentPadding: const EdgeInsets.fromLTRB(16, 16, 16, 16),
                filled: true,
                fillColor: listening ? AppColors.surfaceSecondary : AppColors.surface,
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(16),
                  borderSide: const BorderSide(color: AppColors.border),
                ),
                enabledBorder: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(16),
                  borderSide: const BorderSide(color: AppColors.border),
                ),
                focusedBorder: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(16),
                  borderSide: const BorderSide(color: AppColors.primary, width: 1.4),
                ),
              ),
            ),
            if (listening) ...[
              const SizedBox(height: 10),
              _buildListeningRow(context),
            ],
            const SizedBox(height: 10),
            Row(children: [
              _buildLanguageSelector(),
              const SizedBox(width: 10),
              _buildTapToSpeak(context),
              const Spacer(),
              IconButton.filled(
                onPressed: _controlsLocked ? null : _sendMessage,
                style: IconButton.styleFrom(
                  backgroundColor: AppColors.primary,
                  foregroundColor: Colors.white,
                  disabledBackgroundColor: Colors.grey.shade400,
                  minimumSize: const Size(50, 48),
                ),
                icon: const Icon(Icons.send_rounded),
                tooltip: 'Send message',
              ),
            ]),
          ]),
        ),
      ),
    );
  }
}
