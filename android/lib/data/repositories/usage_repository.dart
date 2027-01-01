import '../api_client.dart';
import '../models/usage.dart';

class UsageRepository {
  final ApiClient _api;
  UsageRepository(this._api);

  Future<UsageSummary> fetch({String locale = 'en'}) async {
    final res = await _api.get('/usage?locale=$locale');
    return UsageSummary.fromJson(res);
  }
}
