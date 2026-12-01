import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../l10n.dart';
import '../services/api_client.dart';
import '../state/session_state.dart';
import '../widgets/common.dart';

String _msg(Object e) => e is ApiException ? e.message : '$e';

/// Photo of a board post, loaded with the Bearer header like scan images.
class _PostPhoto extends StatefulWidget {
  const _PostPhoto(this.id);

  final int id;

  @override
  State<_PostPhoto> createState() => _PostPhotoState();
}

class _PostPhotoState extends State<_PostPhoto> {
  late final Future<Uint8List> _image =
      context.read<SessionState>().api.communityPhoto(widget.id);

  @override
  Widget build(BuildContext context) => FutureBuilder<Uint8List>(
        future: _image,
        builder: (context, snap) => SizedBox(
          width: 120,
          height: 120,
          child: ClipRRect(
            borderRadius: BorderRadius.circular(8),
            child: snap.hasData
                ? Image.memory(snap.data!,
                    fit: BoxFit.cover,
                    errorBuilder: (_, __, ___) =>
                        const Icon(Icons.image_not_supported_outlined))
                : snap.hasError
                    ? const Icon(Icons.image_not_supported_outlined)
                    : const Center(
                        child: CircularProgressIndicator(strokeWidth: 2)),
          ),
        ),
      );
}

/// Village farmer board: posts and replies of farmers in the same village.
class CommunityScreen extends StatefulWidget {
  const CommunityScreen({super.key});

  @override
  State<CommunityScreen> createState() => _CommunityScreenState();
}

class _CommunityScreenState extends State<CommunityScreen> {
  late Future<Map<String, dynamic>> _future =
      context.read<SessionState>().api.community();
  final _text = TextEditingController();
  int? _replyTo;
  Uint8List? _photo;
  bool _sending = false;

  @override
  void dispose() {
    _text.dispose();
    super.dispose();
  }

  void _reload() =>
      setState(() => _future = context.read<SessionState>().api.community());

  void _say(String m) =>
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(m)));

  Future<void> _pickPhoto() async {
    final file = await ImagePicker().pickImage(
        source: ImageSource.gallery, maxWidth: 1600, imageQuality: 85);
    if (file == null) return;
    final bytes = await file.readAsBytes();
    if (mounted) setState(() => _photo = bytes);
  }

  Future<void> _send() async {
    final text = _text.text.trim();
    if (text.isEmpty) return;
    setState(() => _sending = true);
    try {
      await context
          .read<SessionState>()
          .api
          .postCommunity(text, replyTo: _replyTo, photo: _photo);
      _text.clear();
      _replyTo = null;
      _photo = null;
      _reload();
    } catch (e) {
      if (mounted) _say(_msg(e));
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  Future<void> _delete(int id) async {
    try {
      await context.read<SessionState>().api.deleteCommunity(id);
      _reload();
    } catch (e) {
      if (mounted) _say(_msg(e));
    }
  }

  Widget _post(Map<String, dynamic> p, int? me, {bool reply = false}) {
    final id = p['id'] as int;
    return Padding(
      padding: EdgeInsets.only(left: reply ? 24 : 0, top: 6),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Expanded(
              child: Text(
                  '${p['author']} • ${'${p['created_at']}'.split('T').first}',
                  style: const TextStyle(
                      fontSize: 12, fontWeight: FontWeight.bold))),
          if (p['user_id'] == me)
            IconButton(
                tooltip: context.tr('Delete'),
                visualDensity: VisualDensity.compact,
                icon: const Icon(Icons.delete_outline),
                onPressed: () => _delete(id)),
        ]),
        Text('${p['text']}'),
        if (p['has_photo'] == true)
          Padding(
              padding: const EdgeInsets.only(top: 4), child: _PostPhoto(id)),
        if (!reply)
          TextButton(
              style: TextButton.styleFrom(visualDensity: VisualDensity.compact),
              onPressed: () => setState(() => _replyTo = id),
              child: Text(context.tr('Reply'))),
      ]),
    );
  }

  @override
  Widget build(BuildContext context) {
    final me = context.read<SessionState>().user?.id;
    return Scaffold(
      appBar: AppBar(
          backgroundColor: kGreen,
          foregroundColor: Colors.white,
          title: Text(context.tr('Village farmers'))),
      body: Column(children: [
        Expanded(
          child: RefreshIndicator(
            onRefresh: () async => _reload(),
            child: FutureBuilder<Map<String, dynamic>>(
              future: _future,
              builder: (context, snap) {
                if (snap.connectionState != ConnectionState.done)
                  return const Center(child: CircularProgressIndicator());
                if (snap.hasError) {
                  return ListView(padding: const EdgeInsets.all(16), children: [
                    MessagePanel(
                        icon: Icons.groups_outlined,
                        title: 'The village board is not available',
                        message: _msg(snap.error!),
                        color: Colors.orange),
                  ]);
                }
                final posts = (snap.data!['posts'] as List? ?? const [])
                    .cast<Map<String, dynamic>>();
                final tops = posts.where((p) => p['reply_to'] == null);
                return ListView(padding: const EdgeInsets.all(12), children: [
                  Text('${snap.data!['village'] ?? ''}',
                      style: const TextStyle(fontWeight: FontWeight.bold)),
                  if (tops.isEmpty)
                    Text(context.tr('No posts yet. Write the first one.')),
                  for (final t in tops)
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(10),
                        child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              _post(t, me),
                              // the server sends newest first; replies read oldest first under their post
                              for (final r in posts
                                  .where((p) => p['reply_to'] == t['id'])
                                  .toList()
                                  .reversed)
                                _post(r, me, reply: true),
                            ]),
                      ),
                    ),
                ]);
              },
            ),
          ),
        ),
        SafeArea(
          child: Padding(
            padding: EdgeInsets.fromLTRB(
                8, 4, 8, 4 + MediaQuery.of(context).viewInsets.bottom),
            child: Column(mainAxisSize: MainAxisSize.min, children: [
              if (_replyTo != null)
                Row(children: [
                  Expanded(
                      child: Text(context.tr('Replying to a post'),
                          style: const TextStyle(fontSize: 12))),
                  IconButton(
                      visualDensity: VisualDensity.compact,
                      icon: const Icon(Icons.close),
                      onPressed: () => setState(() => _replyTo = null)),
                ]),
              if (_photo != null)
                Row(children: [
                  SizedBox(
                      width: 48,
                      height: 48,
                      child: Image.memory(_photo!, fit: BoxFit.cover)),
                  IconButton(
                      icon: const Icon(Icons.close),
                      onPressed: () => setState(() => _photo = null)),
                ]),
              Row(children: [
                IconButton(
                    tooltip: context.tr('Add a photo'),
                    icon: const Icon(Icons.photo_outlined, color: kGreen),
                    onPressed: _pickPhoto),
                Expanded(
                    child: TextField(
                        controller: _text,
                        maxLength: 500,
                        minLines: 1,
                        maxLines: 3,
                        decoration: InputDecoration(
                            hintText:
                                context.tr('Write to your village farmers'),
                            counterText: '',
                            isDense: true))),
                IconButton(
                    tooltip: context.tr('Send'),
                    icon: _sending
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.send, color: kGreen),
                    onPressed: _sending ? null : _send),
              ]),
            ]),
          ),
        ),
      ]),
    );
  }
}

/// Admin: all posts of all villages; hide or show a post.
class CommunityModeration extends StatefulWidget {
  const CommunityModeration({super.key});

  @override
  State<CommunityModeration> createState() => _CommunityModerationState();
}

class _CommunityModerationState extends State<CommunityModeration> {
  late Future<List<Map<String, dynamic>>> _future =
      context.read<SessionState>().api.adminCommunity();

  void _reload() => setState(
      () => _future = context.read<SessionState>().api.adminCommunity());

  Future<void> _toggle(Map<String, dynamic> p) async {
    try {
      await context
          .read<SessionState>()
          .api
          .hideCommunity(p['id'] as int, p['hidden'] != true);
      _reload();
    } catch (e) {
      if (mounted)
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(_msg(e))));
    }
  }

  @override
  Widget build(BuildContext context) => RefreshIndicator(
        onRefresh: () async => _reload(),
        child: FutureBuilder<List<Map<String, dynamic>>>(
          future: _future,
          builder: (context, snap) {
            if (snap.connectionState != ConnectionState.done)
              return const Center(child: CircularProgressIndicator());
            if (snap.hasError) {
              return ListView(padding: const EdgeInsets.all(16), children: [
                MessagePanel(
                    icon: Icons.error_outline,
                    title: 'Could not load the village posts',
                    message: _msg(snap.error!)),
              ]);
            }
            final posts = snap.data!;
            return ListView(children: [
              if (posts.isEmpty)
                Padding(
                    padding: const EdgeInsets.all(16),
                    child: Text(context.tr('No posts yet.'))),
              for (final p in posts)
                ListTile(
                  title: Text('${p['text']}',
                      maxLines: 3, overflow: TextOverflow.ellipsis),
                  subtitle: Text(
                      '${p['author']} • ${p['location'] ?? ''} • ${'${p['created_at']}'.split('T').first}'),
                  trailing: TextButton(
                      onPressed: () => _toggle(p),
                      child: Text(
                          context.tr(p['hidden'] == true ? 'Show' : 'Hide'))),
                ),
            ]);
          },
        ),
      );
}
