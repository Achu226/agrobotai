import 'dart:typed_data';

import 'package:agrobot_flutter_app/services/photo_check.dart';
import 'package:flutter_test/flutter_test.dart';

Uint8List rgba(int w, int h, int Function(int x, int y) grey) {
  final out = Uint8List(w * h * 4);
  for (var y = 0; y < h; y++) {
    for (var x = 0; x < w; x++) {
      final g = grey(x, y), i = (y * w + x) * 4;
      out[i] = out[i + 1] = out[i + 2] = g;
      out[i + 3] = 255;
    }
  }
  return out;
}

void main() {
  test('flat grey is not sharp; a checkerboard is', () {
    final flat = measure(rgba(64, 64, (x, y) => 128), 64, 64);
    expect(flat.brightness, closeTo(128, 0.01));
    expect(flat.sharpness, 0);
    final checks = measure(rgba(64, 64, (x, y) => (x + y).isEven ? 40 : 200), 64, 64);
    expect(checks.sharpness, greaterThan(kMinSharpness));
  });

  test('problems name dark, bright, very blurry and slightly blurry photos', () {
    expect(problems((brightness: 120, sharpness: 300)), isEmpty);
    expect(problems((brightness: 10, sharpness: 300)).single, contains('too dark'));
    expect(problems((brightness: 250, sharpness: 300)).single, contains('too bright'));
    expect(problems((brightness: 120, sharpness: 2)).single, contains('very blurry'));
    expect(problems((brightness: 120, sharpness: 12)).single, contains('a little blurry'));
  });
}
