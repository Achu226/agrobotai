import 'dart:convert';

import 'package:agrobot_flutter_app/services/api_client.dart';
import 'package:agrobot_flutter_app/state/alerts_state.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'fakes.dart';

void main() {
  AgrobotApi api(RecordingClient c) =>
      AgrobotApi('http://h:8000', token: 't', client: c.client);

  test('yield, plot area and price endpoints use the right verbs and bodies',
      () async {
    final c = RecordingClient(
        (_) => jsonResponse({'rows': [], 'areas': {}, 'targets': {}}));
    final a = api(c);
    await a.yields();
    await a.setPlotArea('North', 2);
    await a.setPlotArea('North', null);
    await a.priceTrend('Tomato');
    await a.setPriceTarget('Tomato', 30);
    final r = c.requests;
    expect(r[0].url.path, '/api/v1/yield');
    expect('${r[1].method} ${r[1].url.path}', 'PUT /api/v1/plots/area');
    expect(jsonDecode(r[1].body), {'plot': 'North', 'acres': 2.0});
    expect(jsonDecode(r[2].body)['acres'], isNull);
    expect(r[3].url.queryParameters, {'crop': 'Tomato'});
    expect('${r[4].method} ${r[4].url.path}', 'PUT /api/v1/prices/target');
    expect(jsonDecode(r[4].body), {'crop': 'Tomato', 'rs_per_kg': 30.0});
    expect(r[4].headers['Authorization'], 'Bearer t');
  });

  test(
      'briefing returns the text; community post sends a multipart form; 409 keeps the server message',
      () async {
    final c = RecordingClient((r) {
      if (r.url.path == '/api/v1/briefing')
        return jsonResponse({'language': 'ta', 'text': 'வணக்கம்'});
      if (r.method == 'POST')
        return jsonResponse({
          'post': {'id': 5}
        }, 201);
      return jsonResponse(
          {'detail': 'Set your village in the profile first.'}, 409);
    });
    final a = api(c);
    expect(await a.briefing('ta'), 'வணக்கம்');
    expect(c.requests.last.url.queryParameters['language'], 'ta');
    final post = await a.postCommunity('hello', replyTo: 3, photo: fakePhoto);
    expect(post['id'], 5);
    final body = utf8.decode(c.requests.last.bodyBytes, allowMalformed: true);
    expect(
        body,
        allOf(contains('name="text"'), contains('name="reply_to"'),
            contains('name="file"')));
    await expectLater(
        a.community(),
        throwsA(isA<ApiException>()
            .having((e) => e.kind, 'kind', ApiErrorKind.conflict)
            .having((e) => e.message, 'message', contains('village'))));
  });

  test('community delete, photo and admin hide hit the right paths', () async {
    final c = RecordingClient((r) => r.url.path.endsWith('/photo')
        ? http200()
        : jsonResponse({'posts': []}));
    final a = api(c);
    await a.communityPhoto(4);
    await a.deleteCommunity(4);
    await a.adminCommunity();
    await a.hideCommunity(4, true);
    expect(c.requests.map((r) => '${r.method} ${r.url.path}').toList(), [
      'GET /api/v1/community/4/photo',
      'DELETE /api/v1/community/4',
      'GET /api/v1/admin/community',
      'POST /api/v1/admin/community/4/hide'
    ]);
  });

  testWidgets('price_target alert text in English and Tamil', (tester) async {
    final alert = {
      'code': 'price_target',
      'device': 'price-Tomato',
      'crop': 'Tomato',
      'value': 33.0,
      'threshold': 30.0
    };
    late String en, ta;
    for (final lang in ['en', 'ta']) {
      await tester.pumpWidget(Localizations(
          locale: Locale(lang),
          delegates: const [DefaultWidgetsLocalizations.delegate],
          child: Builder(builder: (context) {
            final t = alertText(context, alert);
            lang == 'en' ? en = t : ta = t;
            return const SizedBox();
          })));
    }
    expect(en,
        'Tomato price is Rs 33/kg - above your target Rs 30. Good time to sell.');
    expect(ta,
        'தக்காளி விலை கிலோ ₹33 - உங்கள் இலக்கு ₹30-ஐ விட அதிகம். விற்க நல்ல நேரம்.');
  });

  testWidgets('new sensor alerts have English and Tamil text', (tester) async {
    for (final code in ['plant_thirsty', 'frost', 'soil_hot']) {
      final alert = {'code': code, 'device': 'pi-1', 'value': 3.0};
      for (final lang in ['en', 'ta']) {
        late String t;
        await tester.pumpWidget(Localizations(
            locale: Locale(lang),
            delegates: const [DefaultWidgetsLocalizations.delegate],
            child: Builder(builder: (context) {
              t = alertText(context, alert);
              return const SizedBox();
            })));
        expect(t, contains('pi-1'));
        expect(t, isNot(contains(code)), reason: '$code has no text');
        expect(t, isNot(contains('{')), reason: '$code $lang has an unfilled gap');
        if (lang == 'ta') expect(t, contains('தண்ணீர்'));
      }
    }
  });
}

http200() => jsonResponse({});
