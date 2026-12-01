import 'dart:convert';

/// UDP port the AGROBOTAI server announces itself on (src/lan_beacon.py BEACON_PORT).
const beaconPort = 8765;

/// Server port from an AGROBOTAI LAN beacon ({"service": "AGROBOTAI inference server", "port": 8000}),
/// or null when the datagram is anything else.
int? parseBeacon(List<int> data) {
  try {
    final msg = jsonDecode(utf8.decode(data));
    if (msg is! Map || msg['service'] != 'AGROBOTAI inference server')
      return null;
    final port = msg['port'];
    return port is int && port > 0 && port < 65536 ? port : null;
  } catch (_) {
    return null;
  }
}
