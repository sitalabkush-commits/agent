/// Google Play Billing wrapper.

///
/// Uses `in_app_purchase` for the Play Store flow. The subscription product id
/// and price come from `config/subscription.json` — the app reads them from
/// a tiny constants file that is kept in sync with the server config.
///
/// On successful purchase or restore we POST the purchase token to
/// `/account/subscription` so the server can verify it and mark the user as
/// active. The app never trusts its local state for entitlement — it always
/// re-fetches from `/account/subscription` after a purchase.
import 'dart:async';

import 'package:in_app_purchase/in_app_purchase.dart';

import '../core/env.dart';

const String kSubscriptionProductId = 'multi_hand_agent_monthly';

class BillingService {
  BillingService._();
  static final BillingService instance = BillingService._();

  final InAppPurchase _iap = InAppPurchase.instance;
  StreamSubscription<List<PurchaseDetails>>? _sub;
  bool _available = false;

  Future<bool> init() async {
    _available = await _iap.isAvailable();
    if (!_available) return false;
    _sub = _iap.purchaseStream.listen(_onPurchaseUpdates, onError: (_) {});
    return true;
  }

  Future<void> dispose() async {
    await _sub?.cancel();
  }

  Future<ProductDetails?> fetchSubscriptionProduct() async {
    if (!_available) return null;
    final res = await _iap.queryProductDetails({kSubscriptionProductId});
    if (res.productDetails.isEmpty) return null;
    return res.productDetails.first;
  }

  /// Buy the monthly subscription. Returns the purchase token (base64) or null
  /// if the flow was cancelled.
  Future<String?> buyMonthly() async {
    final product = await fetchSubscriptionProduct();
    if (product == null) return null;

    final completer = Completer<String?>();
    late StreamSubscription<List<PurchaseDetails>> sub;

    sub = _iap.purchaseStream.listen((purchases) async {
      for (final p in purchases) {
        if (p.productID != kSubscriptionProductId) continue;
        if (p.status == PurchaseStatus.purchased ||
            p.status == PurchaseStatus.restored) {
          await _iap.completePurchase(p);
          if (!completer.isCompleted) {
            completer.complete(p.verificationData.serverVerificationData);
          }
          await sub.cancel();
        } else if (p.status == PurchaseStatus.error) {
          if (!completer.isCompleted) completer.complete(null);
          await sub.cancel();
        } else if (p.status == PurchaseStatus.canceled) {
          if (!completer.isCompleted) completer.complete(null);
          await sub.cancel();
        }
      }
    });

    final purchaseParam = PurchaseParam(productDetails: product);
    await _iap.buyNonConsumable(purchaseParam: purchaseParam);

    return completer.future.timeout(
      const Duration(minutes: 5),
      onTimeout: () {
        sub.cancel();
        return null;
      },
    );
  }

  /// Restore past purchases (called from Settings after reinstall).
  Future<List<String>> restore() async {
    if (!_available) return [];
    final tokens = <String>[];
    final completer = Completer<void>();
    late StreamSubscription<List<PurchaseDetails>> sub;

    sub = _iap.purchaseStream.listen((purchases) async {
      for (final p in purchases) {
        if (p.productID != kSubscriptionProductId) continue;
        if (p.status == PurchaseStatus.restored ||
            p.status == PurchaseStatus.purchased) {
          await _iap.completePurchase(p);
          tokens.add(p.verificationData.serverVerificationData);
        }
      }
      if (!completer.isCompleted) completer.complete();
    });

    await _iap.restorePurchases();
    await completer.future.timeout(
      const Duration(seconds: 20),
      onTimeout: () {},
    );
    await sub.cancel();
    return tokens;
  }

  Future<void> _onPurchaseUpdates(List<PurchaseDetails> purchases) async {
    for (final p in purchases) {
      if (p.status == PurchaseStatus.pending) continue;
      if (p.status == PurchaseStatus.purchased ||
          p.status == PurchaseStatus.restored) {
        await _iap.completePurchase(p);
      }
    }
  }
}
