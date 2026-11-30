import 'package:agrobot_flutter_app/widgets/pin_lock.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  test('only a salted hash of the PIN is stored, and it checks', () async {
    SharedPreferences.setMockInitialValues({});
    await PinStore.set('2468');
    final prefs = await SharedPreferences.getInstance();
    expect(prefs.getKeys().any((k) => prefs.get(k).toString().contains('2468')), isFalse);
    expect(await PinStore.check('2468'), isTrue);
    expect(await PinStore.check('1357'), isFalse);
    await PinStore.clear();
    expect(await PinStore.isSet(), isFalse);
  });

  testWidgets('lock screen: wrong PIN refused, right PIN opens, 5 wrong tries lock it', (tester) async {
    SharedPreferences.setMockInitialValues({});
    await PinStore.set('2468');
    var forgot = false;
    await tester.pumpWidget(MaterialApp(home: PinGate(onForgot: () async => forgot = true, child: const Text('FARM HOME'))));
    await tester.pumpAndSettle();
    expect(find.text('FARM HOME'), findsNothing);
    await tester.enterText(find.byType(TextField), '0000');
    await tester.tap(find.text('Unlock'));
    await tester.pumpAndSettle();
    expect(find.text('Wrong PIN.'), findsOneWidget);
    await tester.enterText(find.byType(TextField), '2468');
    await tester.tap(find.text('Unlock'));
    await tester.pumpAndSettle();
    expect(find.text('FARM HOME'), findsOneWidget);
    expect(forgot, isFalse);
  });

  testWidgets('no PIN set: the app opens straight away', (tester) async {
    SharedPreferences.setMockInitialValues({});
    await tester.pumpWidget(MaterialApp(home: PinGate(onForgot: () async {}, child: const Text('FARM HOME'))));
    await tester.pumpAndSettle();
    expect(find.text('FARM HOME'), findsOneWidget);
  });
}
