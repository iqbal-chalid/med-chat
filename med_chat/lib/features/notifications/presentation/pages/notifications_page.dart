import 'package:flutter/material.dart';

class NotificationsPage extends StatelessWidget {
  const NotificationsPage({super.key});
  @override
  Widget build(BuildContext context) => const Scaffold(
    body: Center(child: Padding(padding: EdgeInsets.all(32), child: Column(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.notifications_none, size: 48), SizedBox(height: 12), Text('No notifications yet', style: TextStyle(fontWeight: FontWeight.w600)), SizedBox(height: 6), Text('Important updates and appointment reminders will appear here.', textAlign: TextAlign.center)]))),
  );
}
