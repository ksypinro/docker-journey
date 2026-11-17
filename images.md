An image is a portable, content-addressed description of filesystem changes and execution defaults. It is not a running process, a miniature virtual machine, or an independent network stack. This chapter follows an image from build output through registry storage, platform selection, layer verification, filesystem assembly, and container execution.

The central distinction is between **artifact identity**, **filesystem composition**, and **runtime isolation**. A digest identifies bytes. Layers describe changes. A snapshotter makes those changes usable as storage. The runtime and kernel establish the process, mount, network, identity, and resource boundaries discussed in Chapters 6 and 7. Understanding where each responsibility begins prevents both incorrect security claims and expensive deployment mistakes.

We use Journey, the tutorial's web application, as the running example. Twelve diagrams explain the architecture; seven labs connect it to observable evidence. The first lab is a downloadable Python-only experiment that was executed during authoring. It creates a tiny, non-runnable OCI teaching artifact and verifies its descriptors, layer hashes, replacement behavior, and deletion markers without Docker or network access.

{{IM_OUTLINE}}

## 9.1 · Image, container, filesystem, and machine are different objects

An image supplies immutable artifact content and defaults. A container is a configured instance with its own lifecycle and selected runtime resources. Its root filesystem is one view assembled from image content and writable state. The execution machine supplies a kernel and physical capacity; it may itself be a VM.

These distinctions produce different operations. Pulling an image downloads/prepares content without starting its command. Creating a container records an instance. Starting launches execution. Removing that container does not necessarily remove the image, named volumes, registry content, or build cache. A tag change does not silently replace the code in an already-created container.

For Journey, one image can produce a local test instance and a staging instance. Both may contain the same `/app` files while receiving different database addresses, secrets, volumes, limits, and networks. Their image digest can match while their complete environments differ.

Likewise, two image artifacts can show the same visible application files while having different metadata, layer histories, or compression. Identical-looking directory listings do not imply identical manifest digests. Artifact equivalence must specify what is being compared: bytes, configuration, filesystem result, platform, or behavior.

**Mental model:** the image is a recipe result and distribution artifact. The container is an execution arrangement using that artifact. The filesystem is a resource view within that arrangement. The machine is the underlying execution environment. No one of these objects substitutes for the other three.

## 9.2 · The end-to-end architecture: from build result to process

{{IM_ARCHITECTURE}}

A builder evaluates source inputs and build instructions, producing filesystem results and metadata. An exporter encodes these into image objects. A registry or local archive carries them. The runtime host resolves the intended artifact and platform, verifies referenced content, and prepares storage. Finally, the container environment supplies process configuration and isolation around an application that uses the prepared files.

This path has multiple ownership boundaries. Build cache belongs to a builder. A registry tag belongs to a repository reference. A content store owns downloaded blobs. A snapshotter manages filesystem snapshots. A container runtime operates the execution environment. Application data may live in a volume or external service outside all image layers.

**Example:** a build succeeds on a remote builder but the local daemon cannot run the tag. The missing link may be output export/loading rather than a bad Dockerfile. **Another example:** a pull downloads all bytes but cannot unpack because local storage is exhausted. Artifact transfer succeeded while filesystem preparation failed.

The diagram is a common eager-download model. Some snapshotters fetch filesystem data lazily, moving selected I/O work from pull time to execution time. This changes performance and availability dependencies, not the need to verify identity and constrain runtime access.

An image architecture explanation must therefore include both the stored object graph and the live filesystem path. Treating an image as merely “a stack of folders” hides descriptors, metadata, platform selection, and distribution. Treating it as merely JSON hides the cost and semantics of turning it into files an application can read.

## 9.3 · Components and their responsibilities

| Component | Role | What it does not establish by itself |
| --- | --- | --- |
| Build frontend and solver | Translate instructions and evaluate dependencies | Runtime service readiness |
| Image exporter | Encode configuration, layers, manifests, and selected indexes | Trust in the resulting program |
| Registry/repository | Store and distribute references and content | A running application or private runtime network |
| Tag | Human-readable reference to a manifest or index | Immutable identity unless separately enforced by policy |
| Descriptor | State expected media type, digest, size, and optional metadata | Publisher authorization merely because its hash verifies |
| Image index | Group/select manifests, often by platform | Emulation or binary conversion |
| Platform manifest | Reference one configuration and an ordered layer list | A container process or mount namespace |
| Image configuration | Record platform, defaults, Diff IDs, and history | Enforcement of all runtime policy |
| Layer changeset | Encode filesystem additions, replacements, deletions, metadata | Isolation from a process allowed to read its files |
| Content store | Retain addressed blobs and references | An already-mounted root filesystem |
| Snapshotter/storage driver | Prepare filesystem views and writable snapshots | Durable application transactions |
| Kernel filesystem implementation | Resolve reads/writes under mount and permission rules | Separate network or PID views automatically |
| Runtime/Engine | Combine image defaults with requested execution settings | A universal safe policy for every workload |
| Volume/bind backend | Supply selected runtime data paths | Inclusion in the image or its export by default |
| Attestation/signature system | Associate evidence and trusted claims with artifacts | A substitute for explicit verification policy |

Each component answers a different question. “Which image?” is a reference/identity question. “Which bytes are visible at `/app`?” is a layer/mount question. “May this process write to `/data`?” requires runtime permissions and policy. “Can it connect to production?” is not answered by the image manifest.

Use this map when debugging. A wrong architecture, hidden file, failed permission check, moved tag, missing volume, and damaged blob are distinct failures even if every symptom appears after the same `docker run` command.

## 9.4 · OCI formats, Docker formats, archives, and live storage

OCI standardizes related but separate formats: descriptors, image manifests, indexes, configuration, layers, and an on-disk image layout. Docker also has distribution formats with closely related roles. Media types identify what kind of object a consumer should interpret; the words “Docker image” do not imply every serialized object uses the same media type or archive structure.

The OCI image layout includes an `oci-layout` marker, an `index.json`, and content-addressed blobs. It is an interchange organization, not a requirement that the running daemon's private storage directory look the same. See [OCI image layout](https://github.com/opencontainers/image-spec/blob/main/image-layout.md).

A registry API organizes transfer through repositories and addressed content. A Docker image-save archive is an export intended for compatible image-loading tools. A container filesystem export is another artifact with different information. A mounted OverlayFS tree is a live kernel view, not one of those archives.

**Important consequence:** changing serialization can change object digests even when a consumer reconstructs similar filesystem content. JSON bytes, compression, media types, configuration, and manifest descriptors all participate in identity. A conversion tool must be evaluated for which objects and associated metadata it preserves.

Use supported exporters and importers rather than assuming every tar file is interchangeable. BuildKit's [OCI and Docker exporters](https://docs.docker.com/build/exporters/oci-docker/) explicitly distinguish output layouts and driver support. The correct question is not “is this a tar?” but “which format and information contract does this tar implement?”

## 9.5 · Names, repositories, tags, and immutable references

A familiar reference has a registry location, repository path, and tag, such as `registry.example.com/team/journey:release-42`. This is a schematic example, not a real publication destination. A digest reference instead uses the repository followed by `@sha256:...`, where the full digest identifies the requested object.

The repository path provides context for distribution and access policy. The tag is a mutable name unless the registry enforces a separate immutability policy. Creating an additional local tag normally adds another reference to existing image content; it is not a full copy of all layers or a push to a remote registry. See [image tagging](https://docs.docker.com/reference/cli/docker/image/tag/).

`latest` has no inherent semantic guarantee of freshness, stability, approval, or compatibility. It is a tag name. A version-looking tag can also move if policy permits. A pull-policy choice and existing local image state affect which content a workflow uses at a particular time.

**Journey deployment:** record the approved content identity and relevant platform, then deploy that identity intentionally. Keep a readable release tag for people, but do not confuse its appearance with immutability. If a tag later points elsewhere, the original digest still identifies the old bytes, provided the registry retains and permits access to them.

Digest pinning does not make content permanently available. Repository deletion, garbage collection, revoked access, or registry failure can prevent retrieval. Identity and availability are different contracts. Release retention and recovery copies must be designed alongside version selection.

## 9.6 · Descriptors and hashes: identify exact bytes

{{IM_DESCRIPTOR}}

A descriptor names a target using fields such as `mediaType`, `digest`, and `size`, with optional annotations or platform information depending on context. Verification checks that the received object's length and digest match the expected descriptor. Interpretation also requires the correct supported media type. See the [OCI descriptor specification](https://github.com/opencontainers/image-spec/blob/main/descriptor.md).

For SHA-256, the digest is computed over the target bytes, not an abstract meaning assigned to those bytes. Reformatting JSON can change its digest without changing what a human reads. Compressing a tar stream differently can change a blob digest while preserving its uncompressed contents. The consumer should not parse, reformat, and then hash as though those transformed bytes were the original object.

The graph propagates changes upward: changing a configuration blob changes its descriptor; updating the manifest to reference that descriptor changes the manifest bytes and digest. An index that references the new manifest also changes. Unchanged layer blobs can still be reused.

Hash verification establishes consistency with the expected identity. It does not tell you whether that expected identity was selected by a trusted publisher or attacker. Verification therefore needs both a trusted reference/policy and correct byte checking. A malicious artifact can have perfectly valid hashes.

**Inspection exercise:** compare a file's raw-byte hash before and after adding a newline. Then compare a parsed JSON object before and after whitespace-only formatting. Semantic similarity and byte identity answer different questions; image tooling depends heavily on the latter.

## 9.7 · Indexes and platform selection

{{IM_PLATFORM}}

An image index references other manifests, often with platform selectors such as OS, architecture, and variant. It lets a single published reference group platform-specific outputs. A client selects a suitable entry according to its requested platform and supported matching rules. See the [OCI index specification](https://github.com/opencontainers/image-spec/blob/main/image-index.md).

The same tag can therefore lead an ARM64 laptop and an AMD64 server to different manifests. Both may be correctly following the same index. Comparing only the tag—or even only the index digest—does not prove that the same platform binary ran on both machines.

Platform metadata is not a compiler. If an entry claims ARM64 but contains an incompatible executable, selection does not repair the file. A compatible kernel ABI, userspace loader, libraries, and CPU execution path still matter. Foreign-architecture emulation is a separate facility with its own support and performance constraints.

Indexes can also include supporting artifact/attestation arrangements. Do not assume every referenced manifest is another runnable CPU variant. Inspect media types, annotations, and the producer's documented conventions before treating an unfamiliar entry as broken.

**Release evidence:** record the top-level approved object and the actual selected platform manifest. Testing only one variant of a multi-platform release does not automatically validate all the others. Native dependencies, compiled extensions, alignment assumptions, and optional libraries can differ even if both builds use the same source revision.

## 9.8 · The platform manifest: configuration plus ordered layers

{{IM_GRAPH}}

A platform image manifest references a configuration object and an ordered list of filesystem layer descriptors. Order matters: later changesets are applied over the earlier result. The manifest is not the filesystem itself, and its descriptors do not imply that the runtime mounts each compressed blob directly as a directory. See the [OCI manifest model](https://github.com/opencontainers/image-spec/blob/main/manifest.md).

Imagine Journey's layers adding base userspace, dependencies, and application files. The final view is a result of ordered filesystem operations, not a search through independent self-contained distributions. Removing or reordering an intermediate layer can change permissions, directory contents, symlinks, or dependency availability even if the final application file remains present.

A manifest can reuse layer descriptors that appear in another image. This is one reason distributing small application changes on top of shared dependencies can avoid re-transferring all content. Reuse is based on addressed content and backend rules, not merely on giving two layers similar names.

**Analysis example:** changing only the default working directory modifies configuration while leaving filesystem layer descriptors unchanged. The configuration digest changes, so the manifest identity changes too. The image can therefore be different even though its root filesystem bytes are the same. Section 9.29 verifies exactly this case in the offline lab.

A manifest digest identifies the manifest bytes and thereby its referenced graph under valid descriptor checking. It should not be casually substituted with the image ID reported for configuration content or with an index digest containing that manifest.

## 9.9 · Image configuration: defaults, platform, Diff IDs, and history

Image configuration records properties such as architecture/OS, execution defaults, root filesystem Diff IDs, and history. Runtime-oriented defaults can include environment values, working directory, user, entrypoint, and arguments. Docker-specific image metadata and instructions may add behavior beyond the portable OCI core. See [OCI image configuration](https://github.com/opencontainers/image-spec/blob/main/config.md).

A default is not an irrevocable security policy. The runtime request can override users, commands, environments, mounts, and network configuration according to engine rules. A non-root user setting is useful intent, but it does not make the daemon rootless. A port declaration does not create a listener or publish that port on the host.

History explains aspects of construction but is not a perfect reconstruction of source, full build provenance, or every executed operation. Some history entries represent metadata-only changes and have no filesystem layer. A history entry marked `empty_layer` should not be counted as another layer changeset.

**Example:** two layers add and modify files, then a metadata change records a label. The configuration can contain three history entries while the manifest has two layer descriptors. “One line of history equals one filesystem layer” is the wrong invariant. The offline lab uses this exact structure.

Configuration also participates in identity. Changing a label, default command, environment, or history field can change its digest even without altering application files. Avoid leaking secrets into metadata and avoid using image ID alone to infer a runtime's effective settings.

## 9.10 · Layers are filesystem changesets

{{IM_LAYERS}}

A layer describes changes to a filesystem: file and directory content, ownership/modes and other supported metadata, links, additions, replacements, and deletions encoded under the image format's rules. The transport representation is commonly a tar changeset, possibly compressed. It is not automatically a runtime mount, block-device snapshot, or complete root filesystem. See [OCI filesystem layers](https://github.com/opencontainers/image-spec/blob/main/layer.md).

Layer order defines the result. If layer A supplies `/app/message.txt` and layer B supplies another file at that path, the assembled result exposes B's version. A still exists as artifact content if referenced. A runtime's per-container writable snapshot adds yet another kind of change above the image's immutable material.

Tar metadata matters. The same visible text can be represented with different file ordering, timestamps, permissions, owner IDs, extended headers, or compression. Consequently, “I rebuilt the same source” is weaker than “I reproduced the same artifact bytes.” Reproducible builds need controlled inputs and serialization choices.

**Practical distinction:** a builder's internal snapshot may represent a filesystem state, while an exporter derives an image changeset from that state. Build cache records, snapshots, Dockerfile instructions, and exported layers are related but not identical lists. An optimizer or exporter can affect what appears in the final image.

For troubleshooting, inspect both the final path and its history across layers. A large deleted file, an unexpected owner, or a symlink replacement can be invisible in a simple final directory listing while still explaining artifact size or application behavior.

## 9.11 · Whiteouts, opaque directories, and hidden lower data

{{IM_WHITEOUT}}

OCI layers represent deletions with whiteout entries. A simple whiteout such as `app/.wh.obsolete.txt` tells an applying implementation to remove the lower-view `app/obsolete.txt`; the whiteout marker itself is not a normal application file in the merged result. An opaque-directory marker, `.wh..wh..opq`, hides inherited lower directory entries under the specified directory. Exact application rules belong to the [layer specification](https://github.com/opencontainers/image-spec/blob/main/layer.md).

These operations modify visibility in the assembled result. They do not reach backward and rewrite every lower blob. If a sensitive file was introduced in one retained layer and deleted in a later layer, the earlier artifact can still contain its bytes.

A whiteout is also different from a runtime mount hiding a directory. Layer deletion contributes to the image's assembled filesystem. Mounting a volume at `/app` changes a particular container's path view without changing the image artifact. Both can make a file disappear from a running container, but their causes and lifecycles differ.

**Directory example:** a lower directory contains `a.txt` and `b.txt`. An upper opaque directory with `c.txt` can produce a view with only `c.txt`. It is not equivalent to adding `c.txt` to an ordinary merged directory. A naive tar extraction sequence that ignores special markers will reconstruct the wrong filesystem.

The offline teaching program implements only one simple known whiteout, explicitly in memory. It does not claim to be a production unpacker for opaque directories, arbitrary paths, links, devices, or permissions. Correct general unpacking is a security-sensitive implementation problem, not just `tar -xf` repeated over layers.

## 9.12 · Blob digest, Diff ID, Chain ID, and image ID

{{IM_DIGESTS}}

| Identity | Input being identified | Typical use |
| --- | --- | --- |
| Layer blob digest | Exact distributed blob bytes, often compressed | Fetching, deduplication, transfer integrity |
| Diff ID | Uncompressed layer tar changeset bytes | Identify the uncompressed change represented in image config |
| Chain ID | Ordered chain derived from Diff IDs under defined rules | Distinguish a layer applied over different parent chains |
| Config digest / conventional image ID | Serialized configuration bytes | Local image metadata identity |
| Manifest digest | Serialized manifest bytes | Identify one artifact graph root |
| Index digest | Serialized index bytes | Identify a set of referenced manifests/platforms |

Recompressing the same uncompressed tar can change a blob digest without changing its Diff ID. Changing tar metadata changes the uncompressed bytes and can change both. Even the Diff ID is not simply a hash of final visible file contents.

For the OCI Chain ID model, the first layer's chain identity is its Diff ID; each following chain identity hashes the textual previous Chain ID, a space, and the next Diff ID. This represents order and parent context. Do not confuse that conceptual identity with every snapshotter's internal key or directory name. The [configuration specification](https://github.com/opencontainers/image-spec/blob/main/config.md) defines Diff ID and Chain ID conventions.

**Diagnostic question:** when a tool prints `sha256:...`, what object type does the value identify? Comparing two hex strings without naming their domains can produce false claims of corruption or success. A configuration ID and a repository manifest digest normally answer different questions even if both use SHA-256.

## 9.13 · Build graphs, cache, Dockerfile instructions, and history

A Dockerfile is an input to a build system. BuildKit translates its operations into a dependency graph, reuses eligible results, and executes required work through configured workers. The exporter then produces image metadata and layer content. There is no universal one-to-one relationship among Dockerfile lines, execution steps, history entries, cached results, and exported filesystem layers.

Metadata instructions can alter configuration without adding file content. A multi-stage build can execute many operations that do not appear as files in the selected final stage. Reused cache may skip execution while still producing the intended result. These distinctions explain why build logs and image history are different forms of evidence.

**Journey example:** install dependencies in an earlier build operation and copy frequently changed application source later. A source-only edit can preserve eligible dependency results. Changing the dependency manifest affects a different branch of the dependency model. External package indexes and network downloads still need controlled versions if the desired result is repeatable.

Cache validity is evaluated under the builder's input model. The passage of time does not automatically mean a cached package installation is invalid. Build-secret contents are not a general cache-invalidation input in the way developers often assume. See [cache invalidation](https://docs.docker.com/build/cache/invalidation/).

Read `docker history` as useful metadata, not an authoritative source checkout or a signed build transcript. A trustworthy release process records source identity, build configuration, dependency selection, builder policy, and resulting artifact identity. The final artifact graph is inspectable, but it cannot retroactively prove that every build input was benign.

## 9.14 · Pull, verify, and unpack: follow the bytes

{{IM_PULL}}

A conventional pull resolves the requested reference and platform, obtains the manifest/configuration, retrieves missing layer content, checks descriptors, and prepares filesystem data in the selected image store. Available content can be reused. The client/Engine workflow and pull policy determine when remote reference resolution occurs. See [Docker image pull](https://docs.docker.com/reference/cli/docker/image/pull/).

Verification and unpacking answer different questions. A verified compressed blob may still need decompression and safe application of its changeset. Digest correctness does not establish that the archive's file names, links, or metadata are safe to apply without restrictions. A production unpacker must handle path traversal, link interactions, special files, resource consumption, and format semantics correctly.

This also creates distinct failure stages. A reference can fail authentication; a platform selection can find no compatible manifest; a download can fail integrity; decompression can fail; snapshot preparation can run out of storage. A single progress display may obscure these separate responsibilities.

**Performance analysis:** slow first startup may result from network transfer, blob decompression, filesystem metadata work, lazy-fetch misses, or application initialization. Measure the stage before selecting a fix. Faster registry access will not necessarily fix slow local unpacking; pre-pulling content will not necessarily fix an application migration delay.

The [distribution specification](https://github.com/opencontainers/distribution-spec/blob/main/spec.md) defines artifact transfer behavior. It does not guarantee a particular storage driver, process isolation configuration, readiness check, or data recovery scheme on the consuming host.

## 9.15 · Content stores, image references, and retention graphs

A content store retains addressed bytes. Image metadata connects names to selected content. Snapshots retain usable filesystem state. Active operations and runtime objects hold references to resources they need. These form a retention graph rather than a simple directory named after each tag. See [containerd content flow](https://github.com/containerd/containerd/blob/main/docs/content-flow.md).

The same layer can be referenced by multiple images. Two tags can refer to one artifact. A build cache can retain content that is not currently tagged as an application image. Therefore deleting a tag or one stopped container may reclaim little or no physical space.

Content addressing enables reuse, but logical separation and authorization still matter. A registry may deduplicate stored bytes internally while enforcing repository-specific access. A shared blob digest does not grant a user permission to pull it through any repository. A local content store is also not an encryption mechanism or an authorization policy by itself.

**Capacity example:** a team rebuilds Journey daily with a stable base and small application changes. Unique application layers can accumulate while shared base content is stored once in a relevant backend. Summing the apparent size of every tagged image can double-count shared content. Conversely, ignoring old cache or snapshots can understate actual disk usage.

Use supported reporting and lifecycle commands. Editing daemon-owned content directories bypasses reference bookkeeping and can corrupt active workloads or caches. Diagnose what retains the bytes, then choose a scoped retention policy. The word “unused” must be interpreted relative to a particular store and set of references, not a guess based on the absence of a running container.

## 9.16 · Snapshotters, graph drivers, and storage architectures

{{IM_SNAPSHOTS}}

A snapshotter provides operations for preparing and managing filesystem snapshots and mount descriptions. The runtime uses these to construct a process-visible root. A legacy graph driver fills a related role in another Engine storage arrangement. The content store's compressed blobs and the snapshotter's usable filesystem data are not necessarily the same physical bytes or objects.

| Storage architecture | Mechanism to understand | Main tradeoff |
| --- | --- | --- |
| Overlay-style filesystem view | Immutable lower data plus writable upper state | Copy-up and filesystem metadata behavior |
| Filesystem-native snapshots | Underlying filesystem snapshot/clone features | Host filesystem support and administration |
| Block-oriented snapshot storage | Block-level allocation and snapshot relationships | Device capacity, allocation, and lifecycle complexity |
| Userspace/FUSE-based arrangement | Filesystem operations mediated through a userspace service | Compatibility, permissions, and performance profile |
| Lazy/remote snapshotter | Fetch needed content on demand | Faster initial availability versus runtime fetch dependency |

This table describes mechanism families, not a promise that each is supported by every Docker edition or platform. Choose from the installed stack's supported integrations. Rootless and Desktop environments can change the available implementation and location of storage.

Fresh Docker Engine 29.0+ installations use the containerd image store by default according to [current Docker documentation](https://docs.docker.com/engine/storage/containerd/); upgraded installations may retain legacy graph-driver configuration. Inspect the actual daemon before interpreting paths, image-store capabilities, or cleanup behavior.

A storage backend determines how filesystem state is realized; it does not replace network namespaces, process credentials, or cgroup limits. It is one component in the container boundary, with its own performance, integrity, and recovery requirements.

## 9.17 · OverlayFS reads, copy-up, writes, and deletion

{{IM_COPYUP}}

In a common OverlayFS arrangement, lower directories provide existing content, an upper directory records changes, and a merged mount presents one tree. A read can resolve to upper content when present or otherwise to a lower file. A first modification to a lower file can require copying it into the upper area. Further writes then affect the upper version. See [Docker's OverlayFS explanation](https://docs.docker.com/engine/storage/drivers/overlayfs-driver/).

This is usually file-oriented copy-up behavior, not a guarantee that changing one byte copies only one disk block. Details and optimizations depend on the operation, mount options, kernel, and backing filesystem. Metadata-only changes and directory operations have additional rules. The [kernel OverlayFS documentation](https://docs.kernel.org/filesystems/overlayfs.html) describes these subtleties.

**Example:** a large file is part of the image. The first write in a new container can incur substantial copy-up work, while a second write to its existing upper version behaves differently. A benchmark that measures only warm repeated writes may miss first-write cost. A database workload should be evaluated on its actual data mount/backend rather than assumed to benefit from image-layer sharing.

Deleting a lower file from the merged view hides it through the applicable upper representation; it does not edit the immutable image blob. The on-disk OverlayFS representation of whiteouts/opaque state is not identical to an OCI transport tar entry. Exporting and importing translates between representations.

Copy-on-write improves reuse but does not itself create a process or network sandbox. It isolates ordinary per-container root changes under the configured storage arrangement. Deliberately shared mounts, excessive host access, or a compromised kernel remain separate concerns.

## 9.18 · Ownership, permissions, links, and executable compatibility

Filesystem metadata is part of an image's behavior. Numeric owner IDs, modes, symlinks, executable bits, and supported attributes affect what the application can do. Usernames are interpreted through userspace databases; the kernel evaluates actual credentials and mappings. The same displayed username on two hosts is not a guarantee of equivalent ownership.

A file can exist but fail to execute because its interpreter or dynamic loader is missing. An executable can match the CPU architecture yet depend on unavailable libraries or kernel features. A script can name an interpreter path absent from a minimal image. These are artifact/runtime compatibility issues, not reasons to grant broad container privilege.

A symlink changes path resolution rather than duplicating target contents. Layer application must preserve its intended semantics without allowing malicious paths to escape extraction boundaries. Mounts can then alter what a symlink target resolves to at runtime. Inspect both the image and the container's actual mount view when behavior differs.

**Journey example:** the image owns `/app` as root and runs the server as UID 10001. Read/execute permissions may permit normal startup while writes to `/app` fail. A writable data directory must be prepared with appropriate ownership or mounted with a compatible data policy. Changing the image's `USER` does not automatically chown every path.

Minimal images can reduce unnecessary files and tools, but they also change debugging and dependency assumptions. “No shell” is a useful packaging property, not proof that the application cannot invoke system calls, access mounted secrets, or communicate over permitted networks.

## 9.19 · What images isolate—and what runtime mechanisms isolate

{{IM_ISOLATION}}

| Property | Image contribution | Actual runtime enforcement or limitation |
| --- | --- | --- |
| Dependency/filesystem packaging | Supplies userspace files and defaults | Root mount construction and selected mounts determine the visible tree |
| Per-instance root writes | Provides immutable starting content | Writable snapshot/backend separates ordinary instance changes |
| Process IDs and visibility | No private PID space in the stored artifact | PID namespace and process-access rules |
| Network interfaces, routes, ports | Metadata may document intended ports | Network namespace, attachment driver, routing, and policy |
| UID/GID authority | User default and file ownership | Runtime credentials, mappings, capabilities, mandatory policy |
| Memory access | Supplies application code/libraries | Process virtual-memory protection and permitted interfaces |
| CPU/memory consumption | No enforced quota encoded by a layer | Effective cgroup/resource policy and host capacity |
| Syscall surface | Determines what code may try to invoke | Seccomp, kernel permissions, and sandbox architecture |
| Persistent data | Can supply seed files | Volumes/backends and application consistency rules |
| Secrets and encryption | Can accidentally contain sensitive bytes | Secret delivery, access control, encryption, and key management |

An image is a useful packaging boundary because it makes userspace inputs explicit. It is not, by itself, an isolation boundary for an executing adversarial process. The same artifact can run with a private network, host networking, no network, a read-only root, a writable root, or dangerous host mounts.

**Concrete comparison:** starting Journey twice from one digest ordinarily gives two runtime environments, each with selected process/network views and writable state. Giving both the same volume intentionally joins one storage resource. Giving one the Docker socket changes its authority dramatically without changing a single image byte.

Analyze image design and runtime policy together. An immutable artifact improves repeatability; a constrained runtime limits allowed operations. Neither automatically supplies the other, and both depend on trusted implementation components.

## 9.20 · Mount masking, read-only roots, volumes, and seeding

A mount placed at a path changes what a process sees there. If the image contains `/app/config.json` but a bind mount covers `/app`, the mounted directory's contents become visible instead. The image bytes remain in the artifact. Removing the runtime mount can reveal the image view again; it does not restore deleted files in the external source directory.

Bind mounts and volumes have different lifecycle and population semantics. An empty volume mounted over a non-empty image directory can be populated from that directory under Docker's documented rules, unless copying is disabled. A bind mount does not behave as a generic automatic image-to-host copy. See [bind mounts](https://docs.docker.com/engine/storage/bind-mounts/) and [volume population](https://docs.docker.com/engine/storage/volumes/).

This matters during upgrades. A volume seeded by version 1 can continue to expose old data when version 2 changes the underlying image directory. Rebuilding the image does not automatically migrate persistent state. Applications need an explicit migration or initialization design.

A read-only root constrains writes to that root view. Separate writable mounts can still accept data. A temporary tmpfs can coexist with an immutable application root and a durable data volume. This is often a useful separation of purposes, but the complete mount list defines the actual behavior.

**Debugging test:** compare image files, container mounts, and the specific covering mount for the failing path. If a file appears missing only at runtime, inspect mount masking before rebuilding. If a configuration change never takes effect, check whether a persistent mounted directory is overriding the new image content.

## 9.21 · Network metadata is not a network namespace

Images can document intended ports through metadata such as `EXPOSE`, and applications can carry default listening settings in code or configuration. Neither creates a running socket, network interface, bridge, firewall rule, or published host endpoint. Those require execution and runtime/network configuration.

For Journey, the image may document port 8080. The application must actually listen on an appropriate address and port. Publishing host `127.0.0.1:18080` to container port 8080 is another operation. Connecting to a database requires a reachable destination, name resolution where needed, and application credentials.

Changing only a port declaration can change image metadata and identity without fixing a server that binds the wrong interface. Conversely, two containers with the same image can publish different host endpoints or join different networks. The artifact does not determine their complete reachability.

Network dependencies also affect build reproducibility. A build command downloading packages exercises the builder's network path and available credentials, not the future container's published ports. Blocking runtime egress does not retroactively constrain what a trusted or malicious build step already fetched or transmitted.

The distinction is especially important for security review: a small or signed image does not imply restricted network access. A private image registry does not create a private application network. Registry access control protects artifact retrieval; runtime network policy controls connections by executing workloads. Name the particular boundary before claiming it is isolated.

## 9.22 · Multi-platform artifacts, emulation, and cross-compilation

Multi-platform publication packages separately built variants under an index. Native builders can produce each target on matching hardware, emulation can execute foreign instructions under supported conditions, and cross-compilation can generate target binaries without executing them natively during compilation. These are different build strategies with distinct limitations. See [Docker multi-platform builds](https://docs.docker.com/build/building/multi-platform/).

An index does not make one AMD64 executable into an ARM64 executable. It provides selection among variants. Emulation can help execute a foreign variant, but it changes the execution path and can affect performance, syscall support, debugging, and test coverage. Cross-compiling one binary does not automatically cross-build every native dependency.

For Python Journey images, many dependencies are pure Python, while some packages or database libraries may use compiled extensions or platform-specific wheels. The same requirements file can resolve different platform artifacts. A successful build on both platforms is weaker evidence than successful application and integration tests on both intended execution paths.

OS compatibility is another axis. Linux image userspace needs a compatible Linux kernel environment. Windows images have their own host/version/isolation constraints. CPU architecture metadata alone is not a complete portability contract.

**Release comparison:** distinguish source equivalence, dependency equivalence, platform manifest identity, and observed behavior. It can be correct for two variants to have different files and digests while implementing the same service contract. It can also be incorrect for a variant to be labeled as supported merely because an index entry exists.

## 9.23 · Reproducibility, digest pinning, and controlled updates

{{IM_PROMOTION}}

Repeatable selection and reproducible builds are related but separate. Pinning an existing image digest selects fixed addressed content. Rebuilding from source and producing the same bytes requires control over inputs, toolchains, timestamps, dependency resolution, build arguments, environment, compression, and metadata.

A fixed base-image digest does not pin packages downloaded later from an unversioned repository. A source commit does not necessarily pin transitive dependencies. A cached build can repeat yesterday's result without proving a fresh build would do the same. Record the relevant inputs rather than using one immutability mechanism as a universal guarantee.

Digest pinning also freezes known flaws until an intentional update is made. A robust workflow tracks upstream changes, rebuilds/tests the candidate, records the approved artifact, and promotes it deliberately. Docker's [build best practices](https://docs.docker.com/build/building/best-practices/) discusses base selection, updates, and pinning.

**Journey example:** approve a candidate digest after application tests and dependency review. Deployment uses that digest with versioned runtime configuration. A readable release tag can point to it, but production selection does not depend on the tag remaining unchanged. Keep the prior approved artifact available for rollback analysis.

Rollback still has state constraints. An older image may not understand a migrated database schema or changed external API. Artifact identity makes the code choice precise; it does not make state transitions reversible. Record compatibility and recovery requirements alongside the image reference.

## 9.24 · Deleted secrets, build contexts, and cache exposure

If a build copies a credential into an exported layer and deletes it later, the final filesystem may hide the path while the earlier layer retains the bytes. Whiteouts explain why deletion is not retroactive erasure. Environment values, labels, history, logs, and exported build cache can expose sensitive information through other paths.

Prevent unnecessary sensitive inputs from entering the build context. A later cleanup cannot undo sending a file to a remote builder that already received it. `.dockerignore` and a deliberately scoped context reduce accidental transmission, while dependency tooling and build scripts still need explicit credential handling.

BuildKit secret and SSH mounts provide controlled build-time access without requiring ordinary copying into image layers. They do not stop an untrusted build instruction from reading a granted secret and writing or transmitting it elsewhere. Trust the code receiving the secret and scope its permissions. See [build secrets](https://docs.docker.com/build/building/secrets/).

**Response to exposure:** treat the credential as compromised according to its authority, rotate/revoke it, identify affected artifacts/caches/logs, and publish corrected artifacts. Merely replacing a visible file or moving a tag does not prove every copy disappeared. This is an architectural consequence of content distribution and retention.

Runtime secrets are a separate lifecycle. A secret mounted when the container starts need not exist in the image, but the running process can still access it according to policy. Image scanning cannot prove that runtime credential delivery is safe, and a read-only root does not make an intentionally mounted secret unreadable.

## 9.25 · SBOMs, provenance, signatures, and evidence binding

An SBOM describes software composition under a tool's detection/modeling scope. Provenance records selected claims about how an artifact was built. A signature authenticates a statement under a key or identity system and verification policy. A vulnerability scan reports findings according to its databases and matching rules. None is identical to the artifact digest.

Attestations can be associated with image artifacts through supported manifest/index/referrer arrangements. Their storage and discovery depend on producer, registry, and consumer capabilities. Do not assume every tool preserves all attached evidence when copying, exporting, loading, or selecting just one platform. See [Docker build attestations](https://docs.docker.com/build/metadata/attestations/).

**Verification question:** what exact subject digest does the statement cover? Evidence about an index, a platform manifest, and a different rebuild are not automatically interchangeable. Verify the expected signer/identity and policy, then connect the accepted statement to the artifact actually deployed.

An SBOM can be incomplete; provenance can faithfully describe an untrusted builder; a valid signature can authorize software with known flaws. These artifacts strengthen evidence when interpreted correctly, but they are not substitutes for application testing, runtime restrictions, or vulnerability response.

For Journey, retain the approved artifact identity, relevant platform results, software-composition evidence, build-input record, and deployment configuration. Treat this as an auditable chain of claims. The goal is to answer why these bytes are trusted for this environment, not merely to collect metadata files with reassuring names.

## 9.26 · Image size, transfer size, shared disk use, and startup cost

Several different sizes are often called “image size.” Registry transfer size concerns distributed blobs and compression. Unpacked image data occupies filesystem storage. Container writable changes occupy another category. Shared lower content may be counted by several logical images while stored once in a particular backend. Build cache, logs, and volumes add further consumption.

| Measurement | What it helps answer | What it does not directly tell you |
| --- | --- | --- |
| Compressed blob bytes | How much missing content must transfer | Final disk use or application memory |
| Uncompressed changeset bytes | Artifact data before transport compression | Unique physical blocks allocated on the host |
| Logical image size | Content associated with the image under tool semantics | Sum of exclusive storage to free by deleting one tag |
| Shared versus unique storage | Reuse and retention in the selected backend | Other builders' or registries' usage |
| Writable container size | Instance-specific root changes | Mounted volume data or all log storage |
| Working-set memory | Runtime application pressure | Image download size |

Compression trades bandwidth against CPU and compatibility. Fewer bytes can reduce transfer time, but decompression and metadata application still take work. Lazy fetching can reduce initial retrieval while introducing runtime misses. A tiny image can start slowly because the application performs expensive initialization.

Reducing unnecessary dependencies is useful when it reduces transfer, storage, maintenance, or attack surface. Flattening every image into one large layer can sacrifice reuse between versions. Conversely, excessive changes that invalidate large dependency layers can make small source edits expensive to distribute.

Measure the actual deployment path: cold host versus warm host, shared base present versus absent, local storage type, network latency, and application readiness. Optimize the observed bottleneck. Image size alone is not a universal predictor of startup performance, runtime speed, memory use, or security quality.

## 9.27 · Garbage collection, tag deletion, and retention policy

Content-addressed systems retain objects through references. A tag can reference a manifest; a manifest references config/layers; snapshots and active operations can retain runtime storage; build caches have their own relationships. Removing one name does not imply that every referenced byte becomes reclaimable immediately.

Local image removal and registry tag deletion act on different systems. A registry can retain untagged manifests or blobs until its own policies and garbage collection run. A local daemon can keep shared data needed by another image or container. A builder can retain cache independently of local runtime tags.

**Operational scenario:** Journey's old tag is deleted, but storage barely changes. That can be correct if its layers remain shared with another release or still referenced elsewhere. The alternative scenario also matters: deleting untagged artifacts too aggressively can remove a digest needed for rollback or an attachment needed for verification.

Define retention by lifecycle: active deployments, approved rollback artifacts, release evidence, development images, build cache, and abandoned temporary data. Each category has different durability and cleanup requirements. A broad prune is not an architectural analysis, particularly on a shared host.

Before cleanup, inspect the specific daemon/builder/registry and understand its report. Do not infer reclaimable space by summing logical image sizes. Do not manually remove internal blob or snapshot directories to force a number to shrink. Supported tooling can preserve graph invariants only when its metadata remains intact.

## 9.28 · Save/load, export/import, commit, and backup

| Operation family | Main output or effect | Key information boundary |
| --- | --- | --- |
| Image save/load | Image archive and restored image/tag information | Platform and format support depend on tool/store/version |
| Container export/import | Filesystem-oriented archive and imported filesystem image | Does not preserve the original image graph and configuration contract as save/load does |
| Container commit | New image from selected container changes/settings | Mounted-volume data is not included |
| OCI layout export | Standardized content graph layout | Consumer must support the intended format/features |
| Application backup | Consistent recoverable application data | Requires data-specific capture and restore procedures |

Docker's [save](https://docs.docker.com/reference/cli/docker/image/save/) and [load](https://docs.docker.com/reference/cli/docker/image/load/) commands preserve image-oriented information under their supported formats. A container [export](https://docs.docker.com/reference/cli/docker/container/export/) does not export mounted volume contents; when a volume covers an image directory, the underlying directory can be exported instead. A [commit](https://docs.docker.com/reference/cli/docker/container/commit/) likewise excludes mounted-volume data.

This can be surprising: the files visible in a running container are not necessarily the files included in a root filesystem export. Mount topology and archive scope decide the result. The export is also not the running process's memory, open connections, kernel state, or external database transaction history.

Committing a manually repaired container can help capture a diagnostic state, but it does not automatically produce a reviewed, reproducible build recipe. Hidden changes and retained secrets remain possible. Prefer translating the intended fix into explicit source/build inputs for maintainable releases.

Treat image archives as artifact distribution or recovery inputs, not complete application backups. For Journey, the image identifies service code; the database backup protects data; configuration/secrets have their own lifecycle. A restoration test must reassemble compatible versions of all required pieces.

## 9.29 · Lab A: inspect a real OCI graph without Docker

{{IM_LAB_DOWNLOAD}}

The downloaded lab contains `image_lab.py` and a README. It uses the Python 3.9+ standard library only: no daemon, registry, root permissions, mounts, or network. It writes a fresh OCI-layout directory and interprets only its own small, known sample layers in memory. It refuses an existing output directory.

From the extracted `image-lab` directory, run:

```sh
python3 image_lab.py ./lesson-layout
```

The artifact contains text files, no application executable or operating-system userspace, and is deliberately **not runnable**. Its `linux/amd64` platform metadata demonstrates how a descriptor is labeled; it does not turn those text files into a bootable or executable image.

```text
lesson-layout/
  oci-layout                 # layout version marker
  index.json                 # entry named lesson → platform manifest
  blobs/sha256/
    <manifest digest hex>    # config + two ordered layer descriptors
    <config digest hex>      # defaults + two Diff IDs + three history entries
    <first blob digest hex>  # gzip-compressed base changeset
    <second blob digest hex> # gzip-compressed replacement/deletion changeset
```

Layer one adds `app/message.txt` and `app/obsolete.txt`. Layer two replaces the message and adds `app/.wh.obsolete.txt`. A metadata-only history entry supplies the third history record without a third filesystem layer. The reconstructed sample view contains the new message and no obsolete path.

The program reads the stored index, follows its manifest and config descriptors, checks each blob's size/digest, decompresses layers, and verifies their Diff IDs. Its narrowly scoped layer demonstration recognizes only the expected sample members and one simple whiteout. It never extracts tar members onto the host and is not a general-purpose OCI unpacker.

Ten explicit checks cover descriptor verification, history/layer counts, replacement visibility, whiteout behavior, retained lower bytes, recompression, configuration-only changes, and mismatch detection for modified bytes. During authoring, these checks passed. Two independent fresh outputs also matched byte-for-byte under the same Python/compression implementation, and an attempt to reuse an existing output directory was rejected.

**Reading exercise:** open `index.json`, follow the manifest digest to the corresponding blob filename, then inspect its configuration descriptor and layer list. Compare the printed layer blob digests with the Diff IDs. Do not expect the values to be equal. The program also computes a configuration-only variant in memory to demonstrate that a changed manifest can reuse the same layer descriptors.

The two-run result is local reproducibility evidence, not a promise that every Python/zlib version emits identical compressed bytes. The exact scope is intentional: the experiment validates artifact concepts without claiming to test Linux OverlayFS, runtime isolation, or Docker's production unpacker.

## 9.30 · Labs B–G: connect artifacts to Docker observations

These six additional labs require a compatible Linux-container Docker Engine and a POSIX shell. Buildx is needed for registry manifest inspection. They are documented workflows and were not executed against a live Engine during this chapter's authoring. Use a development context, one shell for shared variables, and stop if setup fails. The illustrative Alpine tag can change; record an approved digest for repeatable use.

**Lab B — compare local identity and history.** Select an intended saved context. If you normally use a direct endpoint override without a saved context, configure/select the intended context separately before using this pattern.

```sh
docker context ls
IM_LAB_CONTEXT=$(docker context show)
IM_LAB_PREFIX="img9-$(date +%s)-$$"
IM_LAB_DIR=$(mktemp -d)
docker --context "$IM_LAB_CONTEXT" version
docker --context "$IM_LAB_CONTEXT" pull alpine:3.22
docker --context "$IM_LAB_CONTEXT" image inspect alpine:3.22 \
  --format 'ID={{.Id}} platform={{.Os}}/{{.Architecture}} repoDigests={{json .RepoDigests}}'
docker --context "$IM_LAB_CONTEXT" image inspect alpine:3.22 \
  --format 'rootfs={{json .RootFS}} user={{json .Config.User}} cmd={{json .Config.Cmd}}'
docker --context "$IM_LAB_CONTEXT" image history --no-trunc alpine:3.22
```

Identify which values refer to configuration, repository identity, and uncompressed changesets. Compare history entries with the rootfs layer list; do not force a one-to-one interpretation. `history --no-trunc` can expose build metadata, so treat output from private images according to its sensitivity.

**Lab C — add a tag without copying the filesystem.** The new name is unique to this exercise:

```sh
IM_LAB_ALIAS="$IM_LAB_PREFIX:alias"
docker --context "$IM_LAB_CONTEXT" image tag alpine:3.22 "$IM_LAB_ALIAS"
docker --context "$IM_LAB_CONTEXT" image inspect alpine:3.22 "$IM_LAB_ALIAS" \
  --format '{{.Id}} {{json .RepoTags}}'
```

The local references should address the same image configuration identity. No registry push occurred. This demonstrates naming indirection, not proof that an unrelated registry tag has the same content. Later cleanup removes only the newly created alias.

**Lab D — observe per-container root changes and a read-only root.** Start two short-lived containers from the same image with no external network attachment:

```sh
IM_LAB_A="$IM_LAB_PREFIX-a"
IM_LAB_B="$IM_LAB_PREFIX-b"
docker --context "$IM_LAB_CONTEXT" run -d --name "$IM_LAB_A" \
  --network none --memory 64m --pids-limit 32 --cap-drop ALL \
  alpine:3.22 sleep 900
docker --context "$IM_LAB_CONTEXT" run -d --name "$IM_LAB_B" \
  --network none --memory 64m --pids-limit 32 --cap-drop ALL \
  alpine:3.22 sleep 900
docker --context "$IM_LAB_CONTEXT" exec "$IM_LAB_A" sh -c \
  'printf "%s\n" "Only in container A" > /tmp/image-probe'
docker --context "$IM_LAB_CONTEXT" exec "$IM_LAB_B" sh -c \
  'test ! -e /tmp/image-probe && echo "Container B has no probe"'
docker --context "$IM_LAB_CONTEXT" diff "$IM_LAB_A"
docker --context "$IM_LAB_CONTEXT" run --rm --network none \
  --read-only --tmpfs /tmp:rw,nosuid,nodev,size=16m --cap-drop ALL \
  alpine:3.22 sh -c '
    if touch /etc/image-probe; then
      echo "Unexpected root write"
    else
      echo "Root write denied; inspect the error"
    fi
    echo "Writable tmpfs" > /tmp/probe
    cat /tmp/probe
  '
```

Container A's root change should not appear in B or mutate the image. The read-only example still permits a write on its separate tmpfs mount. A root-owned path is used with the image's default root identity so that the read-only mount is directly relevant; broader host policy can still affect errors.

**Lab E — separate volume lifetime from image and container lifetime.** Create a new disposable volume, write once, then read it from a replacement container:

```sh
IM_LAB_VOLUME="$IM_LAB_PREFIX-data"
docker --context "$IM_LAB_CONTEXT" volume create "$IM_LAB_VOLUME"
docker --context "$IM_LAB_CONTEXT" run --rm --network none \
  --mount "type=volume,src=$IM_LAB_VOLUME,dst=/data" \
  alpine:3.22 sh -c 'echo "Data outside the image" > /data/probe'
docker --context "$IM_LAB_CONTEXT" run --rm --network none \
  --mount "type=volume,src=$IM_LAB_VOLUME,dst=/data,readonly" \
  alpine:3.22 cat /data/probe
```

The writer container is removed while the file remains in the volume. Reading it through a read-only mount does not make every other possible mount of the volume read-only. This is data lifecycle and access configuration, not a new image layer.

**Lab F — compare image save and container export.** These write two local archives into the fresh temporary directory. They do not load/import or extract the archives:

```sh
docker --context "$IM_LAB_CONTEXT" image save \
  --output "$IM_LAB_DIR/image.tar" alpine:3.22
docker --context "$IM_LAB_CONTEXT" container export \
  --output "$IM_LAB_DIR/container-root.tar" "$IM_LAB_A"
tar -tf "$IM_LAB_DIR/image.tar"
tar -tf "$IM_LAB_DIR/container-root.tar"
```

Compare an image archive's metadata/layer organization with the container filesystem listing, which includes A's root change. Do not assume the image archive has one fixed internal layout across versions/stores. Listing is sufficient for this comparison; avoid blindly extracting unknown archives. The client writes the requested local output files even when its selected daemon is remote.

**Lab G — inspect the registry's platform graph.** This requires network access and compatible Buildx tooling but does not run a container:

```sh
docker buildx imagetools inspect docker.io/library/alpine:3.22
docker buildx imagetools inspect --raw docker.io/library/alpine:3.22 \
  > "$IM_LAB_DIR/registry-object.json"
```

The command observes the registry reference, which can move between requests or differ from previously pulled local content. For an exact comparison, repeat using the full digest reported by the first inspection. Distinguish index and platform-manifest descriptors, and recognize supporting non-runnable metadata if present. See [imagetools inspection](https://docs.docker.com/reference/cli/docker/buildx/imagetools/inspect/).

Cleanup removes only these uniquely named containers, alias, and newly created volume. The volume deletion intentionally discards the lab data. It leaves the shared base image and locally written archives available for inspection; review/remove that temporary directory yourself when finished.

```sh
docker --context "$IM_LAB_CONTEXT" rm -f "$IM_LAB_A" "$IM_LAB_B"
docker --context "$IM_LAB_CONTEXT" image rm "$IM_LAB_ALIAS"
docker --context "$IM_LAB_CONTEXT" volume rm "$IM_LAB_VOLUME"
printf 'Archives remain in: %s\n' "$IM_LAB_DIR"
```

## 9.31 · Use cases, architecture choices, and tradeoffs

**Fast application delivery:** keep stable dependencies reusable while frequently changed code occupies a small part of the artifact graph. Measure actual layer reuse and output before claiming every rebuild transfers only source changes. Changing the base or dependency content can invalidate much larger portions.

**Air-gapped delivery:** export the approved image artifacts and required evidence using supported formats, transfer them under integrity policy, and verify loading/platform behavior on the target. Image transfer does not include every database, secret, license, package repository, or external service the application may need.

**Multi-platform development:** publish distinct tested variants under one index and record which one each environment selects. This reduces naming complexity but increases the testing matrix. A release that works only on the maintainer's laptop is not repaired merely by adding more platform labels.

**Immutable application roots:** run reviewed artifact content with deliberate read-only policy and explicit writable mounts. This improves change control and can expose accidental writes early. It still requires resource limits, credential handling, network policy, and a suitable kernel/sandbox boundary.

**Large shared bases:** reuse can save transfer/storage when hosts already have the content, but large bases can slow cold deployment and enlarge maintenance scope. A smaller runtime stage can improve distribution while retaining a richer build stage. The tradeoff depends on dependencies, debugging needs, and update practices.

**Stateful services:** use images for executable/service configuration defaults and managed storage for evolving data. An image containing an initial dataset can seed an environment, but updates and consistency need explicit handling. Replacing an image is not a database migration or a backup restore.

The decision criterion is the requirement: repeatable artifact selection, efficient distribution, platform compatibility, restricted writes, or durable data. Each benefit comes from a specific mechanism. Avoid describing layers, digests, or small images as universal solutions to all deployment problems.

## 9.32 · Troubleshooting by artifact and storage boundary

| Symptom | Likely distinction to investigate | Useful evidence |
| --- | --- | --- |
| Same tag behaves differently today | Mutable reference or changed runtime inputs | Resolved digest, platform, actual runtime configuration |
| Same index selects different files | Platform selection | Selected child manifest and OS/architecture |
| Config ID differs from repository digest | Different identity domains | Manifest/config descriptors and local inspect fields |
| File exists in image but not container | Mount masking or runtime deletion | Mount list, covering mount, container diff |
| Deleted file still increases image size | Earlier retained layer | Ordered layer content and whiteout semantics |
| First write is much slower | Copy-up or backend initialization | Storage backend, file size, cold/warm measurements |
| Image pulled but container cannot execute | Architecture, loader, permissions, or kernel compatibility | Platform metadata, executable/interpreter, runtime error |
| Deleting a tag frees little storage | Shared references, cache, snapshots, or registry retention | Store-specific usage and reference graph |
| Read-only root still writes data | Another writable mount or allowed external channel | Full mount/descriptor/network access configuration |
| Export lacks database contents | Volume/external state excluded from root export | Mount topology and export scope |
| Signature exists but deployment unverified | Wrong subject or absent trust policy | Subject digest, signer identity, platform, policy result |
| Digest changes after conversion | Re-serialization, compression, or descriptor changes | Exact bytes and identity domain being compared |

Investigate one layer of the architecture at a time. A registry authorization failure should not be “fixed” with privileged runtime mode. A hidden file should not trigger repeated rebuilds before checking mounts. A hash mismatch should not be ignored because the extracted filenames look plausible.

Record observations with their scope: local daemon or registry, image or container, index or platform manifest, compressed blob or uncompressed changeset. Precision here makes an incident report actionable and prevents one tool's valid output from being misread as another tool's failure.

## 9.33 · Expert checkpoints and terminology

**Checkpoint 1: a metadata-only rebuild changes the manifest digest but reuses all layers. Is that valid?** Yes. Configuration is addressed separately and referenced by the manifest. Changed configuration can propagate a new identity upward while filesystem content remains reusable.

**Checkpoint 2: a layer's compressed digest changes but its Diff ID stays the same. Is that corruption?** Not necessarily. Different compression can encode the same uncompressed tar bytes. Verify each value against the correct byte domain.

**Checkpoint 3: two images have the same final directory listing. Must their digests match?** No. Listing omits history, lower hidden content, metadata, serialization, configuration, and possibly file details. Byte identity is a stronger and different claim.

**Checkpoint 4: a file was removed by a whiteout. Can its earlier contents remain downloadable?** Yes, if the earlier layer remains referenced and accessible. Visibility in the merged result is not erasure from all artifact copies.

**Checkpoint 5: an image declares a port. What is isolated?** Nothing about the live network is established by that declaration alone. The runtime creates networking and the application creates the listener.

**Checkpoint 6: rootfs is read-only, yet a database changes. Why?** Its data may be on a writable volume or remote service. Read-only root controls one mount view, not every side effect of the application.

**Checkpoint 7: digest pinning was used, but the deployment cannot be reproduced. What is missing?** Runtime configuration, platform/execution support, persistent data, external services, secrets, and artifact availability can still differ. Digest pinning precisely selects content; it does not freeze the world.

**Checkpoint 8: an image export completed successfully. Is the service backed up?** Not without evidence that data, configuration, credentials, compatibility, and restoration were addressed. An archive's success is only one operation result.

| Term | Meaning here |
| --- | --- |
| Descriptor | Expected type, identity, size, and optional context for an object |
| Index | Graph node grouping/selecting manifests, often by platform |
| Manifest | Configuration plus ordered layer references for an image artifact |
| Changeset | Filesystem modifications represented by a layer |
| Whiteout | Image-layer deletion marker for lower-view content |
| Opaque directory | Directory state hiding inherited lower entries |
| Diff ID | Digest of an uncompressed layer changeset stream |
| Chain ID | Identity derived from ordered Diff IDs and parent context |
| Snapshot | Backend-managed filesystem state used to construct runtime views |
| Copy-up | Creation of an upper version when modifying lower data in an overlay arrangement |
| Rootfs | The filesystem tree supplied as the process's root, subject to additional mounts |
| Attestation subject | The artifact identity to which a statement applies |

## 9.34 · Primary references and verification scope

Documentation checked for this expansion on **16 November 2026**:

- OCI object model: [descriptors](https://github.com/opencontainers/image-spec/blob/main/descriptor.md), [index](https://github.com/opencontainers/image-spec/blob/main/image-index.md), [manifest](https://github.com/opencontainers/image-spec/blob/main/manifest.md), [configuration and hash domains](https://github.com/opencontainers/image-spec/blob/main/config.md), [layers and whiteouts](https://github.com/opencontainers/image-spec/blob/main/layer.md), [image layout](https://github.com/opencontainers/image-spec/blob/main/image-layout.md).
- Distribution and storage: [OCI distribution](https://github.com/opencontainers/distribution-spec/blob/main/spec.md), [Docker pull](https://docs.docker.com/reference/cli/docker/image/pull/), [containerd content flow](https://github.com/containerd/containerd/blob/main/docs/content-flow.md), [containerd image store](https://docs.docker.com/engine/storage/containerd/), [Docker OverlayFS](https://docs.docker.com/engine/storage/drivers/overlayfs-driver/), [kernel OverlayFS](https://docs.kernel.org/filesystems/overlayfs.html).
- Build and release: [multi-platform builds](https://docs.docker.com/build/building/multi-platform/), [cache invalidation](https://docs.docker.com/build/cache/invalidation/), [build secrets](https://docs.docker.com/build/building/secrets/), [best practices](https://docs.docker.com/build/building/best-practices/), [OCI/Docker exporters](https://docs.docker.com/build/exporters/oci-docker/), [attestations](https://docs.docker.com/build/metadata/attestations/).
- Runtime mounts: [bind mounts](https://docs.docker.com/engine/storage/bind-mounts/), [volumes and population](https://docs.docker.com/engine/storage/volumes/).
- Inspection and transfer: [tag](https://docs.docker.com/reference/cli/docker/image/tag/), [history](https://docs.docker.com/reference/cli/docker/image/history/), [registry inspection](https://docs.docker.com/reference/cli/docker/buildx/imagetools/inspect/), [save](https://docs.docker.com/reference/cli/docker/image/save/), [load](https://docs.docker.com/reference/cli/docker/image/load/), [export](https://docs.docker.com/reference/cli/docker/container/export/), [commit](https://docs.docker.com/reference/cli/docker/container/commit/).

Diagrams describe the principal artifact and storage architectures relevant to Docker; product versions, media types, storage implementations, kernel features, and registry capabilities affect exact behavior. The offline sample's ten checks, same-environment reproducibility comparison, and refusal to overwrite an existing output directory were executed successfully during authoring. The sample is deliberately non-runnable and its whiteout interpreter handles only the known teaching case. Live Docker labs remain documented, unexecuted examples; document/browser checks do not validate a production runtime or general OCI conformance.
