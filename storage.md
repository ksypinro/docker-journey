Storage turns a replaceable process into a stateful system. An image provides starting files; a running container adds a writable view; mounts connect selected paths to other storage. None of these choices alone promises that acknowledged business data survives a crash, a host failure, or an operator mistake.

This chapter follows a file from pathname lookup to durable media and then through backup and restore. We examine the control plane, Linux filesystem components, each storage architecture, identity and permission boundaries, and operational failure modes. The reference platform is Linux containers; Docker Desktop, remote daemons, rootless operation, and network storage are treated separately. Research checked 16 November 2026. The diagrams show responsibility and data flow, not one mandatory implementation for all storage drivers.

{{ST_OUTLINE}}

## 12.1 · Start with the lifecycle of each write

Before selecting a Docker flag, classify the data. A compiled application binary, a customer upload, a PostgreSQL transaction log, and a temporary thumbnail have different owners and recovery requirements. Placing all four under `/app` because it is convenient makes upgrades and cleanup dangerously ambiguous.

| Data class | Typical placement | Required question |
| --- | --- | --- |
| Immutable application files | Image | Which reviewed artifact supplies these bytes? |
| Disposable scratch | Bounded tmpfs or replaceable working storage | What happens when it fills or disappears? |
| Development source | Explicit bind mount | Which host directory is being edited? |
| Database state | Deliberately managed persistent storage | What consistency and recovery guarantees exist? |
| Uploaded objects | Persistent volume or object service | How are objects coordinated with database records? |
| Logs | Standard streams plus managed collection, or bounded files | Who rotates, retains, and protects them? |
| Secrets | Purpose-built runtime delivery | Where can copies, swaps, dumps, or backups retain them? |

**Worked example:** Journey writes uploads to its container layer. Restarting that same container appears successful, so the team assumes persistence is solved. A later deployment removes and recreates the container; the uploads vanish. The failure is not that Docker forgot to save files. The team assigned durable application data to an object whose lifecycle ends at container removal.

## 12.2 · Architecture: prepare mounts, then perform I/O

{{ST_ARCHITECTURE}}

The control path starts with an image, container configuration, and mount declarations. The Engine prepares root filesystem storage, resolves volume or bind sources, and coordinates runtime setup. The runtime assembles the container's mount view and starts the process with the selected identity and security policy.

The data path is different. The application issues filesystem system calls. The kernel resolves the target through the process's filesystem context, checks access, and dispatches to the relevant filesystem implementation. A local volume normally does not send each file write through the Docker API or the Docker CLI. A userspace filesystem or remote protocol can add its own servers to the data path.

This separation explains two distinct failures. “Container creation failed because the mount source is missing” is a preparation failure. “The application receives an I/O error after running for an hour” is a live data-path failure. A successful volume-create response confirms a managed storage object exists; it does not prove the database can write, sync, or recover on that backend.

Treat the Engine, filesystem, storage device or server, and application transaction logic as separate components with separate evidence.

## 12.3 · Component inventory: who owns which guarantee?

| Component | Role | Boundary of responsibility |
| --- | --- | --- |
| Image content store | Retain packaged image objects | Not the live application's backup |
| Snapshotter or storage driver | Prepare image-backed root and writable container state | Not automatic persistence across replacement |
| Volume manager and driver | Create/find storage and supply a mountable location | Driver-specific durability and availability |
| OCI runtime | Assemble mounts and process context | Does not implement the database transaction protocol |
| Mount namespace | Define visible mount topology | Does not make shared backing data private |
| VFS | Resolve paths and dispatch common file operations | Filesystem-specific semantics still matter |
| Filesystem | Implement directories, allocation, metadata, and persistence operations | Depends on backend and hardware correctness |
| Page cache and writeback | Cache buffered data and schedule writes | Successful buffered write is not a completed durable commit |
| Block stack or remote client | Deliver I/O to media or a storage service | May add queues, retries, caching, and failures |
| Identity and security policy | Authorize operations | Not capacity reservation or backup |
| Backup and recovery workflow | Preserve and restore recoverable state | Must be tested independently of live availability |

A named volume is a handle into this system, not a summary of all its guarantees. Two volumes can use different backends despite presenting the same container-side path. Conversely, two paths can refer to the same underlying data and therefore share both concurrency hazards and failure domains.

## 12.4 · What filesystem isolation actually isolates

{{ST_BOUNDARIES}}

A mount namespace controls which mounted filesystem trees a process sees and where they appear. Separate namespaces can expose different hierarchies while referencing the same backing filesystem. Mount propagation determines how selected mount events travel between related mount arrangements. See [mount_namespaces(7)](https://man7.org/linux/man-pages/man7/mount_namespaces.7.html).

| Property | Mechanism | Common wrong assumption |
| --- | --- | --- |
| Visible paths and mount points | Mount topology and process root | Every visible byte is an independent copy |
| Who may read or write | Credentials, mode bits, ACLs, mandatory policy | Matching usernames imply matching IDs |
| Whether this mount permits writes | Read-only mount flags | Nobody else can modify the same backing data |
| Resource consumption | Capacity planning, quotas, cgroup controls | A private directory has private disk capacity |
| Survival of container removal | Separate storage lifecycle | A named volume is automatically backed up |
| Survival of device or site loss | Replication and tested recovery design | Persistence equals disaster recovery |
| Network reachability | Network configuration | A volume changes network namespace membership |

A read-only consumer can observe changes written by another authorized consumer of the same backing store. Its own inability to write does not make the data immutable. This matters for trusted configuration: restrict the writer and publication workflow, not only the reader's mount flag.

**How the runtime establishes the view:** a conventional Linux runtime creates or joins a mount namespace, prepares the root and declared submounts, configures propagation and mount flags, and switches the process to the intended root. `pivot_root` is one Linux mechanism used in container root setup; runtime modes can use different arrangements. The old root and inherited references must be handled deliberately. A `chroot` alone changes pathname lookup context and is not a complete container security boundary. See [pivot_root](https://man7.org/linux/man-pages/man2/pivot_root.2.html).

Mount administration needs appropriate privilege in the relevant user-namespace relationship. The application normally starts after setup with a smaller capability set, so it cannot simply reconstruct the host's mount view. This relies on the whole configuration: exposed host paths, inherited descriptors, privileged device access, and excessive capabilities can undermine the intended boundary even when the process has a separate mount namespace.


## 12.5 · VFS, inodes, directory entries, and file descriptors

A pathname is a lookup expression, not the file itself. Directories associate names with filesystem objects. The kernel follows that hierarchy and crosses mount points as appropriate. An open operation produces a file descriptor referring to an open file description; subsequent reads and writes use that reference rather than resolving the original text path on every call. See [open(2)](https://man7.org/linux/man-pages/man2/open.2.html).

{{ST_LOOKUP}}

This distinction explains why replacing a configuration file by rename can leave a running process reading the old open file. The new name points to the replacement, but an existing descriptor can still refer to the old object. A service may need to reopen the file or handle a reload signal according to its own design.

It also explains “deleted but disk still full.” Removing the last directory name does not immediately reclaim storage while a process still holds the object open. A log collector can retain an unlinked log until it closes or reopens its descriptor. Deleting the filename again cannot solve that reference-lifetime problem.

For diagnostics, distinguish the path you inspected, the mount resolving that path, and the descriptor the application actually uses. Symlinks, bind mounts, and open descriptors can make those observations differ.

## 12.6 · The container writable layer and its lifecycle

An image-backed container root commonly combines reusable image data with private writable state. A stop/start of the same container retains that writable state. Removing the container discards its writable layer; a newly created container starts from its configured image and mounts. This is why replacement is a different operation from restart.

Use this layer for changes whose loss is acceptable or for short experiments. It is a poor default for database state, customer uploads, or operational records that must survive redeployment. Even when the bytes survive a stop, recovery now depends on retaining and identifying the correct container object.

`docker diff` can reveal changes to the container filesystem view, but it is not a general backup system. Mounted data has a separate lifecycle. `docker commit` and export-style workflows must not be assumed to capture every volume or application-consistent state. Reconstruct software through source and builds; preserve data through a defined data workflow.

The image backend is version-dependent. Fresh Engine 29+ installations use the containerd image store by default, while upgrades can retain the prior backend. Inspect `docker info`; do not prescribe manual edits under an assumed `overlay2` directory. See [containerd image store](https://docs.docker.com/engine/storage/containerd/).

## 12.7 · Overlay copy-on-write: read, copy up, delete

{{ST_COW}}

In an OverlayFS arrangement, lower layers supply reusable content and an upper layer records changes. A read can resolve to lower data. Modifying lower content can require copy-up into the writable upper area; deletion can be represented by a marker hiding the lower entry. Exact behavior depends on options and operation type. See [OverlayFS documentation](https://docs.kernel.org/filesystems/overlayfs.html).

Consider an application that edits one small field in a large image-provided file. The user-level change is tiny, but the first modification may trigger substantial copy-up work. A later edit can behave differently because the upper copy already exists. Benchmarking only the warmed-up case hides that cost.

A volume mounted at `/data` follows a different backing path from writes to unmounted root paths. It does not need to place every database update into the container's root upper layer. This is one reason data placement affects performance as well as lifecycle.

Do not generalize OverlayFS internals to every snapshotter. Block snapshots, native filesystem snapshots, userspace implementations, and lazy image schemes can have different behavior. Chapter 9 explains image changesets and transport identity; this section concerns the live filesystem path after those artifacts have been prepared.

## 12.8 · Bind mounts: explicit access to a host path

A bind mount attaches an existing path from the daemon's host environment to a path visible inside the container. It is useful for development source, generated outputs, or deliberately managed host configuration. The bytes remain associated with the source; a write through the container path can modify the same files used by host tools.

The source is resolved at the daemon, not transferred from a remote CLI workstation. `--mount type=bind` normally reports a missing source instead of silently creating the directory behavior associated with `-v`. Desktop adds its own file-sharing layer. See [bind mount semantics](https://docs.docker.com/engine/storage/bind-mounts/).

**Advantages:** immediate host visibility, easy editor integration, explicit path ownership, and straightforward use of existing host-managed files. **Costs:** directory-layout coupling, UID and label mismatches, platform-specific sharing performance, and potentially powerful access to host data.

Mount the smallest useful subtree. Giving an app one configuration file is a different grant from giving it the whole home directory. A writable Docker socket mount is especially powerful because it exposes a control API; it is not merely another harmless configuration file. Review what operations the mounted resource enables, not just its filename.

## 12.9 · Named and anonymous volumes: identity and lifecycle

Volumes are Engine-managed storage objects whose lifecycle can outlast a container. A named volume provides a deliberate handle for reattachment; an anonymous volume has a generated identity and is easier to lose track of during replacement. Volume storage can be local or supplied by a driver. See [Docker volumes](https://docs.docker.com/engine/storage/volumes/).

{{ST_LIFECYCLE}}

Persistence is therefore a lifecycle relationship: removing one consuming process environment does not necessarily remove the data object. It is not a statement about replication, encryption, geographic durability, or immunity to deletion. A local volume on one failed disk can be unavailable even though its Docker identity was well managed.

**Advantages:** explicit attachment, reduced dependence on a handwritten host path, and data ownership separate from one container. **Costs:** an additional inventory to manage, potential hidden growth, backend dependence, and the need to identify and protect the actual persistent data during recovery.

Anonymous storage is appropriate only when its lifecycle is understood. Options such as automatic container removal can remove associated anonymous volumes, and a newly created container need not rediscover an old anonymous identity. For durable application state, choose explicit naming and a documented retention policy instead of relying on accidental object retention.

## 12.10 · Population, obscured files, and the nocopy distinction

Mounting something at `/app` changes what resolves at that path. Existing image files below it are obscured by the mounted tree; they are not automatically merged into a bind-mounted source checkout. Removing the mount in a newly created container reveals the image-backed files again.

An empty volume can be populated from existing container destination contents unless `volume-nocopy` disables that behavior. A nonempty volume retains its existing contents rather than receiving an automatic image upgrade. This population rule differs from bind mounts. See [volume population](https://docs.docker.com/engine/storage/volumes/#mounting-a-volume-over-existing-data).

{{ST_MOUNT_VISIBILITY}}

**Worked failure:** version 1 placed seed configuration in a newly populated volume. Version 2 ships corrected defaults in the image, but the existing volume still contains version 1's files. Rebuilding does not overwrite user data. The team needs an explicit migration or initialization policy, not repeated image pulls.

Define whether a path is application code, seeded data, or authoritative mutable state. Mixing dependencies and mutable state in one mount can hide binaries during development and preserve obsolete code in production. Prefer separate destinations whose lifecycle and update rules can be explained independently.

## 12.11 · tmpfs, shared memory, and transient state

A Docker tmpfs mount provides temporary memory-backed filesystem storage for Linux containers. Its contents disappear when that mount is torn down, including the ordinary stop/restart lifecycle. Usage competes with memory resources and can interact with swap; “tmpfs” is not a guarantee that sensitive bytes never reach persistent media. See [tmpfs mounts](https://docs.docker.com/engine/storage/tmpfs/).

**Advantages:** no durable data lifecycle to manage for truly disposable scratch, and no write path through the root layer. **Costs:** memory pressure, capacity limits, lost contents, and security concerns around swap, dumps, or application copies.

`/dev/shm` serves a related but distinct purpose for shared-memory workloads. Its capacity and IPC namespace behavior matter for browsers, databases, and multiprocessing code. Increasing shared memory is not the same as increasing the container's overall memory budget. Measure what the workload consumes and configure both appropriately.

Secrets require a delivery and revocation design. A tmpfs mount can be one component of that design, but copying secrets into an image, logging them, or including them in a crash dump defeats the intended lifecycle. Do not assume a development Compose secret and a Swarm-managed secret have identical implementation and protection semantics.

## 12.12 · Volume drivers, NFS, block devices, and object storage

{{ST_BACKENDS}}

The local volume driver can use ordinary local storage or mount supported external storage with driver options. Other volume drivers can attach remote or specialized backends. The driver supplies access; the backend determines important properties such as failure behavior, locking, snapshots, and acknowledged-write guarantees.

A network filesystem presents file operations over a network. It introduces server availability, protocol semantics, client caching, reconnect behavior, and credential management. A block device supplies blocks; a filesystem must manage those blocks, and attaching one ordinary filesystem read-write to several independent hosts is unsafe unless the entire stack supports coordinated multi-writer use. An object service exposes object APIs with its own consistency and transaction model; it is not automatically a POSIX filesystem.

**Selection principle:** choose the interface the application actually needs. A database requiring supported filesystem semantics should use a backend its vendor supports. An upload service that needs immutable objects may fit an object store better than a shared writable directory.

Remote persistence is not automatic application high availability. If the backend disappears, requests may block or fail; if several app instances write inconsistent metadata, shared bytes do not repair the logic. Include storage credentials, network paths, and failure handling in the architecture.

Two additional mount interfaces have different jobs. An **image mount** exposes another image's files read-only, useful for separately packaged tools or assets; Docker currently requires the containerd image store for this feature. It supplies versioned content rather than mutable application persistence. A **Windows named-pipe mount** exposes a communication endpoint, commonly for host service integration. Its security depends on the API behind the pipe; it is not a durable file store. See [Docker's storage interface overview](https://docs.docker.com/engine/storage/).


## 12.13 · Numeric ownership, user namespaces, and rootless

Linux access checks use numeric identities and credentials. A file owned by UID 1000 is not made accessible merely because both host and container contain a username called `app`. Names are local labels; numeric IDs, group membership, mode bits, ACLs, and mandatory policy determine access.

User namespaces add mappings between the IDs visible inside the container and the execution host's IDs. With daemon user remapping, container root can correspond to an unprivileged host identity. Rootless Docker changes the daemon's authority too. Bind mount ownership must fit the actual mapping. See [user namespace remapping](https://docs.docker.com/engine/security/userns-remap/).

{{ST_IDENTITY}}

When a non-root app cannot write, inspect the path's numeric ownership and every parent directory's traversal permission, then compare the process's effective IDs and groups. Check mount flags and security labels before changing permissions. A root-owned world-writable directory is a different policy from a directory owned by a dedicated application identity.

Avoid treating recursive `chmod 777` or running the application as root as universal repairs. They can conceal the mismatch while broadening access to unrelated data. Initialize permissions narrowly on the intended data directory, document the identity contract, and test it with the exact runtime user.

## 12.14 · Read-only roots, mount flags, and mandatory policy

A read-only root filesystem prevents ordinary writes through that root mount. Explicit writable mounts can still provide `/tmp`, `/run`, or application data. This is useful because it makes the allowed mutation surface visible: immutable code in the image, bounded scratch, and one deliberate data destination.

Read-only applies to a particular access path. Another mount or another authorized process may still modify the backing data. Likewise, `noexec`, `nosuid`, and `nodev` have specific purposes; none is a general proof that untrusted content cannot influence execution. A program can read a script and interpret it even when direct execution from that mount is restricted.

SELinux and AppArmor add policy beyond Unix mode bits. On SELinux systems, bind mount relabeling options have shared/private meanings and can affect host access. Relabel only intended data, not broad system directories. Diagnosis should preserve mandatory policy and fix the specific mismatch rather than disabling enforcement globally.

Do not grant mount administration or raw device access casually. A process with broader capabilities and exposed devices can cross boundaries that a simple `ro` example assumes remain controlled. Review the complete runtime configuration when assessing the real protection.

## 12.15 · Propagation, nested mounts, and platform boundaries

Mount propagation concerns mount/unmount events, not ordinary file changes. A private propagation relationship can prevent a newly created submount from appearing in another namespace while file edits in an already shared filesystem remain visible. Confusing these two effects leads to incorrect assumptions about data isolation.

Recursive bind mounts can include submounts. Recursive read-only support has kernel and configuration requirements; Docker documents Linux 5.12+ requirements and older-kernel differences. Volumes use private propagation rather than user-configurable propagation modes. See [recursive bind mounts](https://docs.docker.com/engine/storage/bind-mounts/#recursive-mounts).

For most application data, avoid propagation complexity. It becomes relevant when a containerized tool needs to manage nested mounts, which is a significantly more privileged integration task. Describe exactly which mount events must cross which boundary and why.

Docker Desktop adds a host-to-VM sharing mechanism for native host files. Case sensitivity, file events, metadata operations, and large source trees can behave differently from a native Linux filesystem. A bind-mounted source tree may optimize editing convenience, while a volume inside the VM may suit database I/O better. Measure the actual workload; do not assume all paths with the same container-side spelling have the same backend.

## 12.16 · Buffered writes, page cache, and durable completion

{{ST_DURABILITY}}

A successful buffered `write` can mean data was accepted into kernel-managed cache. Later writeback moves it toward storage. Application buffering can add an earlier stage: a high-level library may still hold bytes before the kernel even sees them. Closing a file is not a universal durable-commit protocol.

`fsync` requests synchronization of file data and required metadata. Persisting a newly created or renamed directory entry can also require synchronization of the containing directory. Errors must be checked; the backend and hardware must honor their contracts. See [fsync(2)](https://man7.org/linux/man-pages/man2/fsync.2.html).

This produces several different failure windows. A process crash may lose library-buffered data. A kernel or power failure can lose unsynchronized cache state. A device or storage-service failure can defeat local persistence entirely. A backup strategy addresses yet another class: destructive changes that were successfully persisted.

Filesystem journals solve a different problem from database write-ahead logs. Ext4's journal records filesystem transactions to support structural recovery; the coverage of file data depends on its mode. A database log records database operations under its own ordering and recovery protocol. A journaling filesystem therefore does not eliminate the database's need to synchronize its log or coordinate transactions. See [ext4 journal architecture](https://docs.kernel.org/filesystems/ext4/journal.html).

For a database, rely on its documented transaction and durability configuration rather than sprinkling file-sync calls into an external wrapper. Reducing sync guarantees can improve benchmark throughput while changing the meaning of a successful transaction. Make that tradeoff explicit and test recovery under the intended configuration.

## 12.17 · Atomic rename, transactions, and crash consistency

Replacing one filename using rename within the appropriate filesystem can provide atomic namespace visibility: readers see an old or new binding rather than an intermediate absent destination in the normal replacement case. Renaming across filesystems can fail with `EXDEV`; mounting source and destination separately can therefore change behavior. See [rename(2)](https://man7.org/linux/man-pages/man2/rename.2.html).

Atomic visibility is not the same as durable recovery. A common single-file update pattern writes a temporary file in the target directory, synchronizes it, renames it, and synchronizes the directory, with errors handled at each stage. Exact guarantees depend on the filesystem and failure model. This pattern does not create a transaction across unrelated files or services.

Consider Journey storing an upload in object storage and then adding its database row. A crash between operations can leave an orphan object or a row referencing an absent object, depending on order. Docker volumes cannot make those two systems commit atomically. Use an application protocol such as staged states, idempotent retries, reconciliation, or an appropriate transaction design.

Crash consistency means the recovered storage satisfies a defined structural contract. Application consistency means business relationships and transactions are valid too. Ask which one a snapshot or backup actually provides.

## 12.18 · Sharing data: locks, writers, and filesystem semantics

Mounting the same volume into two containers deliberately shares data. Separate mount namespaces do not serialize their writes. Two writers updating one file without coordination can overwrite each other's changes even if every individual write succeeds.

Advisory file locks only help when all relevant participants follow the same protocol and the backend provides the needed semantics. A network filesystem can have different caching, lease, and failure behavior from a local filesystem. A database's requirement for one primary writer is not waived because both processes are running from the same image.

**Safe design example:** several web replicas read immutable generated assets while one controlled publisher writes a new version and switches a reference. **Unsafe design example:** two independent PostgreSQL servers mount the same ordinary data directory and both treat it as their writable database. Database replication coordinates database state through a supported protocol; sharing its raw files is not a replacement.

Specify writer ownership, reader refresh behavior, lock semantics, and recovery after a writer dies. For distributed workloads, test network partitions and delayed operations as well as process crashes. Shared storage simplifies access but can increase the number of components capable of corrupting a common dataset.

## 12.19 · Compose storage and replacement behavior

```yaml
services:
  web:
    image: example/journey:reviewed
    read_only: true
    tmpfs:
      - /tmp:size=64m
    volumes:
      - type: volume
        source: uploads
        target: /srv/uploads
        volume:
          nocopy: true
volumes:
  uploads: {}
```

This is a configuration pattern, not a runnable supplied image. The application must support a read-only root, the mount needs suitable ownership, and its upload path must match `/srv/uploads`. Declaring the volume does not migrate data from a previous path.

Compose normally scopes managed resource names by project. Changing the project name can therefore attach a newly named empty volume and make existing data appear lost even when the original volume remains. Explicit `name` changes naming behavior; `external: true` means the volume must already exist and its lifecycle is managed outside that Compose project. See [Compose volume declarations](https://docs.docker.com/reference/compose-file/volumes/).

Ordinary `docker compose down` retains named volumes. Adding `-v` requests deletion of the project's declared named volumes and attached anonymous volumes; external volumes are excluded. See [Compose down](https://docs.docker.com/reference/cli/docker/compose/down/). Treat data deletion as a separate operational action, not a routine synonym for restart.

## 12.20 · Backups: consistent state before convenient archives

{{ST_BACKUP}}

A raw archive of a changing database directory can combine files from different moments. It may finish successfully and still be unusable. PostgreSQL describes requirements for filesystem-level backups and consistent snapshots; do not extrapolate the simple offline file-copy method to an actively changing server. See [PostgreSQL filesystem backups](https://www.postgresql.org/docs/current/backup-file.html).

Database-aware logical backups provide a different interface. PostgreSQL's dump tooling can obtain a consistent logical view while the database is in use, with its own scope and restore requirements. Roles, globals, extensions, versions, and large-dataset restore times still require planning. See [PostgreSQL SQL dumps](https://www.postgresql.org/docs/current/backup-dump.html).

For ordinary static files, an archive can be appropriate once writers are stopped or consistency is otherwise established. Preserve the metadata the application needs: ownership, permissions, links, ACLs, and extended attributes as applicable. The basic lab later intentionally uses only simple files and does not claim to validate every metadata type.

Keep backup credentials and retention separate from ordinary application write access where possible. A compromised app that can delete both live data and every backup defeats the recovery design even if all storage is “persistent.”

## 12.21 · Recovery objectives, snapshots, and replication

{{ST_RECOVERY}}

Recovery point objective (RPO) states the acceptable data-loss interval. Recovery time objective (RTO) states how quickly the service must be restored. A nightly backup might be insufficient for a five-minute RPO, while a large logical dump might restore too slowly for a short RTO. Evaluate the complete recovery path, not only backup creation time.

A snapshot captures storage state according to the backend's rules. If application data spans multiple volumes, a set of unrelated snapshots may not represent one consistent moment. Quiescing, consistency groups, or database-specific coordination may be necessary. A snapshot on the same failed device is not an independent disaster-recovery copy.

Replication improves availability or reduces loss windows, but can faithfully replicate a bad deletion or corrupt application change. Retained recovery points protect against different failures. Recovery must also restore configuration, credentials, compatible binaries, and schema expectations; raw data bytes alone may not make the service usable.

A useful drill restores to an independent target, checks record counts or checksums, runs application queries, verifies permissions, and measures elapsed time. Keep the source intact until verification succeeds. Record what failed and update the procedure so the next operator can execute it without rediscovering hidden assumptions.

## 12.22 · Capacity, inodes, quotas, and I/O contention

Disk exhaustion is not one condition. Data blocks can fill; inodes can run out while byte capacity remains; a per-user or filesystem quota can be exceeded; a Desktop VM disk can hit its limit; a remote backend can reject writes. Each can present a different error or misleading host-side free-space reading.

Docker's container writable-size reporting is not a complete accounting of mounted data, images, logs, caches, and external storage. Start with `docker system df -v`, then inspect the actual backing filesystem and log policy. A large root layer and a large named volume require different retention decisions.

Cgroup I/O controls can constrain supported block-device workloads, but their behavior depends on the kernel, controller availability, filesystem, and I/O path. Remote network storage and cached operations may not follow a simplistic “bytes written by this process” model. See [cgroup v2 I/O and memory controls](https://docs.kernel.org/admin-guide/cgroup-v2.html).

Plan headroom for compaction, migrations, temporary files, backup staging, and recovery—not only steady-state database size. A maintenance operation can briefly require much more space than normal writes. Alert on growth rate and remaining time as well as a fixed percentage.

## 12.23 · Troubleshoot the failing file operation

{{ST_DIAGNOSIS}}

| Symptom | Check first | Avoid assuming |
| --- | --- | --- |
| `Permission denied` | Numeric credentials, parent traversal, labels and ACLs | Root is the only solution |
| `Read-only file system` | Effective mount flags and backend state | Mode-bit changes will repair it |
| `No space left on device` | Blocks, inodes, quotas, backend capacity | Host desktop free space is the relevant value |
| Files disappear after replacement | Mount destination and volume identity | Image corruption caused it |
| Image defaults seem outdated | Existing volume contents and initialization rules | A rebuild migrates persistent data |
| Deleted log still consumes space | Open descriptors and log rotation | Repeating deletion frees the remaining reference |
| Intermittent long writes | Sync latency, backend contention, network and queues | Average throughput predicts tail latency |
| Restore starts but app fails | Ownership, schema, credentials, versions, completeness | A successful extraction is a successful recovery |

Work from the precise operation and path. `EACCES` while opening a file is different from an I/O error reported during sync. Keep logs of the original error and actual mount configuration before attempting a repair. Changing ownership recursively without identifying the source can damage shared data outside the intended container.

## 12.24 · Lab preparation and scope

The next seven labs use a POSIX shell, a reachable Engine, and Linux containers from `alpine:3.22`. They were syntax-checked during authoring but **not executed against a live Docker Engine**. Expected results explain what to verify, not a claim that the environment has already produced them. Run the setup and labs in one shell.

Lab 4 uses a bind mount and assumes a local Linux Engine or local Desktop context with the temporary path shared. Remote contexts need a path prepared on the daemon host. The remaining labs use volumes and do not assume a workstation bind path.

```sh
set -eu
ST_RUN="journey-storage-$(date +%s)-$$"
ST_VOL="$ST_RUN-data"
ST_SEED="$ST_RUN-seed"
ST_EMPTY="$ST_RUN-empty"
ST_RESTORE="$ST_RUN-restored"
ST_LAYER="$ST_RUN-layer"
docker context show
docker version
docker pull alpine:3.22
docker volume create "$ST_VOL"
docker volume create "$ST_SEED"
docker volume create "$ST_EMPTY"
docker volume create "$ST_RESTORE"
```

These are disposable, uniquely named teaching resources. Do not substitute a production database volume into the archive, ownership, or cleanup experiments. Record the generated names so interrupted work can be cleaned up selectively later.

## 12.25 · Lab 1: retain and then remove the writable layer

```sh
docker run --name "$ST_LAYER" alpine:3.22 \
  sh -c 'if test -f /marker; then cat /marker; else printf "container-local\n" > /marker; fi'
docker start -a "$ST_LAYER"
docker diff "$ST_LAYER"
docker rm "$ST_LAYER"
docker run --rm alpine:3.22 sh -c \
  'if test -e /marker; then echo unexpected-marker; else echo fresh-root; fi'
```

The first execution creates a marker. Starting the same container again reads it. Removing that container discards its private root changes; a fresh container has no marker. This directly separates restart persistence from replacement persistence.

No volume participates in this experiment. The image remains unchanged even though the container wrote a new file. `docker diff` observes root-view changes; it is not evidence that the image registry received a new artifact or that a backup exists.

## 12.26 · Lab 2: persistence and read-only sharing

```sh
docker run --rm --mount "type=volume,src=$ST_VOL,dst=/data" \
  alpine:3.22 sh -c 'printf "survives replacement\n" > /data/message'
docker run --rm --mount "type=volume,src=$ST_VOL,dst=/data,readonly" \
  alpine:3.22 sh -c \
  'cat /data/message; if touch /data/not-allowed; then echo unexpected-write; exit 1; else echo expected-read-only; fi'
docker volume inspect "$ST_VOL"
```

The second container reads data created by the removed first container. Its attempt to create another file should fail through its read-only mount. The volume remains after both temporary containers disappear.

The read-only property belongs to that attachment. A separately authorized read-write attachment could still modify the volume. This is useful for a producer/consumer architecture but is not immutable publication unless writer access is also controlled.

## 12.27 · Lab 3: initial population versus nocopy

```sh
docker run --rm --mount "type=volume,src=$ST_SEED,dst=/etc" \
  alpine:3.22 sh -c 'test -f /etc/alpine-release && cat /etc/alpine-release'
docker run --rm --mount "type=volume,src=$ST_EMPTY,dst=/etc,volume-nocopy" \
  alpine:3.22 sh -c \
  'if test -e /etc/alpine-release; then echo unexpected-seed; exit 1; else echo expected-no-image-seed; fi'
```

The first empty volume should receive the image's existing `/etc` content. The second disables population, so the image's release file is obscured. Docker may still provide its managed hostname, hosts, and resolver mounts; do not interpret those special files as a failure of `nocopy`.

Mounting over `/etc` is solely a small disposable demonstration. It is not a recommended application layout. A production seed experiment should use a dedicated image path containing known seed files and a clearly versioned initialization contract.

## 12.28 · Lab 4: bind mounts edit the host's files

```sh
ST_DIR=$(mktemp -d "${TMPDIR:-/tmp}/journey-storage.XXXXXX")
printf 'from host\n' > "$ST_DIR/message"
docker run --rm --mount "type=bind,src=$ST_DIR,dst=/work" \
  alpine:3.22 sh -c 'cat /work/message; printf "from container\n" >> /work/message'
cat "$ST_DIR/message"
```

On the stated local setup, the host read should include the appended line. The container did not create an independent copy merely because `/work` looks like a private path. Container-side writes reached the explicitly shared source.

If permissions or SELinux policy reject the operation, preserve that evidence and use the identity/policy sections to understand it. Do not broaden the mount to an entire home directory to make the test pass. In a remote context, a local `mktemp` directory is not automatically present at the remote daemon; prepare an appropriate remote path or skip this local-only experiment.

## 12.29 · Lab 5: a read-only root with bounded tmpfs

```sh
docker run --rm --read-only --memory 128m \
  --tmpfs /scratch:rw,nosuid,nodev,noexec,size=16m \
  alpine:3.22 sh -c \
  'printf "temporary\n" > /scratch/message; cat /scratch/message; if touch /root-write; then echo unexpected-write; exit 1; else echo expected-read-only-root; fi'
docker run --rm --read-only \
  --tmpfs /scratch:rw,nosuid,nodev,noexec,size=16m \
  alpine:3.22 sh -c 'test ! -e /scratch/message && echo fresh-tmpfs'
```

The root write should fail while scratch succeeds. A fresh container's tmpfs has no marker. The size option caps that filesystem; the memory limit constrains the container's broader memory usage. Neither grants extra physical RAM.

This experiment does not prove secrets cannot reach disk through swap or another mechanism. It proves the visible writable destinations and the tested lifecycle. A strong technical conclusion states exactly what the observation supports.

## 12.30 · Lab 6: non-root ownership as an explicit contract

```sh
docker run --rm --mount "type=volume,src=$ST_VOL,dst=/data" \
  alpine:3.22 sh -c \
  'mkdir -p /data/app; chown 10001:10001 /data/app; chmod 750 /data/app'
docker run --rm --user 10001:10001 --cap-drop ALL \
  --mount "type=volume,src=$ST_VOL,dst=/data" \
  alpine:3.22 sh -c 'id; printf "owned by app\n" > /data/app/owned; ls -ln /data/app/owned'
docker run --rm --user 10002:10002 --cap-drop ALL \
  --mount "type=volume,src=$ST_VOL,dst=/data" \
  alpine:3.22 sh -c \
  'if cat /data/app/owned; then echo unexpected-access; exit 1; else echo expected-denied; fi'
```

The initialization container creates one narrowly owned directory. The intended app identity can write there; a different identity should be denied. The main process does not need root merely because initialization required setting ownership.

The host-visible IDs can differ under user-namespace mappings. Judge the test using the actual configured environment. Some remote filesystems impose server-side ownership restrictions such as root squashing; an unsuccessful `chown` then reflects a backend policy that a container flag cannot erase.

## 12.31 · Lab 7: archive simple data and restore independently

No writer is active against the lab volume during this exercise. The archive is a teaching backup of static files, not a live-database backup recipe. It is streamed through the CLI so the archive file is created on the client machine without a bind mount.

```sh
ST_BACKUP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/journey-backup.XXXXXX")
ST_ARCHIVE="$ST_BACKUP_DIR/data.tar"
docker run --rm --mount "type=volume,src=$ST_VOL,dst=/data,readonly" \
  alpine:3.22 tar -C /data -cf - . > "$ST_ARCHIVE"
test -s "$ST_ARCHIVE"
docker run --rm -i --mount "type=volume,src=$ST_RESTORE,dst=/restore" \
  alpine:3.22 tar -C /restore -xf - < "$ST_ARCHIVE"
docker run --rm --mount "type=volume,src=$ST_RESTORE,dst=/data,readonly" \
  alpine:3.22 sh -c 'cat /data/message; cat /data/app/owned; ls -ln /data/app/owned'
docker run --rm --user 10001:10001 --cap-drop ALL \
  --mount "type=volume,src=$ST_RESTORE,dst=/data,readonly" \
  alpine:3.22 cat /data/app/owned
```

Check content and numeric ownership, including a read by the intended app identity. The destination is a separately created volume; the source remains unchanged. This simple archive does not validate ACLs, extended attributes, sparse files, database consistency, or cross-platform metadata compatibility.

A nonempty archive is only an intermediate check. For real data, add checksums, inventory comparisons, application queries, recovery timing, and retained logs of the restore result. Do not promote an unverified archive to your only recovery copy.

## 12.32 · Lab cleanup and deletion boundaries

After inspecting the restored data, these commands delete only the four uniquely named disposable volumes. They permanently remove those lab datasets. Keep the archive if you want to inspect it further.

```sh
docker volume rm "$ST_VOL" "$ST_SEED" "$ST_EMPTY" "$ST_RESTORE"
printf 'Host bind experiment directory: %s\n' "${ST_DIR:-not-created}"
printf 'Backup archive retained: %s\n' "$ST_ARCHIVE"
```

Remove the printed temporary directories separately when you no longer need them. The tutorial intentionally avoids a recursive host deletion command constructed from a possibly lost shell variable. If a lab stopped midway, inspect resources carrying the recorded prefix and remove them individually.

Do not use `docker volume prune`, `docker system prune --volumes`, or `compose down -v` as generic cleanup instructions for an unfamiliar environment. Those commands have broader resource-selection rules than this lab's named-object removal. “Unused by a running container” does not mean “unneeded business data.”

## 12.33 · Migration, rollback, and multi-host placement

A local volume is associated with its host. Scheduling a replacement task on another node does not automatically move the original data there. An identically named local volume on a second host can represent a different empty dataset. A multi-host deployment needs deliberate placement constraints, supported shared storage, data replication, or a managed external service.

Migration should preserve both bytes and meaning. Record the source version, schema state, expected ownership, backend characteristics, and application configuration. Copy through a consistent method, verify the destination independently, then switch traffic under a defined cutover plan. Keep a rollback path that accounts for writes made after the switch.

Image rollback alone is not data rollback. If a new application migrates the schema irreversibly, the old image may no longer understand the current database. Prefer compatible staged migrations when rollback is a requirement. When a destructive migration is unavoidable, define recovery time and acceptable data loss before deployment.

Do not edit Docker's private storage directories to migrate a live Engine. Use supported application, volume, backup, and Engine procedures. Direct manipulation can break metadata relationships even when the directory contents look ordinary.

## 12.34 · Architecture choices and tradeoffs

| Architecture | Strong fit | Main tradeoff |
| --- | --- | --- |
| Container writable layer | Disposable experiments and replaceable state | Coupled to container removal; backend overhead |
| Bind mount | Local editing and host-owned configuration | Path, ownership, platform, and host-access coupling |
| Named local volume | Deliberate single-host persistent data | Host failure boundary and independent backup duties |
| tmpfs | Small bounded transient working sets | Memory pressure and intentionally lost contents |
| Remote filesystem volume | Workloads needing supported shared file semantics | Network availability, locking, caching, and server policy |
| Dedicated block-backed storage | Supported database/storage stack | Attachment ownership, filesystem coordination, recovery |
| External database or object service | Data with an independent service lifecycle | Network, credentials, API semantics, cost, and provider recovery policy |

The best choice depends on the data contract, not whether one option is “more Docker.” For a developer, fast source edits may dominate. For a database, consistent writes and recoverability dominate. For an upload platform, independent object lifecycle and retention can dominate.

Document the failure domain at every layer: container, VM, physical host, disk, storage cluster, region, account, and credentials. Two copies on one disk are not independent protection from that disk's failure.

## 12.35 · Expert review questions and worked answers

**Can two containers have isolated mount namespaces and still corrupt the same files?** Yes. Separate mount views can expose the same writable backing data. Writer coordination is a separate responsibility.

**Why does rebuilding an image not update files in an old volume?** The mount resolves to existing mutable storage. Image changes do not automatically migrate or overwrite that authoritative state.

**Does read-only guarantee constant content?** It prevents writes through that access path. Another writer may change the same data. Immutable publication needs a controlled writer and versioning protocol.

**Why can a backup command exit successfully yet fail the recovery requirement?** It may capture an inconsistent dataset, omit required metadata or globals, depend on missing keys, or restore too slowly. Restore verification tests the real contract.

**What does a successful `write` prove?** That the reported bytes were accepted according to the system call's semantics. It does not by itself prove application-level transaction durability or survival of host loss.

**What should a storage architecture review trace?** Path resolution, mount source, identity mapping, access policy, filesystem semantics, sync behavior, device or server failure domain, retention, and an independently tested recovery path.

## 12.36 · References and the transition to Compose

Use Docker's [storage overview](https://docs.docker.com/engine/storage/), [volumes](https://docs.docker.com/engine/storage/volumes/), [bind mounts](https://docs.docker.com/engine/storage/bind-mounts/), [tmpfs](https://docs.docker.com/engine/storage/tmpfs/), and [containerd image store](https://docs.docker.com/engine/storage/containerd/) documentation for supported integration details.

The Linux [mount namespace](https://man7.org/linux/man-pages/man7/mount_namespaces.7.html), [open](https://man7.org/linux/man-pages/man2/open.2.html), [rename](https://man7.org/linux/man-pages/man2/rename.2.html), and [fsync](https://man7.org/linux/man-pages/man2/fsync.2.html) manuals explain the underlying contracts. Consult the backend's own filesystem and storage documentation before relying on a particular crash or concurrency guarantee.

For PostgreSQL, start with its [logical backup](https://www.postgresql.org/docs/current/backup-dump.html) and [filesystem backup](https://www.postgresql.org/docs/current/backup-file.html) guidance and use the version appropriate to the deployed database. The next chapter combines the networking and storage contracts in a complete Compose application: service discovery, intended publication, explicit mounts, initialization, and dependency behavior.
