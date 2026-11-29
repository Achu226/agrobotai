import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:flutter_onnxruntime/flutter_onnxruntime.dart';
import 'package:path_provider/path_provider.dart';

import 'api_client.dart';

/// PIL `Image.resize(size, BILINEAR)` of RGBA pixels -> RGB bytes, written out so the phone feeds the model exactly
/// what the server does (a cruder resize changed 10% of answers in testing). Separable triangle filter whose width
/// grows with the shrink factor, like PIL's antialiased bilinear.
Uint8List pilBilinear(Uint8List rgba, int w, int h, int ow, int oh) {
  List<(int, List<double>)> weights(int inSize, int outSize) {
    final scale = inSize / outSize;
    final fs = math.max(scale, 1.0);
    final support = fs; // bilinear support 1.0 x filter scale
    return List.generate(outSize, (i) {
      final center = (i + 0.5) * scale;
      final lo = math.max((center - support + 0.5).floor(), 0);
      final hi = math.min((center + support + 0.5).floor(), inSize);
      final ws = [
        for (var x = lo; x < hi; x++)
          math.max(0.0, 1 - ((x - center + 0.5) / fs).abs())
      ];
      final total = ws.fold(0.0, (a, b) => a + b);
      return (lo, [for (final v in ws) total == 0 ? 0.0 : v / total]);
    });
  }

  int clamp8(double v) => v < 0 ? 0 : (v > 255 ? 255 : v.round());
  final wx = weights(w, ow), wy = weights(h, oh);
  // horizontal pass, rounded to 8 bits like PIL
  final mid = Uint8List(ow * h * 3);
  for (var y = 0; y < h; y++) {
    for (var x = 0; x < ow; x++) {
      final (lo, ws) = wx[x];
      var r = 0.0, g = 0.0, b = 0.0;
      for (var k = 0; k < ws.length; k++) {
        final p = (y * w + lo + k) * 4;
        r += rgba[p] * ws[k];
        g += rgba[p + 1] * ws[k];
        b += rgba[p + 2] * ws[k];
      }
      final o = (y * ow + x) * 3;
      mid[o] = clamp8(r);
      mid[o + 1] = clamp8(g);
      mid[o + 2] = clamp8(b);
    }
  }
  final out = Uint8List(ow * oh * 3);
  for (var y = 0; y < oh; y++) {
    final (lo, ws) = wy[y];
    for (var x = 0; x < ow; x++) {
      var r = 0.0, g = 0.0, b = 0.0;
      for (var k = 0; k < ws.length; k++) {
        final p = ((lo + k) * ow + x) * 3;
        r += mid[p] * ws[k];
        g += mid[p + 1] * ws[k];
        b += mid[p + 2] * ws[k];
      }
      final o = (y * ow + x) * 3;
      out[o] = clamp8(r);
      out[o + 1] = clamp8(g);
      out[o + 2] = clamp8(b);
    }
  }
  return out;
}

/// RGB bytes (H x W x 3) -> normalised float tensor (1 x 3 x H x W), as src/onnx_backend.py does.
Float32List toTensor(
    Uint8List rgb, int w, int h, List<double> mean, List<double> std) {
  final t = Float32List(3 * w * h);
  for (var i = 0; i < w * h; i++) {
    for (var c = 0; c < 3; c++) {
      t[c * w * h + i] = (rgb[i * 3 + c] / 255.0 - mean[c]) / std[c];
    }
  }
  return t;
}

/// Temperature-scaled softmax and the server's rules: a disease name only at >= threshold, a crop only when its
/// classes together reach the threshold, Other_plant = not a supported plant (src/crop_classifier.py).
Map<String, dynamic> decide(List<double> logits, Map<String, dynamic> info) {
  final t = (info['temperature'] as num).toDouble();
  final z = [for (final v in logits) v / t];
  final mx = z.reduce(math.max);
  final e = [for (final v in z) math.exp(v - mx)];
  final sum = e.fold(0.0, (a, b) => a + b);
  final p = [for (final v in e) v / sum];
  final classes = (info['classes'] as List).cast<String>();
  final crops = (info['crops'] as Map).cast<String, dynamic>();
  final threshold = (info['threshold'] as num).toDouble();
  var top = 0;
  for (var i = 1; i < p.length; i++) {
    if (p[i] > p[top]) top = i;
  }
  final label = classes[top];
  final byCrop = <String, double>{};
  for (var i = 0; i < classes.length; i++) {
    final crop = classes[i] == info['other_plant']
        ? info['other_plant'] as String
        : crops[classes[i]] as String?;
    if (crop != null) byCrop[crop] = (byCrop[crop] ?? 0) + p[i];
  }
  final topCrop = byCrop.entries.reduce((a, b) => a.value >= b.value ? a : b);
  final otherPlant = label == info['other_plant'];
  return {
    'label': label,
    'display_name': (info['display_names'] as Map)[label] ?? label,
    'confidence': p[top] * 100,
    'sure': !otherPlant && p[top] >= threshold,
    'not_supported': otherPlant && p[top] >= threshold,
    'crop': topCrop.key != info['other_plant'] && topCrop.value >= threshold
        ? topCrop.key
        : null,
  };
}

/// The disease model on the phone (downloaded once from the laptop or Pi), for a first check with no connection.
class OfflineModel {
  OfflineModel._();
  static final instance = OfflineModel._();

  OrtSession? _session;
  Map<String, dynamic>? _info;

  Future<Directory> _dir() async => Directory(
      '${(await getApplicationDocumentsDirectory()).path}${Platform.pathSeparator}offline_model');
  Future<File> _file(String name) async =>
      File('${(await _dir()).path}${Platform.pathSeparator}$name');

  Future<bool> isReady() async {
    try {
      return await (await _file('model.onnx')).exists() &&
          await (await _file('info.json')).exists();
    } catch (_) {
      return false; // no storage (tests)
    }
  }

  /// Downloads the model and its class list from the server; false when the server has none.
  Future<bool> download(AgrobotApi api) async {
    final info = await api.phoneModelInfo();
    if (info['available'] != true) return false;
    final bytes = await api.phoneModelBytes();
    if (bytes.length != info['size'])
      throw const FormatException('The download was incomplete. Try again.');
    await (await _dir()).create(recursive: true);
    final tmp = await _file('model.onnx.part');
    await tmp.writeAsBytes(bytes, flush: true);
    await tmp.rename((await _file('model.onnx')).path);
    await (await _file('info.json')).writeAsString(jsonEncode(info),
        flush: true); // last: marks it complete
    await _session?.close();
    _session = null;
    _info = null;
    return true;
  }

  /// First check of a photo on the phone; null when the model is not downloaded.
  Future<Map<String, dynamic>?> classify(Uint8List jpeg) async {
    if (!await isReady()) return null;
    _info ??= jsonDecode(await (await _file('info.json')).readAsString())
        as Map<String, dynamic>;
    _session ??=
        await OnnxRuntime().createSession((await _file('model.onnx')).path);
    final info = _info!;
    final size = (info['image_size'] as List).cast<int>();
    final codec = await ui.instantiateImageCodec(jpeg);
    final frame = await codec.getNextFrame();
    final data =
        await frame.image.toByteData(format: ui.ImageByteFormat.rawRgba);
    final w = frame.image.width, h = frame.image.height;
    frame.image.dispose();
    if (data == null) return null;
    final rgb = pilBilinear(data.buffer.asUint8List(), w, h, size[0], size[1]);
    final input = await OrtValue.fromList(
        toTensor(
            rgb,
            size[0],
            size[1],
            (info['mean'] as List)
                .cast<num>()
                .map((e) => e.toDouble())
                .toList(),
            (info['std'] as List)
                .cast<num>()
                .map((e) => e.toDouble())
                .toList()),
        [1, 3, size[1], size[0]]);
    final out = await _session!.run({_session!.inputNames.first: input});
    final logits = (await out.values.first.asFlattenedList())
        .map((e) => (e as num).toDouble())
        .toList();
    await input.dispose();
    for (final v in out.values) {
      await v.dispose();
    }
    return decide(logits, info);
  }
}
