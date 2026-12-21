import 'package:flutter/material.dart';

/// MedChat's shared brand mark and wordmark.
class MedChatBrand extends StatelessWidget {
  const MedChatBrand({
    super.key,
    this.markSize = 76,
    this.wordmarkFontSize = 30,
    this.showWordmark = true,
    this.axis = Axis.vertical,
    this.spacing = 16,
    this.tagline,
  });

  final double markSize;
  final double wordmarkFontSize;
  final bool showWordmark;
  final Axis axis;
  final double spacing;
  final String? tagline;

  static const navy = Color(0xFF02447E);
  static const teal = Color(0xFF02B2A6);

  @override
  Widget build(BuildContext context) {
    final children = <Widget>[
      Image.asset(
        'assets/branding/medchat_mark.png',
        width: markSize,
        height: markSize,
        fit: BoxFit.contain,
        semanticLabel: 'MedChat logo',
      ),
      if (showWordmark) ...[
        SizedBox(
          width: axis == Axis.horizontal ? null : double.infinity,
          child: RichText(
            textAlign: axis == Axis.horizontal ? TextAlign.start : TextAlign.center,
            text: TextSpan(
              style: TextStyle(
                fontSize: wordmarkFontSize,
                fontWeight: FontWeight.w700,
                letterSpacing: -0.8,
              ),
              children: const [
                TextSpan(text: 'Med', style: TextStyle(color: navy)),
                TextSpan(text: 'Chat', style: TextStyle(color: teal)),
              ],
            ),
          ),
        ),
      ],
      if (tagline != null)
        Text(
          tagline!,
          textAlign: TextAlign.center,
          style: const TextStyle(color: Color(0xFF64748B), fontSize: 14),
        ),
    ];

    return axis == Axis.horizontal
        ? Row(mainAxisSize: MainAxisSize.min, children: _withSpacing(children))
        : Column(mainAxisSize: MainAxisSize.min, children: _withSpacing(children));
  }

  List<Widget> _withSpacing(List<Widget> children) {
    final result = <Widget>[];
    for (var index = 0; index < children.length; index++) {
      if (index > 0) {
        result.add(
          SizedBox(
            width: axis == Axis.horizontal ? spacing : 0,
            height: axis == Axis.vertical ? spacing : 0,
          ),
        );
      }
      result.add(children[index]);
    }
    return result;
  }
}
