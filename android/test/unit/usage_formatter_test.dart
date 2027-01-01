import 'package:flutter_test/flutter_test.dart';

import 'package:multi_hand_agent/data/models/usage.dart';

void main() {
  group('UsageSummary', () {
    test('monthPercent is 0 when limit is 0', () {
      final s = UsageSummary(
        today: const UsageWindow(inputTokens: 0, outputTokens: 0, calls: 0, actions: 0, costInr: 10),
        week: const UsageWindow(inputTokens: 0, outputTokens: 0, calls: 0, actions: 0, costInr: 20),
        month: const UsageWindow(inputTokens: 0, outputTokens: 0, calls: 0, actions: 0, costInr: 50),
        limitInr: 0,
      );
      expect(s.monthPercent, 0);
      expect(s.nearLimit, isFalse);
      expect(s.atLimit, isFalse);
    });

    test('nearLimit triggers at 80 percent', () {
      final s = UsageSummary(
        today: const UsageWindow(inputTokens: 0, outputTokens: 0, calls: 0, actions: 0, costInr: 0),
        week: const UsageWindow(inputTokens: 0, outputTokens: 0, calls: 0, actions: 0, costInr: 0),
        month: const UsageWindow(inputTokens: 0, outputTokens: 0, calls: 0, actions: 0, costInr: 85),
        limitInr: 100,
      );
      expect(s.monthPercent, closeTo(85, 0.001));
      expect(s.nearLimit, isTrue);
      expect(s.atLimit, isFalse);
    });

    test('atLimit triggers at 100 percent', () {
      final s = UsageSummary(
        today: const UsageWindow(inputTokens: 0, outputTokens: 0, calls: 0, actions: 0, costInr: 0),
        week: const UsageWindow(inputTokens: 0, outputTokens: 0, calls: 0, actions: 0, costInr: 0),
        month: const UsageWindow(inputTokens: 0, outputTokens: 0, calls: 0, actions: 0, costInr: 100),
        limitInr: 100,
      );
      expect(s.atLimit, isTrue);
    });

    test('fromJson parses all three windows', () {
      final s = UsageSummary.fromJson({
        'today': {'input_tokens': 10, 'output_tokens': 5, 'calls': 1, 'actions': 2, 'cost_inr': 1.25},
        'week': {'input_tokens': 100, 'output_tokens': 50, 'calls': 10, 'actions': 20, 'cost_inr': 12.5},
        'month': {'input_tokens': 200, 'output_tokens': 80, 'calls': 18, 'actions': 40, 'cost_inr': 25.0},
        'limit_inr': 500,
      });
      expect(s.today.calls, 1);
      expect(s.week.costInr, 12.5);
      expect(s.month.actions, 40);
      expect(s.limitInr, 500);
    });
  });
}
