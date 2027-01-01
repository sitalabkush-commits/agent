import 'package:flutter_test/flutter_test.dart';

import 'package:multi_hand_agent/data/models/confirmation.dart';

void main() {
  test('previewFor returns the English preview', () {
    final c = PendingConfirmation(
      callId: 'abc',
      tool: 'gmail_send',
      args: const {'to': 'a@b.com'},
      preview: const {
        'en': 'Send this email to a@b.com',
      },
    );
    expect(c.previewFor('en'), contains('a@b.com'));
  });

  test('previewFor falls back to English when locale missing', () {
    final c = PendingConfirmation(
      callId: 'abc',
      tool: 'x',
      args: const {},
      preview: const {'en': 'fallback'},
    );
    expect(c.previewFor('xx'), 'fallback');
  });

  test('fromJson handles missing args gracefully', () {
    final c = PendingConfirmation.fromJson({
      'call_id': 'id',
      'tool': 'gmail_send',
      'preview': {'en': 'hi'},
    });
    expect(c.args, isEmpty);
    expect(c.callId, 'id');
  });
}
