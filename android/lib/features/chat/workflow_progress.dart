import 'package:flutter/material.dart';

import '../../core/colors.dart';
import '../../core/typography.dart';

/// Step-by-step progress view shown while the agent works through a workflow.
class WorkflowProgress extends StatelessWidget {
  final List<WorkflowStep> steps;
  final VoidCallback? onStop;

  const WorkflowProgress({super.key, required this.steps, this.onStop});

  @override
  Widget build(BuildContext context) {
    final c = AppColors.of(context);
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: c.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: c.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text('Working on it', style: AppText.bodyMedium(c.text)),
              ),
              if (onStop != null)
                TextButton(
                  onPressed: onStop,
                  child: Text('Stop', style: AppText.small(c.danger)),
                ),
            ],
          ),
          const SizedBox(height: 12),
          for (final s in steps) _stepRow(c, s),
        ],
      ),
    );
  }

  Widget _stepRow(AppColors c, WorkflowStep step) {
    final (icon, color) = switch (step.status) {
      StepStatus.pending => (Icons.circle_outlined, c.textMuted),
      StepStatus.running => (Icons.autorenew_rounded, c.accent),
      StepStatus.done => (Icons.check_circle_rounded, c.success),
      StepStatus.error => (Icons.error_outline_rounded, c.danger),
    };
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          Icon(icon, size: 18, color: color),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              step.label,
              style: AppText.small(step.status == StepStatus.pending ? c.textMuted : c.text),
            ),
          ),
        ],
      ),
    );
  }
}

enum StepStatus { pending, running, done, error }

class WorkflowStep {
  final String label;
  final StepStatus status;

  WorkflowStep({required this.label, this.status = StepStatus.pending});

  WorkflowStep copyWith({StepStatus? status}) =>
      WorkflowStep(label: label, status: status ?? this.status);
}
