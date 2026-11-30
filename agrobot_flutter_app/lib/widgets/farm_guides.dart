import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../l10n.dart';
import '../services/api_client.dart';
import '../state/session_state.dart';
import 'common.dart';

/// Top of the Guide tab: spray safety, government schemes, crop rotation and the crop-insurance premium.
/// The text comes from the server in the farmer's language and is kept on the phone for offline use.
class FarmGuides extends StatefulWidget {
  const FarmGuides({super.key});

  @override
  State<FarmGuides> createState() => _FarmGuidesState();
}

class _FarmGuidesState extends State<FarmGuides> {
  Future<Map<String, dynamic>>? _future;
  String? _language;

  Future<Map<String, dynamic>> _load(SessionState s) async {
    final lang = s.language == 'ta' ? 'ta' : 'en';
    final key = 'guides_cache_$lang';
    final prefs = await SharedPreferences.getInstance();
    try {
      final g = await s.api.guides(lang);
      await prefs.setString(key, jsonEncode(g));
      return g;
    } catch (_) {
      final saved = prefs.getString(key);
      if (saved == null) rethrow;
      return jsonDecode(saved) as Map<String, dynamic>;
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<SessionState>();
    if (_language != s.language) {
      _language = s.language;
      _future = _load(s);
    }
    return FutureBuilder<Map<String, dynamic>>(
      future: _future,
      builder: (context, snap) {
        final g = snap.data;
        // Hidden when the server is older (no guides) or answered something else
        if (g == null ||
            g['spray_safety'] is! List ||
            g['schemes'] is! List ||
            g['rotation_crops'] is! List) {
          return const SizedBox.shrink();
        }
        Widget tile(IconData icon, String title, List<Widget> children) => Card(
              margin: const EdgeInsets.only(bottom: 8),
              shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(16)),
              clipBehavior: Clip.antiAlias,
              child: ExpansionTile(
                  leading: Icon(icon, color: kGreen),
                  title: Text(context.tr(title),
                      style: const TextStyle(fontWeight: FontWeight.bold)),
                  childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
                  expandedCrossAxisAlignment: CrossAxisAlignment.start,
                  children: children),
            );
        return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              tile(Icons.health_and_safety_outlined, 'Spray safety', [
                for (final (i, line) in (g['spray_safety'] as List).indexed)
                  Padding(
                      padding: const EdgeInsets.only(bottom: 6),
                      child: Text('${i + 1}. $line')),
              ]),
              tile(Icons.account_balance_outlined, 'Government schemes', [
                for (final sc
                    in (g['schemes'] as List).cast<Map<String, dynamic>>())
                  Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('${sc['name']}',
                              style: const TextStyle(
                                  fontWeight: FontWeight.bold,
                                  color: kDarkGreen)),
                          Text('${sc['what']}'),
                          Text('${sc['how']}',
                              style: TextStyle(color: Colors.grey.shade700)),
                          InkWell(
                            onTap: () {
                              Clipboard.setData(
                                  ClipboardData(text: '${sc['link']}'));
                              ScaffoldMessenger.of(context).showSnackBar(SnackBar(
                                  content: Text(context.tr(
                                      'Link copied: paste it in the browser'))));
                            },
                            child: Text('${sc['link']}',
                                style: const TextStyle(
                                    color: Colors.blue,
                                    decoration: TextDecoration.underline)),
                          ),
                        ]),
                  ),
                Text('${g['schemes_note']}',
                    style: const TextStyle(
                        fontSize: 12, fontStyle: FontStyle.italic)),
              ]),
              if (g['soils'] is List)
            tile(Icons.landscape_outlined, 'Know your soil', [
              for (final soil in (g['soils'] as List).cast<Map<String, dynamic>>())
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text('${soil['name']}', style: const TextStyle(fontWeight: FontWeight.bold, color: kDarkGreen)),
                    Text('${soil['look']}'),
                    Text('${context.tr('Good crops')}: ${(soil['crops'] as List).map((c) => context.tr('$c')).join(', ')}',
                        style: const TextStyle(fontWeight: FontWeight.w600)),
                    Text('${soil['care']}', style: TextStyle(color: Colors.grey.shade800)),
                  ]),
                ),
              Text('${g['soil_note'] ?? ''}', style: const TextStyle(fontSize: 12, fontStyle: FontStyle.italic)),
            ]),
          tile(Icons.autorenew, 'Crop rotation: what to grow next', [
                _Rotation(crops: (g['rotation_crops'] as List).cast<String>())
              ]),
              tile(Icons.shield_outlined, 'Crop insurance premium (PMFBY)',
                  const [_Insurance()]),
            ]);
      },
    );
  }
}

class _Rotation extends StatefulWidget {
  const _Rotation({required this.crops});

  final List<String> crops;

  @override
  State<_Rotation> createState() => _RotationState();
}

class _RotationState extends State<_Rotation> {
  String? _crop;
  Map<String, dynamic>? _r;
  String? _error;

  @override
  Widget build(BuildContext context) {
    final lang = context.read<SessionState>().language == 'ta' ? 'ta' : 'en';
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      DropdownButtonFormField<String>(
        initialValue: _crop,
        decoration:
            InputDecoration(labelText: context.tr('Last crop on this plot')),
        items: [
          for (final c in widget.crops)
            DropdownMenuItem(value: c, child: Text(context.tr(c)))
        ],
        onChanged: (c) async {
          setState(() => _crop = c);
          try {
            final r = await context.read<SessionState>().api.rotation(c!);
            if (mounted) setState(() => _r = r);
          } on ApiException catch (e) {
            if (mounted) setState(() => _error = e.message);
          }
        },
      ),
      if (_error != null)
        Text(_error!, style: const TextStyle(color: Colors.red)),
      if (_r != null) ...[
        const SizedBox(height: 8),
        Text(
            '${context.tr('Good next')}: ${(_r!['good_next'] as List).map((c) => context.tr('$c')).join(', ')}',
            style: const TextStyle(
                fontWeight: FontWeight.w600, color: kDarkGreen)),
        Text(
            '${context.tr('Avoid')}: ${(_r!['avoid'] as List).map((c) => context.tr('$c')).join(', ')}',
            style: TextStyle(color: Colors.red.shade800)),
        Text('${(_r!['why'] as Map)[lang]}'),
      ],
    ]);
  }
}

class _Insurance extends StatefulWidget {
  const _Insurance();

  @override
  State<_Insurance> createState() => _InsuranceState();
}

class _InsuranceState extends State<_Insurance> {
  final _sum = TextEditingController();
  final _acres = TextEditingController(text: '1');
  String _season = 'kharif';
  Map<String, dynamic>? _r;
  String? _error;

  @override
  void dispose() {
    _sum.dispose();
    _acres.dispose();
    super.dispose();
  }

  Future<void> _calc() async {
    final sum = double.tryParse(_sum.text.trim()),
        acres = double.tryParse(_acres.text.trim());
    if (sum == null || sum <= 0 || acres == null || acres <= 0) {
      setState(() => _error = context.tr(
          'Enter the sum insured per acre (from your bank) and the acres.'));
      return;
    }
    try {
      final r = await context
          .read<SessionState>()
          .api
          .insurancePremium(_season, sum, acres);
      if (mounted) {
        setState(() {
          _r = r;
          _error = null;
        });
      }
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    }
  }

  @override
  Widget build(BuildContext context) {
    final r = _r;
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      DropdownButtonFormField<String>(
        initialValue: _season,
        decoration: InputDecoration(labelText: context.tr('Season')),
        items: [
          DropdownMenuItem(
              value: 'kharif',
              child: Text(context.tr('Kharif (food / oilseed crops): 2%'))),
          DropdownMenuItem(
              value: 'rabi',
              child: Text(context.tr('Rabi (food / oilseed crops): 1.5%'))),
          DropdownMenuItem(
              value: 'commercial',
              child: Text(context.tr('Commercial / horticulture crops: 5%'))),
        ],
        onChanged: (v) => setState(() => _season = v ?? _season),
      ),
      Row(children: [
        Expanded(
            child: TextField(
                controller: _sum,
                keyboardType: TextInputType.number,
                decoration: InputDecoration(
                    labelText: context.tr('Sum insured per acre (Rs)')))),
        const SizedBox(width: 8),
        Expanded(
            child: TextField(
                controller: _acres,
                keyboardType:
                    const TextInputType.numberWithOptions(decimal: true),
                decoration: InputDecoration(labelText: context.tr('Acres')))),
      ]),
      const SizedBox(height: 8),
      FilledButton(
          style: FilledButton.styleFrom(backgroundColor: kGreen),
          onPressed: _calc,
          child: Text(context.tr('Calculate premium'))),
      if (_error != null)
        Text(_error!, style: const TextStyle(color: Colors.red)),
      if (r != null) ...[
        const SizedBox(height: 8),
        Text(
            context.tr('You pay Rs {pay} for a sum insured of Rs {sum}.',
                {'pay': r['farmer_pays'], 'sum': r['sum_insured']}),
            style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
        Text(
            context.tr(
                'The government pays the rest of the premium. Enrol through your bank or the Common Service Centre before the cut-off date.'),
            style: const TextStyle(fontSize: 12)),
      ],
    ]);
  }
}

/// Days and wages per worker from the diary's Labour entries (item = worker name, quantity = days).
class LabourBook extends StatelessWidget {
  const LabourBook({super.key});

  @override
  Widget build(BuildContext context) =>
      FutureBuilder<List<Map<String, dynamic>>>(
        future: context.read<SessionState>().api.labour(),
        builder: (context, snap) {
          final workers = snap.data ?? const [];
          if (workers.isEmpty) return const SizedBox.shrink();
          return SectionCard(
              title: 'Labour book',
              icon: Icons.groups_outlined,
              children: [
                for (final w in workers)
                  InfoRow(
                      '${w['name']}',
                      context.tr('{days} days • paid Rs {paid}', {
                        'days': w['days'],
                        'paid': (w['paid'] as num).round()
                      })),
                Text(
                    context.tr(
                        'Add labour in the diary: worker name as the item, days as the quantity, wages as the amount.'),
                    style:
                        const TextStyle(fontSize: 12, color: Colors.black54)),
              ]);
        },
      );
}
