import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../../core/theme/mh_theme.dart';

class OtpInput extends StatefulWidget {
  const OtpInput({
    super.key,
    required this.onCompleted,
    this.hasError = false,
    this.enabled = true,
  });

  final ValueChanged<String> onCompleted;
  final bool hasError;
  final bool enabled;

  @override
  State<OtpInput> createState() => OtpInputState();
}

class OtpInputState extends State<OtpInput> {
  static const _length = 5;
  final _controllers = List.generate(_length, (_) => TextEditingController());
  final _focusNodes = List.generate(_length, (_) => FocusNode());

  @override
  void dispose() {
    for (final c in _controllers) {
      c.dispose();
    }
    for (final f in _focusNodes) {
      f.dispose();
    }
    super.dispose();
  }

  void clear() {
    for (final c in _controllers) {
      c.clear();
    }
    _focusNodes.first.requestFocus();
  }

  String get value => _controllers.map((c) => c.text).join();

  void _onChanged(int index, String val) {
    final digits = val.replaceAll(RegExp(r'[^0-9]'), '');
    if (digits.length > 1) {
      _fillAll(digits);
      return;
    }

    _controllers[index].text = digits;
    _controllers[index].selection = TextSelection.collapsed(offset: digits.length);

    if (digits.isNotEmpty && index < _length - 1) {
      _focusNodes[index + 1].requestFocus();
    }

    if (value.length == _length) {
      FocusScope.of(context).unfocus();
      widget.onCompleted(value);
    }
  }

  void _fillAll(String digits) {
    for (var i = 0; i < _length; i++) {
      _controllers[i].text = i < digits.length ? digits[i] : '';
    }
    if (digits.length >= _length) {
      FocusScope.of(context).unfocus();
      widget.onCompleted(digits.substring(0, _length));
    } else {
      _focusNodes[digits.length.clamp(0, _length - 1)].requestFocus();
    }
  }

  KeyEventResult _onKeyEvent(int index, KeyEvent event) {
    if (event is! KeyDownEvent) return KeyEventResult.ignored;
    if (event.logicalKey == LogicalKeyboardKey.backspace) {
      if (_controllers[index].text.isEmpty && index > 0) {
        _controllers[index - 1].clear();
        _focusNodes[index - 1].requestFocus();
        return KeyEventResult.handled;
      }
    }
    return KeyEventResult.ignored;
  }

  @override
  Widget build(BuildContext context) {
    return Directionality(
      textDirection: TextDirection.ltr,
      child: Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: List.generate(_length, (index) {
          final filled = _controllers[index].text.isNotEmpty;
          return Padding(
            padding: EdgeInsets.only(left: index == 0 ? 0 : 10),
            child: AnimatedContainer(
              duration: const Duration(milliseconds: 180),
              width: 52,
              height: 58,
              decoration: BoxDecoration(
                color: filled ? MhColors.primary.withValues(alpha: 0.06) : const Color(0xFFF8FAFC),
                borderRadius: BorderRadius.circular(MhRadii.md),
                border: Border.all(
                  color: widget.hasError
                      ? MhColors.danger
                      : filled
                          ? MhColors.primary
                          : MhColors.border,
                  width: filled ? 1.8 : 1.2,
                ),
                boxShadow: filled
                    ? [
                        BoxShadow(
                          color: MhColors.primary.withValues(alpha: 0.12),
                          blurRadius: 12,
                          offset: const Offset(0, 4),
                        ),
                      ]
                    : null,
              ),
              child: Focus(
                onKeyEvent: (node, event) => _onKeyEvent(index, event),
                child: TextField(
                  controller: _controllers[index],
                  focusNode: _focusNodes[index],
                  enabled: widget.enabled,
                  keyboardType: TextInputType.number,
                  textAlign: TextAlign.center,
                  maxLength: 1,
                  style: const TextStyle(
                    fontSize: 24,
                    fontWeight: FontWeight.w800,
                    color: MhColors.dark,
                  ),
                  decoration: const InputDecoration(
                    counterText: '',
                    border: InputBorder.none,
                    contentPadding: EdgeInsets.zero,
                  ),
                  inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                  onChanged: (v) => _onChanged(index, v),
                ),
              ),
            ),
          );
        }),
      ),
    );
  }
}
