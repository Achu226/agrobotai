import 'dart:convert';

import 'package:agrobot_flutter_app/services/beacon.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('reads the port from an AGROBOTAI beacon and ignores anything else', () {
    expect(
        parseBeacon(utf8
            .encode('{"service": "AGROBOTAI inference server", "port": 8000}')),
        8000);
    expect(
        parseBeacon(utf8.encode('{"service": "other", "port": 8000}')), isNull);
    expect(
        parseBeacon(utf8.encode(
            '{"service": "AGROBOTAI inference server", "port": 70000}')),
        isNull);
    expect(
        parseBeacon(utf8.encode(
            '{"service": "AGROBOTAI inference server", "port": "8000"}')),
        isNull);
    expect(parseBeacon(utf8.encode('hello')), isNull);
    expect(parseBeacon([0xff, 0xfe]), isNull);
  });
}
