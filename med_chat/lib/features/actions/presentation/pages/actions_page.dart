import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

class ActionsPage extends StatefulWidget {
  const ActionsPage({super.key});
  @override
  State<ActionsPage> createState() => _ActionsPageState();
}

class _ActionsPageState extends State<ActionsPage> {
  final _search = TextEditingController();
  String _category = 'All';
  final _services = const [
    ('Doctor Appointment', 'Find doctors and book an appointment.', 'Appointments', Icons.calendar_month_outlined),
    ('Laboratory Tests', 'Explore available laboratory services.', 'Laboratory', Icons.science_outlined),
    ('Medical Procedures', 'Explore available medical procedures.', 'Procedures', Icons.medical_services_outlined),
    ('Telemedicine', 'Consult healthcare professionals online.', 'Telemedicine', Icons.video_call_outlined),
  ];
  @override
  void dispose() { _search.dispose(); super.dispose(); }
  @override
  Widget build(BuildContext context) {
    final categories = ['All', 'Appointments', 'Laboratory', 'Procedures', 'Telemedicine'];
    final query = _search.text.toLowerCase();
    final visible = _services.where((item) => (_category == 'All' || item.$3 == _category) && ('${item.$1} ${item.$2}'.toLowerCase().contains(query))).toList();
    return Scaffold(
      body: ListView(padding: const EdgeInsets.all(16), children: [
        TextField(controller: _search, onChanged: (_) => setState(() {}), decoration: const InputDecoration(prefixIcon: Icon(Icons.search), hintText: 'Search services...', border: OutlineInputBorder())),
        const SizedBox(height: 14),
        SingleChildScrollView(scrollDirection: Axis.horizontal, child: Row(children: categories.map((c) => Padding(padding: const EdgeInsets.only(right: 8), child: ChoiceChip(label: Text(c), selected: _category == c, onSelected: (_) => setState(() => _category = c)))).toList())),
        const SizedBox(height: 12),
        if (visible.isEmpty) const Padding(padding: EdgeInsets.all(32), child: Center(child: Text('No services found.'))),
        ...visible.map((item) => Card(child: ListTile(leading: CircleAvatar(child: Icon(item.$4)), title: Text(item.$1), subtitle: Text(item.$2), trailing: const Icon(Icons.chevron_right), onTap: item.$3 == 'Appointments' ? () => context.push('/appointments/book') : () => ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('This service will be available soon.')))))),
      ]),
    );
  }
}
