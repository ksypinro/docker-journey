"""Build and inspect a tiny, non-runnable OCI layout using only Python 3.9+.

Only known in-memory sample layers are interpreted; no archive is extracted.
The destination must not exist. No Docker, network, mount, or root access is used.
"""
import gzip
import hashlib
import io
import json
import sys
import tarfile
from pathlib import Path

PREFIX = 'application/vnd.oci.image.'
LAYER = PREFIX + 'layer.v1.tar+gzip'
CONFIG = PREFIX + 'config.v1+json'
MANIFEST = PREFIX + 'manifest.v1+json'
INDEX = PREFIX + 'index.v1+json'


def digest(data):
    return 'sha256:' + hashlib.sha256(data).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def make_tar(files):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode='w', format=tarfile.USTAR_FORMAT) as archive:
        directory = tarfile.TarInfo('app/')
        directory.type = tarfile.DIRTYPE
        directory.mode = 0o755
        directory.mtime = 0
        archive.addfile(directory)
        for name, content in sorted(files.items()):
            entry = tarfile.TarInfo(name)
            entry.mode = 0o644
            entry.size = len(content)
            entry.mtime = 0
            archive.addfile(entry, io.BytesIO(content))
    return stream.getvalue()


def compress(data, level):
    stream = io.BytesIO()
    with gzip.GzipFile(fileobj=stream, mode='wb', filename='', mtime=0,
                       compresslevel=level) as output:
        output.write(data)
    return stream.getvalue()


def build(destination):
    destination = Path(destination)
    destination.mkdir(parents=False, exist_ok=False)
    blobs = destination / 'blobs' / 'sha256'
    blobs.mkdir(parents=True)

    def put(media_type, data):
        descriptor = {'mediaType': media_type, 'digest': digest(data), 'size': len(data)}
        (blobs / descriptor['digest'].split(':')[1]).write_bytes(data)
        return descriptor

    base_files = {'app/message.txt': b'Hello from layer one\n',
                  'app/obsolete.txt': b'Old bytes remain in the lower blob\n'}
    update_files = {'app/message.txt': b'Hello from layer two\n',
                    'app/.wh.obsolete.txt': b''}
    raw_layers = [make_tar(base_files), make_tar(update_files)]
    layer_descriptors = [put(LAYER, compress(raw, 6)) for raw in raw_layers]
    configuration = {
        'architecture': 'amd64', 'os': 'linux',
        'config': {'WorkingDir': '/app',
                   'Labels': {'org.opencontainers.image.title': 'Non-runnable teaching sample'}},
        'rootfs': {'type': 'layers', 'diff_ids': [digest(raw) for raw in raw_layers]},
        'history': [{'created_by': 'teaching sample: base files'},
                    {'created_by': 'teaching sample: replace and delete'},
                    {'created_by': 'teaching sample: set label', 'empty_layer': True}]
    }
    config_descriptor = put(CONFIG, encode(configuration))
    manifest = {'schemaVersion': 2, 'mediaType': MANIFEST,
                'config': config_descriptor, 'layers': layer_descriptors}
    manifest_descriptor = put(MANIFEST, encode(manifest))
    entry = dict(manifest_descriptor)
    entry['platform'] = {'os': 'linux', 'architecture': 'amd64'}
    entry['annotations'] = {'org.opencontainers.image.ref.name': 'lesson'}
    index = {'schemaVersion': 2, 'mediaType': INDEX, 'manifests': [entry]}
    (destination / 'oci-layout').write_bytes(encode({'imageLayoutVersion': '1.0.0'}))
    (destination / 'index.json').write_bytes(encode(index))

    def read_verified(descriptor):
        data = (blobs / descriptor['digest'].split(':')[1]).read_bytes()
        if digest(data) != descriptor['digest'] or len(data) != descriptor['size']:
            raise ValueError('Blob verification failed')
        return data

    # Follow descriptors from the stored index, then verify both hash domains.
    stored_index = json.loads((destination / 'index.json').read_bytes())
    stored_manifest = json.loads(read_verified(stored_index['manifests'][0]))
    stored_config = json.loads(read_verified(stored_manifest['config']))
    for descriptor, diff_id in zip(stored_manifest['layers'], stored_config['rootfs']['diff_ids']):
        unpacked = gzip.decompress(read_verified(descriptor))
        if digest(unpacked) != diff_id:
            raise ValueError('Diff ID verification failed')

    # Deliberately limited demonstration: exact sample names, regular files,
    # one directory, and one simple whiteout. NOT a general OCI unpacker.
    merged = {}
    expected = [base_files, update_files]
    for raw, expected_files in zip(raw_layers, expected):
        with tarfile.open(fileobj=io.BytesIO(raw), mode='r:') as archive:
            actual = {}
            for member in archive.getmembers():
                if member.isdir() and member.name.rstrip('/') == 'app':
                    continue
                if not member.isfile() or member.name not in expected_files:
                    raise ValueError('Unexpected member in generated sample')
                actual[member.name] = archive.extractfile(member).read()
            if actual != expected_files:
                raise ValueError('Generated layer differs from expected files')
            # Apply whiteouts against lower state before adding this layer's files.
            for name in actual:
                if name == 'app/.wh.obsolete.txt':
                    merged.pop('app/obsolete.txt', None)
            for name, data in actual.items():
                if name != 'app/.wh.obsolete.txt':
                    merged[name] = data

    recompressed = compress(raw_layers[0], 1)
    first_blob = read_verified(layer_descriptors[0])
    changed_config = dict(configuration)
    changed_config['config'] = {'WorkingDir': '/another-path'}
    changed_bytes = encode(changed_config)
    changed_manifest = dict(manifest)
    changed_manifest['config'] = {'mediaType': CONFIG, 'digest': digest(changed_bytes),
                                  'size': len(changed_bytes)}
    checks = {
        'all_descriptors_and_diff_ids_verified': True,
        'two_layers_three_history_entries': len(manifest['layers']) == 2 and len(configuration['history']) == 3,
        'replacement_visible': merged['app/message.txt'] == update_files['app/message.txt'],
        'deleted_path_absent_from_merged_view': 'app/obsolete.txt' not in merged,
        'deleted_bytes_remain_in_lower_blob': base_files['app/obsolete.txt'] in raw_layers[0],
        'recompression_changes_blob_digest': digest(recompressed) != digest(first_blob),
        'recompression_preserves_diff_id': digest(gzip.decompress(recompressed)) == digest(raw_layers[0]),
        'config_only_change_changes_manifest_digest': digest(encode(changed_manifest)) != manifest_descriptor['digest'],
        'config_only_change_preserves_layer_descriptors': changed_manifest['layers'] == manifest['layers'],
        'changed_bytes_fail_original_digest': digest(first_blob + b'changed') != layer_descriptors[0]['digest']
    }
    if not all(checks.values()):
        raise AssertionError(checks)
    return {'sample_is_runnable': False, 'index_digest': digest(encode(index)),
            'manifest_digest': manifest_descriptor['digest'],
            'config_digest': config_descriptor['digest'],
            'layer_blob_digests': [d['digest'] for d in layer_descriptors],
            'diff_ids': configuration['rootfs']['diff_ids'],
            'merged_files': {k: v.decode() for k, v in merged.items()},
            'checks': checks}


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python3 image_lab.py NEW_OUTPUT_DIRECTORY')
    print(json.dumps(build(sys.argv[1]), indent=2))
