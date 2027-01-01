/// Usage summary returned by GET /usage.
class UsageWindow {
  final int inputTokens;
  final int outputTokens;
  final int calls;
  final int actions;
  final double costInr;

  const UsageWindow({
    required this.inputTokens,
    required this.outputTokens,
    required this.calls,
    required this.actions,
    required this.costInr,
  });

  factory UsageWindow.fromJson(Map<String, dynamic> j) => UsageWindow(
        inputTokens: (j['input_tokens'] ?? 0) as int,
        outputTokens: (j['output_tokens'] ?? 0) as int,
        calls: (j['calls'] ?? 0) as int,
        actions: (j['actions'] ?? 0) as int,
        costInr: ((j['cost_inr'] ?? 0) as num).toDouble(),
      );
}

class UsageSummary {
  final UsageWindow today;
  final UsageWindow week;
  final UsageWindow month;
  final double limitInr;

  const UsageSummary({
    required this.today,
    required this.week,
    required this.month,
    required this.limitInr,
  });

  factory UsageSummary.fromJson(Map<String, dynamic> j) => UsageSummary(
        today: UsageWindow.fromJson(j['today'] ?? {}),
        week: UsageWindow.fromJson(j['week'] ?? {}),
        month: UsageWindow.fromJson(j['month'] ?? {}),
        limitInr: ((j['limit_inr'] ?? 0) as num).toDouble(),
      );

  /// Percentage of monthly limit consumed. 0 if no limit set.
  double get monthPercent {
    if (limitInr <= 0) return 0;
    return (month.costInr / limitInr) * 100;
  }

  bool get nearLimit => monthPercent >= 80 && monthPercent < 100;
  bool get atLimit => monthPercent >= 100;
}
