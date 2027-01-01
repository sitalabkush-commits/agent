import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'app.dart';
import 'data/api_client.dart';
import 'data/cognito_service.dart';
import 'data/local_store.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);

  final store = LocalStore();
  final api = ApiClient();
  final cognito = CognitoService();

  runApp(MultiHandAgentApp(api: api, cognito: cognito, store: store));
}
