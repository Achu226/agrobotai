import 'dart:typed_data';
import 'dart:ui' as ui;

/// Photo coach: the same brightness and sharpness the server measures (src/image_quality.py: mean luma and the
/// variance of the Laplacian on a 512 px wide grey copy), checked on the phone right after the photo is taken,
/// so a bad photo is retaken before it is sent or queued. The server still decides; these limits mirror its
/// calibration.json values. shortcut: fixed copies of the server limits; read them from /health if they are recalibrated.
const kMinBrightness = 27.0;
const kMaxBrightness = 239.0;
const kMinSharpness =
    30.0; // below: no leaf-disease diagnosis (pests are still checked)
const kSoftFloor = 5.0; // below: the server refuses the photo

/// (brightness 0-255, sharpness) of an RGBA image.
({double brightness, double sharpness}) measure(
    Uint8List rgba, int width, int height) {
  final grey = Float64List(width * height);
  var sum = 0.0;
  for (var i = 0; i < width * height; i++) {
    final g =
        0.299 * rgba[i * 4] + 0.587 * rgba[i * 4 + 1] + 0.114 * rgba[i * 4 + 2];
    grey[i] = g;
    sum += g;
  }
  var n = 0, mean = 0.0, m2 = 0.0;
  for (var y = 1; y < height - 1; y++) {
    for (var x = 1; x < width - 1; x++) {
      final i = y * width + x;
      final lap = grey[i - 1] +
          grey[i + 1] +
          grey[i - width] +
          grey[i + width] -
          4 * grey[i];
      n++;
      final d = lap - mean;
      mean += d / n;
      m2 += d * (lap - mean);
    }
  }
  return (brightness: sum / (width * height), sharpness: n > 1 ? m2 / n : 0);
}

/// Problems to tell the farmer before sending ('' keys of the app's text table); empty = the photo looks fine.
List<String> problems(({double brightness, double sharpness}) m) => [
      if (m.brightness < kMinBrightness)
        'Photo looks too dark. Move to better light and retake.',
      if (m.brightness > kMaxBrightness)
        'Photo looks too bright. Move into shade or turn off the flash and retake.',
      if (m.sharpness < kSoftFloor)
        'Photo is very blurry and will be refused. Hold the phone steady, tap the leaf to focus, retake.'
      else if (m.sharpness < kMinSharpness)
        'Photo is a little blurry: pests are checked, but no leaf-disease result. Retake for a disease check.',
    ];

/// Decodes a JPEG at 512 px wide (like the server) and returns its problems.
Future<List<String>> checkPhoto(Uint8List jpeg) async {
  final codec = await ui.instantiateImageCodec(jpeg, targetWidth: 512);
  final frame = await codec.getNextFrame();
  final data = await frame.image.toByteData(format: ui.ImageByteFormat.rawRgba);
  final w = frame.image.width, h = frame.image.height;
  frame.image.dispose();
  return data == null
      ? const []
      : problems(measure(data.buffer.asUint8List(), w, h));
}
