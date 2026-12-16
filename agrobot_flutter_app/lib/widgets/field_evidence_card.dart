import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n.dart';
import '../state/session_state.dart';
import 'common.dart';

/// Photo + field check (server: src/scan_evidence.py): did the weather and the Pi's sensor readings of the week
/// before this scan favour the disease the photo model found? It never changes the diagnosis.
class FieldEvidenceCard extends StatefulWidget {
  const FieldEvidenceCard({super.key, required this.scanId});

  final int scanId;

  @override
  State<FieldEvidenceCard> createState() => _FieldEvidenceCardState();
}

class _FieldEvidenceCardState extends State<FieldEvidenceCard> {
  late final Future<Map<String, dynamic>> _future = context.read<SessionState>().api.scanEvidence(widget.scanId);

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<Map<String, dynamic>>(
      future: _future,
      builder: (context, snap) {
        final e = snap.data;
        // Unsure scans have nothing to compare; a failed request (server offline) only hides this extra card
        if (snap.hasError || (e != null && e['code'] == 'not_sure')) return const SizedBox.shrink();
        if (e == null) return const LinearProgressIndicator();
        final (text, icon, colour) = _message(context, e);
        return SectionCard(
          title: context.tr('Photo + field check'),
          icon: Icons.thermostat,
          children: [
            Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Icon(icon, color: colour),
              const SizedBox(width: 8),
              Expanded(child: Text(text)),
            ]),
            if (e['ok'] == true) ...[
              const SizedBox(height: 6),
              Text(
                context.tr('Based on {w} days of village weather and {s} days of your field sensors.',
                        {'w': e['weather_days'], 's': e['sensor_days']}) +
                    (e['rain_known'] == true ? '' : ' ${context.tr('(no rain data)')}'),
                style: const TextStyle(fontSize: 12, fontStyle: FontStyle.italic),
              ),
            ],
          ],
        );
      },
    );
  }

  (String, IconData, Color) _message(BuildContext context, Map<String, dynamic> e) {
    final args = {'n': e['days'], 'k': e['favourable_days'], 'd': e['disease'],
        'list': ((e['favoured'] as List?) ?? const []).join(', ')};
    final grey = Colors.grey.shade700;
    return switch (e['ok'] == true ? e['verdict'] : e['code']) {
      'fits' => (context.tr('The weather favoured {d} on {k} of the last {n} days: it fits what the photo shows.', args),
          Icons.check_circle, Colors.green.shade800),
      'weak' => (context.tr('Only {k} of the last {n} days favoured {d}. Check a few more leaves to be sure.', args),
          Icons.help, Colors.orange.shade800),
      'does_not_fit' => (context.tr('None of the last {n} days favoured {d}. Check other leaves or scan again before spraying.', args),
          Icons.warning_amber, Colors.red.shade800),
      'watch' => (context.tr('Healthy now, but the last {n} days favoured {list}. Check leaves every 2-3 days.', args),
          Icons.visibility, Colors.orange.shade800),
      'calm' => (context.tr('The last {n} days did not favour common leaf diseases.', args), Icons.check_circle, Colors.green.shade800),
      'not_weather' => (context.tr('Weather does not drive this problem (virus or mite), so this check does not apply.'), Icons.info_outline, grey),
      'no_location' => (context.tr('Set your village in your profile to compare with the weather.'), Icons.location_off, grey),
      'no_data' => (context.tr('Past weather is not available now (no internet?).'), Icons.cloud_off, grey),
      _ => (context.tr('No weather rule for this disease yet.'), Icons.info_outline, grey),
    };
  }
}
