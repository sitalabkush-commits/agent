/// Helper that posts a Play purchase token to the backend for verification.

///
/// Called from BillingService after a purchase or restore. The server checks
/// the token against Google Play Developer API (if configured) and marks the
/// subscription active. The app then re-fetches `/account/subscription` to
/// confirm.
import '../data/api_client.dart';

class PlayVerificationHelper {
  final ApiClient _api;
  PlayVerificationHelper(this._api);

  Future<Map<String, dynamic>> recordPurchase({
    required String productId,
    required String purchaseToken,
  }) async {
    return await _api.post('/account/subscription', body: {
      'product_id': productId,
      'purchase_token': purchaseToken,
    });
  }

  Future<Map<String, dynamic>> restore({
    required String productId,
    required String purchaseToken,
  }) async {
    return await _api.post('/account/subscription/restore', body: {
      'product_id': productId,
      'purchase_token': purchaseToken,
    });
  }

  Future<Map<String, dynamic>> startTrial() async {
    return await _api.post('/account/subscription', body: {
      'action': 'start_trial',
    });
  }

  Future<Map<String, dynamic>> status() async {
    return await _api.get('/account/subscription');
  }
}
