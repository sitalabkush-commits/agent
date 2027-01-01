import '../api_client.dart';

class AccountRepository {
  final ApiClient _api;
  AccountRepository(this._api);

  Future<Map<String, dynamic>> subscriptionStatus() async {
    return await _api.get('/account/subscription');
  }

  Future<void> deleteAccount() async {
    await _api.delete('/account/delete');
  }
}
