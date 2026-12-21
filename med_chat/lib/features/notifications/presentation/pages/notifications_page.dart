import 'package:flutter/material.dart';
import '../../../../core/storage/app_strings.dart';

class NotificationsPage extends StatelessWidget {
  const NotificationsPage({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(
    body: Center(child: Padding(padding: const EdgeInsets.all(32), child: Column(mainAxisSize: MainAxisSize.min, children: [const Icon(Icons.notifications_none, size: 48), const SizedBox(height: 12), Text(context.tr('no_notifications'), style: const TextStyle(fontWeight: FontWeight.w600)), const SizedBox(height: 6), Text(context.tr('notifications_desc'), textAlign: TextAlign.center)]))),
  );
}
