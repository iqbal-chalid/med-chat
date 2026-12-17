import 'package:flutter/foundation.dart';

/// Notifies mounted chat views when chat history is changed elsewhere in the app.
class ChatHistoryRefreshController extends ChangeNotifier {
  void notifyHistoryChanged() => notifyListeners();
}
