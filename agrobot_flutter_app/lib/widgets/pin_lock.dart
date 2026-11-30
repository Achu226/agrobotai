import 'dart:convert';
import 'dart:math';

import 'package:crypto/crypto.dart';
import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../l10n.dart';
import 'common.dart';

/// App PIN for phones shared in the family. Only a salted SHA-256 of the PIN is stored on the phone.
/// Forgotten PIN: sign out from the lock screen; signing in again with the account password clears the PIN.
class PinStore {
  static const _kHash = 'pin_hash', _kSalt = 'pin_salt';

  static String _hash(String pin, String salt) =>
      sha256.convert(utf8.encode('$salt:$pin')).toString();

  static Future<bool> isSet() async =>
      (await SharedPreferences.getInstance()).getString(_kHash) != null;

  static Future<void> set(String pin) async {
    final p = await SharedPreferences.getInstance();
    final r = Random.secure();
    final salt = base64Url.encode(List.generate(16, (_) => r.nextInt(256)));
    await p.setString(_kSalt, salt);
    await p.setString(_kHash, _hash(pin, salt));
  }

  static Future<bool> check(String pin) async {
    final p = await SharedPreferences.getInstance();
    final salt = p.getString(_kSalt), hash = p.getString(_kHash);
    return salt != null && hash != null && _hash(pin, salt) == hash;
  }

  static Future<void> clear() async {
    final p = await SharedPreferences.getInstance();
    await p.remove(_kHash);
    await p.remove(_kSalt);
  }
}

/// Shows [child] only after the PIN is entered; locks again when the app goes to the background.
class PinGate extends StatefulWidget {
  const PinGate({super.key, required this.child, required this.onForgot});

  final Widget child;
  final Future<void> Function() onForgot;

  @override
  State<PinGate> createState() => _PinGateState();
}

class _PinGateState extends State<PinGate> with WidgetsBindingObserver {
  bool? _locked;
  final _pin = TextEditingController();
  String? _error;
  int _tries = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    PinStore.isSet()
        .then((set) => mounted ? setState(() => _locked = set) : null);
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.paused) {
      PinStore.isSet().then(
          (set) => mounted && set ? setState(() => _locked = true) : null);
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _pin.dispose();
    super.dispose();
  }

  Future<void> _unlock() async {
    if (_tries >= 5) return;
    if (await PinStore.check(_pin.text.trim())) {
      setState(() {
        _locked = false;
        _error = null;
        _tries = 0;
      });
    } else {
      _tries++;
      setState(() => _error = context.tr(_tries >= 5
          ? 'Too many wrong PINs. Sign out and sign in with the password.'
          : 'Wrong PIN.'));
    }
    _pin.clear();
  }

  @override
  Widget build(BuildContext context) {
    if (_locked == null)
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    if (_locked == false) return widget.child;
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(mainAxisSize: MainAxisSize.min, children: [
              const Icon(Icons.lock_outline, size: 56, color: kGreen),
              const SizedBox(height: 12),
              Text(context.tr('Enter your app PIN'),
                  style: const TextStyle(
                      fontSize: 20, fontWeight: FontWeight.bold)),
              const SizedBox(height: 12),
              SizedBox(
                width: 200,
                child: TextField(
                  controller: _pin,
                  autofocus: true,
                  obscureText: true,
                  maxLength: 6,
                  textAlign: TextAlign.center,
                  keyboardType: TextInputType.number,
                  style: const TextStyle(fontSize: 28, letterSpacing: 8),
                  onSubmitted: (_) => _unlock(),
                ),
              ),
              if (_error != null)
                Text(_error!, style: const TextStyle(color: Colors.red)),
              FilledButton(
                  onPressed: _tries >= 5 ? null : _unlock,
                  child: Text(context.tr('Unlock'))),
              TextButton(
                  onPressed: () async {
                    await PinStore.clear();
                    await widget.onForgot();
                  },
                  child: Text(context.tr('Forgot PIN? Sign out'))),
            ]),
          ),
        ),
      ),
    );
  }
}

/// Set, change or remove the PIN (from the top bar).
Future<void> showPinSettings(BuildContext context) async {
  final set = await PinStore.isSet();
  if (!context.mounted) return;
  final ctrl = TextEditingController();
  final result = await showDialog<String>(
    context: context,
    builder: (ctx) => AlertDialog(
      title:
          Text(ctx.tr(set ? 'Change or remove the app PIN' : 'Set an app PIN')),
      content: TextField(
        controller: ctrl,
        obscureText: true,
        maxLength: 6,
        keyboardType: TextInputType.number,
        decoration:
            InputDecoration(labelText: ctx.tr('New PIN (4 to 6 digits)')),
      ),
      actions: [
        if (set)
          TextButton(
              onPressed: () => Navigator.pop(ctx, 'remove'),
              child: Text(ctx.tr('Remove PIN'))),
        TextButton(
            onPressed: () => Navigator.pop(ctx), child: Text(ctx.tr('Cancel'))),
        FilledButton(
            onPressed: () => Navigator.pop(ctx, ctrl.text.trim()),
            child: Text(ctx.tr('Save'))),
      ],
    ),
  );
  ctrl.dispose();
  if (result == null || !context.mounted) return;
  final messenger = ScaffoldMessenger.of(context);
  if (result == 'remove') {
    await PinStore.clear();
    messenger
        .showSnackBar(SnackBar(content: Text(context.tr('App PIN removed'))));
  } else if (RegExp(r'^\d{4,6}$').hasMatch(result)) {
    await PinStore.set(result);
    messenger.showSnackBar(SnackBar(
        content: Text(
            context.tr('App PIN saved. The app asks for it when opened.'))));
  } else {
    messenger.showSnackBar(
        SnackBar(content: Text(context.tr('The PIN must be 4 to 6 digits.'))));
  }
}
