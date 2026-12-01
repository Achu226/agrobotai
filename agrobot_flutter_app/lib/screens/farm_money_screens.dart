import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n.dart';
import '../services/api_client.dart';
import '../state/session_state.dart';
import '../widgets/common.dart';

String _rs(num v) => '₹${v.round()}';

String _msg(Object e) => e is ApiException ? e.message : '$e';

/// Harvest and yield per plot and season, from the diary (harvest and sale entries).
class YieldScreen extends StatefulWidget {
  const YieldScreen({super.key});

  @override
  State<YieldScreen> createState() => _YieldScreenState();
}

class _YieldScreenState extends State<YieldScreen> {
  late Future<Map<String, dynamic>> _future =
      context.read<SessionState>().api.yields();

  void _reload() =>
      setState(() => _future = context.read<SessionState>().api.yields());

  Future<void> _setArea(String plot, num? current) async {
    final c = TextEditingController(text: current == null ? '' : '$current');
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('${context.tr('Plot size in acres')}: $plot'),
        content: TextField(
            controller: c,
            autofocus: true,
            keyboardType: const TextInputType.numberWithOptions(decimal: true)),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: Text(context.tr('Cancel'))),
          FilledButton(
              onPressed: () => Navigator.pop(ctx, true),
              child: Text(context.tr('Save'))),
        ],
      ),
    );
    final text = c.text.trim();
    c.dispose();
    if (ok != true || !mounted) return;
    final acres = double.tryParse(text);
    if (text.isNotEmpty && (acres == null || acres <= 0)) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(
          content: Text(context.tr('Enter the size as a number of acres.'))));
      return;
    }
    try {
      await context.read<SessionState>().api.setPlotArea(plot, acres);
      _reload();
    } catch (e) {
      if (mounted)
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(_msg(e))));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
          backgroundColor: kGreen,
          foregroundColor: Colors.white,
          title: Text(context.tr('Harvest & yield'))),
      body: FutureBuilder<Map<String, dynamic>>(
        future: _future,
        builder: (context, snap) {
          if (snap.connectionState != ConnectionState.done)
            return const Center(child: CircularProgressIndicator());
          if (snap.hasError) {
            return ListView(padding: const EdgeInsets.all(16), children: [
              MessagePanel(
                  icon: Icons.cloud_off,
                  title: 'Could not load the yield records',
                  message: _msg(snap.error!)),
            ]);
          }
          final rows = (snap.data!['rows'] as List? ?? const [])
              .cast<Map<String, dynamic>>();
          final best = rows.fold<double>(
              0,
              (m, r) => r['kg_per_acre'] is num && (r['kg_per_acre'] as num) > m
                  ? (r['kg_per_acre'] as num).toDouble()
                  : m);
          return ListView(padding: const EdgeInsets.all(12), children: [
            Text(
                context.tr(
                    'Add each harvest in the Diary (What was done: Harvest) with the crop and quantity, e.g. 8 quintal.'),
                style: TextStyle(fontSize: 12, color: Colors.grey.shade700)),
            const SizedBox(height: 8),
            if (rows.isEmpty)
              Text(context.tr('No harvest or sale records yet.'),
                  textAlign: TextAlign.center),
            for (final r in rows) _row(r, best, (snap.data!['areas'] as Map? ?? const {})['${r['plot']}'] as num?),
          ]);
        },
      ),
    );
  }

  Widget _row(Map<String, dynamic> r, double best, num? acres) {
    final kgAcre = r['kg_per_acre'] as num?;
    final profit = (r['profit'] as num? ?? 0);
    final perKg = r['profit_per_kg'] as num?;
    return SectionCard(
      title: '${r['plot']} • ${r['season']}',
      icon: Icons.agriculture,
      children: [
        if (r['crop'] != null)
          Text(context.tr('${r['crop']}'),
              style: const TextStyle(fontWeight: FontWeight.bold)),
        Text(
            '${context.tr('Harvest')}: ${(r['harvest_kg'] as num? ?? 0).round()} kg'),
        if ((r['unclear_entries'] as num? ?? 0) > 0)
          Text(
              context.tr(
                  '{n} harvest entries have no clear unit (use kg, quintal or ton).',
                  {'n': r['unclear_entries']}),
              style: TextStyle(fontSize: 12, color: Colors.orange.shade900)),
        if (kgAcre != null) ...[
          Text('${kgAcre.round()} kg/${context.tr('acre')}'),
          ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: LinearProgressIndicator(
                value: best > 0 ? kgAcre / best : 0,
                minHeight: 10,
                color: kGreen,
                backgroundColor: Colors.green.shade50),
          ),
        ] else
          TextButton.icon(
              onPressed: () => _setArea('${r['plot']}', acres),
              icon: const Icon(Icons.edit),
              label: Text(context.tr('Set plot size'))),
        Text(
            '${context.tr('Spent')} ${_rs(r['spent'] as num? ?? 0)} • ${context.tr('Earned')} ${_rs(r['earned'] as num? ?? 0)}'),
        Text(
            '${context.tr('Profit')}: ${profit < 0 ? '−' : ''}${_rs(profit.abs())}${perKg == null ? '' : ' • ${_rs(perKg)}/kg'}',
            style: TextStyle(
                fontWeight: FontWeight.bold,
                color: profit < 0 ? Colors.red.shade800 : kGreen)),
        if (kgAcre != null)
          TextButton(
              onPressed: () => _setArea('${r['plot']}', acres),
              child: Text(context.tr('Change plot size'))),
      ],
    );
  }
}

/// Price trend for one crop (latest price, own sales, village weekly averages) and the sell-alert target price.
class PricesScreen extends StatefulWidget {
  const PricesScreen({super.key});

  @override
  State<PricesScreen> createState() => _PricesScreenState();
}

class _PricesScreenState extends State<PricesScreen> {
  final _crop = TextEditingController();
  final _target = TextEditingController();
  Map<String, dynamic>? _data;
  String? _error;
  bool _busy = false;

  @override
  void dispose() {
    _crop.dispose();
    _target.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    final crop = _crop.text.trim();
    if (crop.isEmpty) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final d = await context.read<SessionState>().api.priceTrend(crop);
      if (!mounted) return;
      _target.text =
          d['target_rs_per_kg'] == null ? '' : '${d['target_rs_per_kg']}';
      setState(() => _data = d);
    } catch (e) {
      if (mounted) setState(() => _error = _msg(e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _saveTarget({bool remove = false}) async {
    final v = double.tryParse(_target.text.trim());
    if (!remove && (v == null || v <= 0)) {
      setState(() => _error =
          context.tr('Enter the target price as a number in Rs per kg.'));
      return;
    }
    try {
      await context
          .read<SessionState>()
          .api
          .setPriceTarget(_crop.text.trim(), remove ? null : v);
      await _load();
    } catch (e) {
      if (mounted) setState(() => _error = _msg(e));
    }
  }

  @override
  Widget build(BuildContext context) {
    final d = _data;
    final latest = (d?['latest'] as Map?)?.cast<String, dynamic>();
    final mine = (d?['mine'] as List? ?? const []).cast<Map<String, dynamic>>();
    final village =
        (d?['village'] as List? ?? const []).cast<Map<String, dynamic>>();
    final mandi = (d?['mandi'] as Map?)?.cast<String, dynamic>();
    final top = [
      for (final x in [...mine, ...village]) (x['rs_per_kg'] as num).toDouble()
    ].fold<double>(0, (a, b) => b > a ? b : a);
    Widget bar(String label, num v) => Padding(
          padding: const EdgeInsets.symmetric(vertical: 2),
          child: Row(children: [
            SizedBox(
                width: 92,
                child: Text(label, style: const TextStyle(fontSize: 12))),
            Expanded(
                child: ClipRRect(
                    borderRadius: BorderRadius.circular(4),
                    child: LinearProgressIndicator(
                        value: top > 0 ? v / top : 0,
                        minHeight: 10,
                        color: kGreen,
                        backgroundColor: Colors.green.shade50))),
            SizedBox(
                width: 56,
                child: Text('₹${v.toStringAsFixed(1)}',
                    textAlign: TextAlign.right)),
          ]),
        );
    return Scaffold(
      appBar: AppBar(
          backgroundColor: kGreen,
          foregroundColor: Colors.white,
          title: Text(context.tr('Crop prices'))),
      body: ListView(padding: const EdgeInsets.all(12), children: [
        Row(children: [
          Expanded(
              child: TextField(
                  controller: _crop,
                  textInputAction: TextInputAction.search,
                  onSubmitted: (_) => _load(),
                  decoration: InputDecoration(
                      labelText: context.tr('Crop'),
                      border: const OutlineInputBorder(),
                      isDense: true))),
          const SizedBox(width: 8),
          FilledButton(
              style: FilledButton.styleFrom(backgroundColor: kGreen),
              onPressed: _busy ? null : _load,
              child: Text(context.tr('Show'))),
        ]),
        const SizedBox(height: 8),
        if (_busy) const LinearProgressIndicator(),
        if (_error != null)
          Text(_error!, style: TextStyle(color: Colors.red.shade800)),
        if (d != null) ...[
          SectionCard(
              title: 'Latest price',
              icon: Icons.currency_rupee,
              children: [
                Text(
                    latest == null
                        ? context.tr('No price yet for this crop.')
                        : '₹${(latest['rs_per_kg'] as num).toStringAsFixed(1)}/kg • ${context.tr(latest['source'] == 'mandi' ? 'Mandi' : 'Village farmers')} • ${latest['date']}',
                    style: const TextStyle(
                        fontSize: 16, fontWeight: FontWeight.bold)),
                if (mandi != null &&
                    mandi['ok'] == false &&
                    mandi['code'] == 'not_configured')
                  Text(context.tr('Mandi prices are not set up on the server.'),
                      style:
                          TextStyle(fontSize: 12, color: Colors.grey.shade700)),
              ]),
          SectionCard(
              title: 'Sell alert',
              icon: Icons.notifications_active_outlined,
              children: [
                if (d['sell_now'] == true)
                  Text(
                      context.tr(
                          'The price is above your target. Good time to sell.'),
                      style: const TextStyle(
                          color: kGreen, fontWeight: FontWeight.bold)),
                TextField(
                    controller: _target,
                    keyboardType:
                        const TextInputType.numberWithOptions(decimal: true),
                    decoration: InputDecoration(
                        labelText: context.tr('Target price (Rs per kg)'),
                        isDense: true)),
                Row(children: [
                  FilledButton(
                      style: FilledButton.styleFrom(backgroundColor: kGreen),
                      onPressed: _saveTarget,
                      child: Text(context.tr('Save'))),
                  const SizedBox(width: 8),
                  if (d['target_rs_per_kg'] != null)
                    OutlinedButton(
                        onPressed: () => _saveTarget(remove: true),
                        child: Text(context.tr('Remove target'))),
                ]),
              ]),
          SectionCard(title: 'My sales', icon: Icons.sell_outlined, children: [
            if (mine.isEmpty)
              Text(context.tr(
                  'Record sales in the Diary (Sale) with the crop name, quantity and money received.')),
            for (final m in mine) bar('${m['date']}', m['rs_per_kg'] as num),
          ]),
          SectionCard(
              title: 'Village weekly average',
              icon: Icons.groups_outlined,
              children: [
                if (village.isEmpty)
                  Text(context.tr(
                      'Shown when 2 or more farmers of your village sold this crop in a week.')),
                for (final v in village)
                  bar('${v['week']}', v['rs_per_kg'] as num),
              ]),
        ],
      ]),
    );
  }
}
