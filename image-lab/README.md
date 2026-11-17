# Chapter 9: offline image architecture lab

Requirements: Python 3.9+ standard library. No Docker daemon or network is needed.

From this directory, choose a new output path (its parent must already exist):

```sh
python3 image_lab.py ./lesson-layout
```

The script refuses to overwrite an existing output directory. It writes a tiny
OCI image-layout directory with index, manifest, configuration, and two compressed
layers. This is a NON-RUNNABLE teaching artifact: it contains text files and no
executable or OS userspace. Its platform metadata illustrates selection only.

The script follows stored descriptors, checks sizes and hashes, verifies Diff IDs,
and simulates replacement plus one simple whiteout in memory. It never extracts
archives to the filesystem and accepts no external archive input. Its narrow
layer simulation is not a general OCI unpacker (no opaque directories, hardlinks,
symlinks, xattrs, devices, or arbitrary archive members).

Output includes ten explicit checks. Re-running with another fresh output path
produces the same artifact bytes on the same Python/compression implementation;
compression output need not be identical across all library versions.

Read index.json, follow its manifest digest into blobs/sha256, then follow the
manifest's config and layer descriptors. Recompressing the same layer stream can
change its blob digest while preserving its uncompressed Diff ID. A configuration
change can change the manifest identity while reusing all layer descriptors.

The generated directory is disposable. The script performs no automatic cleanup.
