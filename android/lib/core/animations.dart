import 'package:flutter/material.dart';

/// A subtle fade + slide, used for chat bubbles, cards, step changes.
class FadeSlide extends StatelessWidget {
  final Widget child;
  final Duration duration;
  final Offset offset;

  const FadeSlide({
    super.key,
    required this.child,
    this.duration = const Duration(milliseconds: 220),
    this.offset = const Offset(0, 0.04),
  });

  @override
  Widget build(BuildContext context) {
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: duration,
      curve: Curves.easeOut,
      builder: (_, t, __) {
        return Opacity(
          opacity: t,
          child: Transform.translate(
            offset: Offset(offset.dx * 40 * (1 - t), offset.dy * 40 * (1 - t)),
            child: child,
          ),
        );
      },
      child: child,
    );
  }
}

/// A three-dot "thinking" indicator.
class ThinkingDots extends StatefulWidget {
  final Color color;
  const ThinkingDots({super.key, required this.color});

  @override
  State<ThinkingDots> createState() => _ThinkingDotsState();
}

class _ThinkingDotsState extends State<ThinkingDots>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c;

  @override
  void initState() {
    super.initState();
    _c = AnimationController(vsync: this, duration: const Duration(milliseconds: 1100))
      ..repeat();
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _c,
      builder: (_, __) {
        return Row(
          mainAxisSize: MainAxisSize.min,
          children: List.generate(3, (i) {
            final t = (_c.value - i * 0.15) % 1.0;
            final scale = 0.6 + 0.4 * (1 - (t * 2 - 1).abs()).clamp(0, 1);
            return Padding(
              padding: const EdgeInsets.symmetric(horizontal: 3),
              child: Transform.scale(
                scale: scale,
                child: Container(
                  width: 7, height: 7,
                  decoration: BoxDecoration(
                    color: widget.color.withOpacity(0.4 + 0.6 * scale),
                    shape: BoxShape.circle,
                  ),
                ),
              ),
            );
          }),
        );
      },
    );
  }
}
