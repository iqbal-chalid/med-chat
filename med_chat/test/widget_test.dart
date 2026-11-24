import 'package:flutter_test/flutter_test.dart';
import 'package:med_chat/app/app.dart';

void main() {
  testWidgets('MedChat app starts successfully', (WidgetTester tester) async {
    await tester.pumpWidget(const MedChatApp());

    expect(find.byType(MedChatApp), findsOneWidget);
  });
}
