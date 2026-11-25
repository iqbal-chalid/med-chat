import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:med_chat/app/app.dart';

void main() {
  testWidgets('MedChat app starts successfully', (WidgetTester tester) async {
    SharedPreferences.setMockInitialValues({});

    final preferences = await SharedPreferences.getInstance();

    await tester.pumpWidget(MedChatApp(sharedPreferences: preferences));

    await tester.pumpAndSettle();

    expect(find.byType(MedChatApp), findsOneWidget);
  });
}
