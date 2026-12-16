import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n.dart';
import '../services/api_client.dart';
import '../state/session_state.dart';
import 'common.dart';

/// Tank-mix check (server: src/tank_mix.py): can these sprays go in one tank, and in which order?
class TankMixCard extends StatefulWidget {
  const TankMixCard({super.key});

  @override
  State<TankMixCard> createState() => _TankMixCardState();
}

const _problemText = {
  'alkaline': 'Bordeaux mixture or lime is alkaline and spoils other pesticides. Spray it alone.',
  'sulphur_oil': 'Sulphur with oil (neem or spray oil) burns leaves. Never spray them together.',
  'fungal_bio_fungicide': 'Living fungus products (Trichoderma, Beauveria) are killed by fungicides. Spray them separately.',
  'bacterial_bio_copper': 'Living bacteria products (Bt, Pseudomonas) are killed by copper or antibiotics. Spray them separately.',
  'same_ingredient': 'The same chemical twice is a double dose. Use only one.',
  'banned': 'Banned in India. Do not use it.',
  'too_many': 'More than 3 products in one tank often clump or burn leaves. Split them into two sprays.',
  'unknown_form': 'Form not known. Add it from the label (WP, SC, EC, SL...) to the name.',
};

class _TankMixCardState extends State<TankMixCard> {
  final _text = TextEditingController();
  Map<String, dynamic>? _result;
  String? _error;
  bool _busy = false;

  @override
  void dispose() {
    _text.dispose();
    super.dispose();
  }

  Future<void> _check() async {
    final products = _text.text.split('\n').map((l) => l.trim()).where((l) => l.isNotEmpty).toList();
    if (products.length < 2 || products.length > 5) {
      setState(() => _error = context.tr('Write 2 to 5 products, one per line.'));
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final r = await context.read<SessionState>().api.tankMix(products);
      if (mounted) setState(() => _result = r);
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final r = _result;
    final verdict = r?['verdict'] as String?;
    final (label, colour, icon) = switch (verdict) {
      'do_not_mix' => ('Do not mix', Colors.red.shade800, Icons.dangerous),
      'careful' => ('Mix with care', Colors.orange.shade800, Icons.warning_amber),
      _ => ('No known clash', Colors.green.shade800, Icons.check_circle),
    };
    return SectionCard(
      title: context.tr('Tank-mix check'),
      icon: Icons.science_outlined,
      children: [
        Text(context.tr('Write the products you want to mix in one tank, one per line, with the form from the label.')),
        const SizedBox(height: 8),
        TextField(
          controller: _text,
          minLines: 3,
          maxLines: 5,
          decoration: InputDecoration(
              border: const OutlineInputBorder(), hintText: 'Mancozeb 75% WP\nImidacloprid 17.8% SL'),
        ),
        const SizedBox(height: 8),
        FilledButton.icon(
          onPressed: _busy ? null : _check,
          icon: const Icon(Icons.fact_check),
          label: Text(context.tr('Check mix')),
        ),
        if (_busy) const LinearProgressIndicator(),
        if (_error != null) Text(_error!, style: TextStyle(color: Colors.red.shade800)),
        if (r != null) ...[
          const SizedBox(height: 12),
          Row(children: [
            Icon(icon, color: colour),
            const SizedBox(width: 8),
            Text(context.tr(label), style: TextStyle(color: colour, fontWeight: FontWeight.bold, fontSize: 16)),
          ]),
          for (final p in (r['problems'] as List).cast<Map<String, dynamic>>())
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Text('• ${context.tr(_problemText[p['code']] ?? '${p['code']}')} '
                  '(${(p['products'] as List).join(', ')})'),
            ),
          if (verdict != 'do_not_mix') ...[
            const SizedBox(height: 10),
            Text(context.tr('Fill the tank half with water, then add in this order:'),
                style: const TextStyle(fontWeight: FontWeight.bold)),
            for (final (i, o) in (r['order'] as List).cast<Map<String, dynamic>>().indexed)
              Text('${i + 1}. ${o['product']} (${context.tr('${o['form']}')})'),
            Text(context.tr('Stir after each one, then fill up with water.')),
          ],
          const SizedBox(height: 8),
          Text(
            context.tr('Always do a jar test first: mix a little of each in a glass of water. If it clumps, separates or gets hot, do not mix. A label that says "do not mix" always wins.'),
            style: const TextStyle(fontSize: 12, fontStyle: FontStyle.italic),
          ),
        ],
      ],
    );
  }
}
