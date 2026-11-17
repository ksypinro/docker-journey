"""Image object graphs and filesystem traces for Chapter 9."""
from container_diagrams import figure as base_figure, steps as base_steps, boundary, arrow
from vm_diagrams import box


def figure(title, body, caption):
    return base_figure(title, body, caption).replace('diagram ct-figure', 'diagram ct-figure im-figure')


def steps(title, values, caption):
    return base_steps(title, values, caption).replace('diagram ct-figure', 'diagram ct-figure im-figure')


def grid(*items):
    return '<div class="ct-grid">'+''.join(items)+'</div>'


def twins(*items):
    return '<div class="vm-twins">'+''.join(items)+'</div>'


IM_DIAGRAMS = {
    'IM_ARCHITECTURE': figure('Image lifecycle · stored artifact becomes an execution input', grid(
        boundary('BUILD & ENCODE', box('Source + build graph', 'Inputs, dependencies, worker execution')+arrow()+box('Image exporter', 'Configuration + layer changesets')+arrow()+box('Manifest / optional index', 'Content-addressed object graph', 'vm-control')),
        boundary('DISTRIBUTE & PREPARE', box('Registry / image archive', 'References and content bytes')+arrow()+box('Resolve + verify', 'Platform and descriptor checks')+arrow()+box('Content store + snapshotter', 'Usable filesystem material', 'vm-control')),
        boundary('EXECUTE', box('Image + runtime request', 'Mounts, identity, limits, networks')+arrow()+box('Runtime + execution kernel', 'Process and resource enforcement')+arrow()+box('Application', 'Reads image files; writes only through permitted paths', 'vm-control'))
    ), 'Artifact identity, filesystem assembly, and runtime isolation are different contracts. A pull does not start a process, and an image does not contain a live network namespace.'),
    'IM_DESCRIPTOR': figure('Descriptor verification · hash the bytes you received',
        box('Parent object carries a descriptor', 'mediaType + digest + size + optional metadata', 'vm-control')+arrow('↓ fetch referenced object')+
        twins(box('Actual bytes', 'Check length and SHA-256 over the exact stored/transferred representation'),box('Expected interpretation', 'Verify supported media type and apply its format rules'))+arrow('↓ matching bytes are still not a publisher identity')+
        box('Trusted selection + byte verification + policy', 'Each supplies different evidence', 'vm-hardware'),
        'Reformatting JSON or recompressing a layer can change byte identity. Correct hashes do not prove benign code, authorized publication, or application readiness.'),
    'IM_PLATFORM': figure('One reference · different platform manifests',
        box('journey:release → index digest', 'A named release can reference a set of platform artifacts', 'vm-control')+arrow('↓ match requested platform and supported selection rules')+
        twins(boundary('LINUX / AMD64', box('Manifest A', 'Config A + ordered layer descriptors')+box('AMD64 userspace', 'Must actually match the declared execution target')),
              boundary('LINUX / ARM64', box('Manifest B', 'Config B + ordered layer descriptors')+box('ARM64 userspace', 'Separately built and tested variant')))+
        '<div class="vm-management">The index does not translate binaries. Emulation, native workers, and cross-compilation are separate mechanisms. Supporting metadata may also appear in an index arrangement.</div>',
        'Record both the approved top-level identity and the selected platform artifact. Matching tag/index does not mean two architectures ran identical binaries.'),
    'IM_GRAPH': figure('OCI object graph · references, not a single filesystem archive',
        box('Tag or digest reference', 'Distribution selects an index or manifest')+arrow()+box('Optional image index', 'References platform/supporting manifests')+arrow()+
        box('Platform manifest', 'References one configuration and an ordered layer list', 'vm-control')+arrow('↓ descriptor edges')+
        twins(boundary('CONFIGURATION OBJECT', box('Defaults + platform', 'User, command, environment, working directory')+box('rootfs + history', 'Diff IDs and construction metadata')),
              boundary('ORDERED LAYER OBJECTS', box('Layer 1 → Layer 2 → Layer 3', 'Changesets applied in order')+box('Reusable content', 'Other manifests may reference the same blobs'))),
        'Changing a child descriptor changes its parent bytes. A metadata-only image change can preserve all layer blobs while changing config, manifest, and possibly index identities.'),
    'IM_LAYERS': figure('Filesystem composition · immutable changesets and one merged result',
        grid(boundary('LAYER 1', box('/app/message.txt', 'Hello from layer one')+box('/app/obsolete.txt', 'Old bytes remain in this blob')),
             boundary('LAYER 2', box('/app/message.txt', 'Hello from layer two')+box('/app/.wh.obsolete.txt', 'Delete the lower-view obsolete path')),
             boundary('ASSEMBLED RESULT', box('/app/message.txt', 'Hello from layer two', 'vm-control')+box('No obsolete path', 'The lower blob itself is unchanged'))),
        'The layers are applied in order. A transport changeset is not necessarily one live mount. A container adds its own runtime storage and mounts above this artifact result.'),
    'IM_WHITEOUT': figure('Deletion changes visibility · it does not rewrite history',
        twins(boundary('RETAINED ARTIFACT GRAPH', box('Lower layer contains old bytes', 'Still addressable while referenced and accessible')+arrow()+box('Upper layer contains whiteout', 'Instruction to hide the lower-view path')),
              boundary('MERGED FILESYSTEM VIEW', box('Path lookup: absent', 'The deletion was applied', 'vm-control')+box('No ordinary .wh. marker file', 'Transport semantics are interpreted')))+
        '<div class="vm-management">Opaque-directory markers hide inherited directory entries. Runtime mounts can also hide files, but do so through a different mechanism and lifecycle.</div>',
        'This is why adding a secret and deleting it in a later retained layer is unsafe. A final directory listing is not evidence that all distributed copies were erased.'),
    'IM_DIGESTS': figure('Hash domains · name the object before comparing SHA-256 values',
        twins(boundary('TRANSPORT REPRESENTATION', box('gzip(tar bytes)', 'Serialized compressed layer blob')+arrow('↓ SHA-256')+box('Blob digest', 'Used by a manifest layer descriptor', 'vm-control')),
              boundary('UNCOMPRESSED CHANGESET', box('tar bytes', 'Paths, file contents, metadata, serialization')+arrow('↓ SHA-256')+box('Diff ID', 'Recorded in configuration rootfs', 'vm-control')))+arrow('↓ ordered Diff IDs can derive a Chain ID')+
        box('Config digest ≠ manifest digest ≠ index digest', 'Each hashes a different serialized object', 'vm-hardware'),
        'Recompression can change the blob digest while preserving the Diff ID. A Diff ID is not a hash of only the final visible file contents.'),
    'IM_PULL': steps('Pull and prepare · several distinct failure stages', [
        ('Resolve reference', 'Repository, tag/digest, authorization'),
        ('Select platform', 'Index entry and compatible manifest'),
        ('Retrieve content', 'Fetch missing blobs; reuse available content'),
        ('Verify descriptors', 'Media type, byte length, digest'),
        ('Unpack changesets', 'Safe path/link handling and layer semantics'),
        ('Prepare runtime filesystem', 'Snapshot/mount inputs; application not yet started')
    ], 'A conventional eager path. Lazy snapshotters defer selected content retrieval. Integrity checking does not replace safe unpacking or runtime isolation.'),
    'IM_SNAPSHOTS': figure('Storage architecture · content and snapshots are different objects',
        box('Image reference graph', 'Index/manifest/configuration/layer descriptors', 'vm-control')+arrow()+
        twins(boundary('CONTENT STORE', box('Addressed blobs', 'Compressed layers and metadata bytes')+box('Reference tracking', 'Retain content needed by images and operations')),
              boundary('SNAPSHOTTER / STORAGE DRIVER', box('Prepared image filesystem', 'Immutable reusable lower data or backend equivalent')+box('Container writable state', 'A separate active snapshot or upper area')))+arrow('↓ runtime receives a mountable view')+
        box('Root filesystem + explicit mounts', 'Volumes, bind mounts, and tmpfs have separate destinations/lifecycles', 'vm-hardware'),
        'Overlay, filesystem-native, block-oriented, userspace, and lazy backends have different mechanisms. Supported choices depend on the installed platform and integration.'),
    'IM_COPYUP': figure('First write to lower content · a common overlay path',
        grid(boundary('BEFORE WRITE', box('Lower: file A', 'Read-only image content')+box('Upper: no A', 'Reads resolve to the lower file')),
             boundary('FIRST MODIFICATION', box('Copy-up', 'Create an upper version as required')+arrow()+box('Apply the write', 'Operation and backend determine cost')),
             boundary('AFTER WRITE', box('Upper: changed A', 'Subsequent lookups use the upper version', 'vm-control')+box('Lower: original A', 'Unchanged and reusable by other instances'))),
        'Conceptual file-oriented copy-up. Metadata operations and kernel options can differ. OCI transport whiteouts and OverlayFS on-disk markers are not the same representation.'),
    'IM_ISOLATION': figure('Packaging versus enforcement · the image is one input',
        box('IMAGE', 'Files, numeric ownership/modes, user/command/environment defaults')+arrow('↓ combined with runtime configuration')+
        grid(box('Views', 'PID/mount/network/user namespaces and filesystem mounts'),box('Capacity', 'CPU/memory/task and other effective resource controls'),box('Authority', 'Credentials, capabilities, seccomp, mandatory policy'))+arrow('↓ execution-host kernel / selected sandbox')+
        box('Running application', 'Can use only the resources and interfaces its environment permits', 'vm-hardware')+
        '<div class="vm-management">EXPOSE is metadata, not a socket or host port mapping. Read-only image content does not make separately mounted volumes read-only.</div>',
        'The same digest can run with different mounts, networks, users, limits, and secrets. Image identity does not fully identify the deployment environment.'),
    'IM_PROMOTION': steps('Controlled release · precise artifact, deliberate updates', [
        ('Record inputs', 'Source, base, dependencies, builder configuration'),
        ('Build platform outputs', 'Produce filesystem/configuration and evidence'),
        ('Verify and test', 'Integrity, provenance policy, behavior per target platform'),
        ('Approve exact identity', 'Index/manifest digest plus platform scope'),
        ('Deploy with runtime contract', 'Mounts, limits, network, credentials, readiness'),
        ('Update or recover deliberately', 'Retain rollback artifacts; assess state/schema compatibility')
    ], 'Pinning an artifact selects fixed bytes; reproducing a build and recovering application state require additional evidence and procedures.'),
}
