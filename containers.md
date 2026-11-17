A container is a process environment assembled from an application artifact and an execution policy. Its isolation comes from several cooperating kernel mechanisms, not from a single invisible wall. To understand it, ask four questions: **what can this process see, what may it do, how much may it consume, and which resources does it deliberately share?**

This chapter follows Journey, our web application, from an image to a running Linux process. We first draw the architecture, then examine each component and resource boundary. The reference implementation is an ordinary Linux Docker Engine using a conventional OCI runtime. Rootless Docker, Desktop backends, shared pod environments, system containers, sandbox runtimes, and Windows isolation are compared explicitly. Product defaults vary; examples state their assumptions.

{{CT_OUTLINE}}

## 6.1 · From a virtual machine to an isolated process

In Chapter 5, the application issued system calls to a guest kernel; the hypervisor controlled that guest's virtual hardware. An ordinary Linux container removes the separate guest kernel from this arrangement. Its processes issue system calls to the execution host's Linux kernel. If that host is itself a VM, the shared kernel is the VM's kernel.

An image can supply a different distribution's libraries, shell, package manager, and application files. It does not thereby supply a different running kernel. An Ubuntu userspace container on a compatible Linux host uses the host kernel while retaining Ubuntu userspace files. Kernel features, executable architecture, and system-call compatibility still constrain what runs.

A container process has ordinary process machinery: threads, registers, virtual memory, credentials, open file descriptors, and a scheduler entry. Additional configuration assigns namespace membership, a filesystem view, resource accounting, and security policy. The Linux kernel does not need a single all-encompassing “Docker container” object to enforce these properties.

**Example:** two Journey containers can both see their server as PID 1, both contain `/app`, and both listen on port 8080. The numeric names and paths refer to different configured views. They still compete for physical CPU time, memory bandwidth, and storage capacity. If both are given the same writable data mount, that data is shared despite their different process IDs.

“Lightweight” describes avoided guest-OS machinery and opportunities to share immutable data. It does not mean free CPU, compressed application memory, guaranteed fast startup, or automatic protection from hostile code. Choose a boundary based on the resources and trust relationships that matter.

## 6.2 · Architecture families: identify the actual boundary

Container packaging and runtime isolation are separate choices. A compatible image may be launched through different execution architectures. Do not infer the security boundary solely from a Dockerfile or an OCI logo.

{{CT_FAMILIES}}

| Family | System-call and kernel path | Useful application | Principal tradeoff |
| --- | --- | --- | --- |
| Native Linux process container | Application enters the shared Linux kernel | Ordinary services, CI steps, development | Shared kernel and host-wide resources remain in the trust model |
| Rootless process container | Same kernel, with user-namespace mappings and an unprivileged daemon | Developer environments, reducing daemon authority | Networking, storage, and controller delegation need compatible support |
| Containers inside a general VM | Container enters a shared guest kernel; VM adds an outer boundary | Desktop Linux backends, cloud nodes | Guest maintenance and two layers of networking/storage |
| Userspace-kernel sandbox | Application interfaces are handled by a sandbox implementation | Workloads needing reduced direct host-kernel exposure | Compatibility and workload-dependent overhead |
| VM-backed container sandbox | Application uses a guest kernel within a lightweight VM arrangement | Stronger workload separation with container workflows | VM memory, startup, device, and operational costs |
| Windows containers | Windows process isolation or Hyper-V isolation | Windows application dependencies | Windows-specific compatibility and management rules |

A system container is another workload shape: it may run an init system and many services within OS-level isolation. An application container usually organizes lifecycle around one primary service. That is an operational convention, not a rule that containers can have only one process.

Several containers may intentionally share a boundary. A Kubernetes Pod commonly shares one network namespace among its containers. A VM-backed runtime may establish a VM boundary around a pod or sandbox rather than around every individual application process. Always identify the unit being isolated.

## 6.3 · The complete architecture: build, control, and execution

{{CT_OVERVIEW}}

The diagram separates three paths. **The artifact path** turns source and build inputs into image content, then distributes that content. **The control path** accepts commands and prepares execution. **The application path** is the running process interacting with the kernel and permitted resources.

This separation resolves a common misconception: every application system call does not travel through Docker CLI → dockerd → containerd → runc. Those components establish and supervise the environment. Once started, an ordinary application runs under kernel enforcement. Its `read()`, `write()`, and `connect()` operations are not Docker API requests.

Consider an HTTP request to Journey. Network rules and kernel networking deliver a packet to its socket. The scheduler runs a Journey thread. That thread reads request bytes, opens an application file, and perhaps connects to a database. Docker may collect the process's standard output, but it is not an HTTP proxy just because it launched the server.

The control path still matters enormously. Whoever can instruct a sufficiently privileged daemon to attach host paths, devices, or namespaces can change the boundary. The management API can have more authority than the application shell inside an individual container.

The exact placement of image services, networking helpers, and storage management depends on Engine version and configuration. The diagram is a responsibility map, not a claim that every installation has the same processes or storage directories.

## 6.4 · Component inventory: role, ownership, and limits

| Component | Main responsibility | Boundary it does not establish by itself |
| --- | --- | --- |
| Docker CLI and context | Select an endpoint and submit commands | Kernel isolation or host authorization |
| Compose | Resolve a multi-service model and request Engine operations | A cluster scheduler or a new kernel primitive |
| Engine API and dockerd | Manage containers, networks, mounts, image operations, and policy inputs | An independent guest kernel per container |
| Buildx and BuildKit | Select builders, execute build graphs, manage caches and outputs | Runtime isolation of the deployed application |
| Registry | Distribute image manifests and content blobs | Trustworthiness of the code it stores |
| Image content store | Retain content-addressed image data | A running filesystem mount or process |
| Storage driver or snapshotter | Prepare filesystem views and writable snapshots | Application-level data consistency |
| containerd | Manage lower-level runtime tasks and associated services | Every high-level Docker network or volume feature |
| Runtime shim | Bridge runtime lifecycle, process exit, and I/O | Application readiness or universal restart guarantees |
| OCI runtime, commonly runc | Establish the configured process environment | An ongoing userspace emulator of each syscall |
| Linux namespaces | Provide selected resource views | Resource quotas or protection against all kernel flaws |
| cgroup controllers | Account, limit, or distribute resources | A private network, root filesystem, or UID mapping |
| Credentials and capabilities | Decide ordinary and privileged authority | A complete syscall filter or mandatory policy |
| seccomp and Linux security modules | Restrict operations through different kernel interfaces | Automatic safe configuration for any workload |
| Network drivers and host networking | Connect endpoints and implement selected forwarding | An application-level authentication policy |
| Guest/backend integration on Desktop | Bridge the desktop and Linux execution environment | Identical native-Linux paths and performance |

Treat this table as a debugging map. An image pull failure belongs to the artifact/authentication path; a failed `execve()` belongs to launch and executable compatibility; a dropped packet belongs to listener, route, forwarding, or policy configuration. “Docker is broken” is too broad to locate a failed boundary.

## 6.5 · Images, OCI artifacts, and the root filesystem

An image is a stored description of filesystem changes and execution defaults. An OCI image manifest points to configuration and layer content; an image index can point to platform-specific manifests. The configuration can record defaults such as environment, working directory, user, and command. A tag is a mutable reference; a digest identifies content. See the [OCI image model](https://github.com/opencontainers/image-spec/blob/main/spec.md).

An image is not an OCI runtime bundle. A runtime bundle describes an execution environment, conventionally using `config.json` and a root filesystem. An Engine can combine image metadata with runtime overrides to construct that environment. Image configuration alone does not determine which host directories, network namespace, devices, or limits will be used.

For Journey, imagine an image containing Python, dependencies, and `/app/app.py`. Starting two instances gives both access to that image content. Each can have a separate writable root snapshot. Creating `/tmp/result` in one normally does not create it in the other. Attaching one shared volume at `/data`, however, intentionally gives both a path to common storage.

Image layers are transport/storage changesets; they are not necessarily one-to-one with live kernel mounts. Snapshotters can unpack or otherwise expose data in different ways. Never deduce the exact host directory layout from the conceptual layer diagram.

**Portability test:** can this CPU execute the binary, can this kernel satisfy the needed interfaces, and are the required external resources configured? Multi-platform publication selects different platform artifacts. It does not convert an arbitrary binary into another architecture, supply a missing kernel feature, or make database schema versions interchangeable.

## 6.6 · Engine, build system, and registry: the control boundary

The CLI can be local while the daemon is remote. A command's host path, network endpoint, and storage effects must be interpreted relative to the execution host. A remote daemon cannot automatically bind-mount a directory that exists only on the laptop running the CLI.

The Engine accepts a container configuration and coordinates the resulting objects. Compose sends related requests for services, networks, and volumes. It does not replace the Engine or manufacture an additional isolation layer. Buildx and BuildKit belong to the build workflow; their builder may differ from the daemon later running the image. A successful build export therefore need not imply the local run target has that image loaded.

Registries store artifacts. Pulling verifies referenced content against its digest, but digest integrity is different from publisher trust, vulnerability status, or an organization's approval. Distribution, scanning, provenance, signing, and admission policy solve distinct problems. Those later production topics build on this architecture.

A rootful Docker API is a privileged control surface. Granting an application the daemon socket can let it request environments with authority far beyond its original container. A read-only filesystem mount of a Unix socket does not turn the socket's API into a read-only API. The receiver still decides which operations a connected client may request.

Use the [Docker platform overview](https://docs.docker.com/get-started/docker-overview/), [build architecture](https://docs.docker.com/build/concepts/overview/), and [Engine security model](https://docs.docker.com/engine/security/) to distinguish these responsibilities. For every command, first identify the active context and daemon, then reason about its authority.

## 6.7 · containerd, shims, and the low-level runtime

containerd is a runtime service used beneath higher-level systems. In a conventional Docker arrangement, the Engine delegates lower-level container execution work through containerd. containerd's architecture supports runtime integrations rather than requiring every runtime to implement the same internal mechanism.

The runtime shim connects containerd's task interface to a running workload. It participates in lifecycle management, process exit reporting, and stream handling. This arrangement decouples workload supervision from keeping the low-level launcher alive. The number and grouping of shim processes can vary with runtime design; one shim per visible application is not a universal law. See [containerd Runtime v2](https://github.com/containerd/containerd/blob/main/docs/runtime-v2.md).

A conventional OCI runtime such as runc consumes the runtime configuration and creates the process environment. It performs setup involving namespaces, mounts, credentials, resource placement, and security controls, then launches the configured executable. It is not the kernel and does not interpret all instructions of the resulting process.

The [OCI Linux configuration specification](https://github.com/opencontainers/runtime-spec/blob/main/config-linux.md) standardizes inputs including namespace, resource, device, and security configuration. Standardized inputs make implementations interoperable; they do not require identical security boundaries. A sandbox runtime can fulfill an interface while using a different execution architecture beneath it.

**Lifecycle implication:** an application can outlive a short-lived launch command. However, survival of daemon restarts depends on the Engine's live-restore and runtime configuration. Do not replace an operational test with the simplistic claim that “the shim means stopping any daemon is always harmless.”

## 6.8 · Follow container creation from request to first instruction

{{CT_STARTUP}}

A conceptual native-Linux startup sequence is:

1. Resolve the target daemon and requested image, obtaining missing content according to pull policy.
2. Combine image defaults with the requested command, user, mounts, network attachments, limits, and security settings.
3. Prepare a root filesystem snapshot and resources such as volume mounts and network endpoints.
4. Create the runtime task and arrange its cgroup placement and namespace configuration.
5. Establish a controlled mount tree, root directory, proc/device views, and standard streams.
6. Apply the intended credentials, capability state, syscall restrictions, and mandatory security policy.
7. Execute the application and report task state through the runtime supervision path.
8. Check application readiness separately before treating the service as usable.

This is a dependency-oriented teaching sequence. Actual implementations coordinate several processes and may create a child before completing its network or filesystem setup. The runtime must avoid exposing an incompletely constrained application during these transitions. Do not copy this sequence into a homemade privileged launcher and assume the ordering is sufficient.

The last step is crucial. A running process may still be loading configuration, applying migrations, or waiting for a database. Runtime success proves that an executable started under the requested environment; it does not prove the application meets its service contract.

Compare failures: a missing image is an artifact problem; an invalid mount source is a setup problem; a missing dynamic loader is an execution problem; a database connection timeout is an application/network dependency problem. These happen at different stages even if the user sees them all after `docker run`.

## 6.9 · Under the hood: process objects, syscalls, and enforcement

The kernel tracks process/thread state through structures representing tasks, credentials, memory mappings, filesystem context, open descriptors, namespace membership, and resource-group membership. A system call executes kernel code using that caller's context. It is this context that gives two otherwise similar calls different outcomes.

For example, `openat()` resolves a path through the caller's root, working directory or directory descriptor, and mount view. Permission and security checks use the caller's credentials and applicable policy. `bind()` acts on a socket in a particular network namespace. `kill()` resolves a target using PID visibility and then applies permission rules.

Namespace setup uses interfaces such as `clone()`/`clone3()`, `unshare()`, and `setns()`. Creating a namespace, joining one, and changing which namespace future children enter are not identical operations. Runtime implementations must manage these distinctions and their permission requirements. Namespace references can also outlive one process through open descriptors or persistent mounts. See the [namespace API overview](https://man7.org/linux/man-pages/man7/namespaces.7.html).

An open file descriptor is especially important: it is already a reference to an object. Restricting future path lookup does not necessarily revoke a previously opened file, directory, device, or socket. Runtimes must control inherited descriptors, not just arrange attractive-looking directory trees.

**Memory clarification:** ordinary process virtual-memory protection separates address spaces; container packaging does not create a new CPU memory-translation stage comparable to a VM's EPT/NPT. Permissions, process relationships, kernel interfaces, explicit shared memory, and vulnerabilities still affect access. Resource accounting is another separate mechanism, examined below.

## 6.10 · Namespace inventory: exactly what gets a separate view

{{CT_NAMESPACES}}

| Namespace | Separate view or identifiers | What it does not isolate by itself |
| --- | --- | --- |
| PID | Process numbers and visibility within a hierarchy | CPU time, all tracing authority, or guest kernels |
| Mount | Mount topology visible to a process | Underlying file contents intentionally mounted in both views |
| Network | Interfaces, routes, sockets/ports, network-stack state | Reachability to allowed peers or physical link bandwidth |
| User | UID/GID mappings and namespace-scoped privilege | All host kernel attack surface or all mounted data |
| UTS | Hostname and NIS domain name | DNS zones, network access, or kernel version |
| IPC | System V IPC and POSIX message-queue identifiers | Every possible shared-memory or socket channel |
| Cgroup | Presentation of cgroup paths/root | The controller limits themselves |
| Time | Selected monotonic/boot clock offsets | A private arbitrary wall clock or independent CPU time |

Linux supports these mechanisms, but a particular container does not necessarily get a new instance of every namespace. Docker options can explicitly share a host or peer namespace; user and time namespace behavior depends on configuration/support. Inspect effective state instead of assuming the table describes a universal default.

The boundaries are composable. Two processes can share a network namespace while having different mount namespaces. Conversely, sharing a file does not require sharing PID visibility. A container label is therefore a useful management abstraction, but the actual sharing graph is defined by individual resources.

The [namespace reference](https://man7.org/linux/man-pages/man7/namespaces.7.html) enumerates these types. The following sections explain their mechanisms and limitations separately, then connect them to cgroups and authority controls.

## 6.11 · PID namespaces, process visibility, and PID 1

A PID namespace gives processes a local numbering system. A task can have one PID inside its container and a different PID in an ancestor namespace. The execution host can ordinarily observe descendant tasks; the inner namespace does not gain a reciprocal view of all host processes. Two containers can both have PID 1 without referring to the same task. See [PID namespaces](https://man7.org/linux/man-pages/man7/pid_namespaces.7.html).

The namespace's first process has init-like responsibilities and special signal semantics. It must handle the application's shutdown behavior appropriately and arrange reaping of orphaned children. When the namespace init exits, the kernel terminates the remaining processes in that PID namespace. Keeping a container alive with a shell changes the lifecycle owner; it does not magically supervise all services correctly.

Suppose Journey launches a worker that forks a child and exits without collecting it. Someone must eventually reap that child's exit status. An application with appropriate process management or a small init helper can handle this. Docker's `--init` option supplies an init process for forwarding/reaping duties; it is not a full application supervisor or readiness controller.

A mounted `/proc` view also matters. Tools such as `ps` discover processes through procfs. A coherent container environment requires the intended procfs view, not merely a new PID namespace with an unrelated host procfs still exposed.

Visibility is only one permission layer. Debugging interfaces such as ptrace have additional credential, capability, and policy checks. Sharing PID namespaces makes observation possible but does not guarantee every tracing operation is authorized. Never treat a short `ps` listing as complete evidence of the security boundary.

## 6.12 · Mount namespaces, root selection, and filesystem isolation

A mount namespace determines the mount topology through which a process resolves filesystem paths. The runtime prepares an image-backed root, adds requested mounts, and establishes the process's root directory. Techniques include `pivot_root()` and carefully managed mount operations; the precise mechanism varies with runtime and rootless constraints.

A changed root directory alone is not a complete sandbox. `chroot()` changes pathname interpretation, but does not independently supply PID/network isolation, resource limits, syscall restrictions, or complete privilege confinement. Retained directory descriptors and excess privilege can undermine simplistic root-changing schemes.

Mount propagation controls whether mount/unmount events spread between related trees. Private, shared, and slave relationships answer a different question from whether file contents are writable. A read-only mount can still participate in a topology with submount considerations; recursively read-only behavior is kernel/configuration dependent. See [mount namespaces and propagation](https://man7.org/linux/man-pages/man7/mount_namespaces.7.html).

**Example:** the runtime mounts a host source directory at container `/src`. Both views reach the same underlying data. The container's private mount namespace isolates where the mount appears; it does not duplicate the files. If write access is allowed, editing `/src/app.py` changes shared source. That is intended sharing, not a filesystem escape.

The runtime also handles sensitive kernel-facing paths. `/proc`, `/sys`, and `/dev` are not simply ordinary image directories. Their mounts, masked paths, read-only regions, and allowed devices must match the workload's authority. A convincing directory tree can coexist with dangerous access through one exposed socket or device.

## 6.13 · Image layers, OverlayFS, snapshots, and copy-up

{{CT_STORAGE}}

A common storage implementation presents lower read-only image data together with an upper writable area. OverlayFS supplies a merged filesystem view: an unchanged file can be read from a lower layer, while a modification may require copying the file into the upper layer before changing it. A deletion can be represented by an upper-layer marker hiding a lower entry. Directory and metadata behavior has additional subtleties; this is a conceptual model. See the [kernel OverlayFS documentation](https://docs.kernel.org/filesystems/overlayfs.html).

This explains why creating a new container can be cheaper than making a full independent copy of every image file. It also explains why a first write to a large lower-layer file may be more expensive than a later write to its upper copy. The writable layer belongs to that container's storage lifecycle; it is not automatically a durable application volume.

Do not equate “Docker storage” with one fixed `overlay2` directory layout. Docker supports the containerd image store with snapshotters as well as older graph-driver arrangements. Fresh Engine 29.0+ installations use the containerd image store by default according to the [current Docker storage documentation](https://docs.docker.com/engine/storage/containerd/); upgraded systems can retain a different backend. Inspect the running daemon.

**Failure analysis:** deleting a file in a later image layer does not necessarily remove its bytes from an earlier distributed layer. Removing a secret after copying it into a build can leave the secret recoverable from image content. Likewise, hiding a directory with a runtime mount does not erase its original image contents.

A container root snapshot, an image layer archive, and a named volume are different objects. Their data ownership, export behavior, and deletion lifecycles must be evaluated separately.

## 6.14 · Bind mounts, volumes, tmpfs, and read-only roots

| Storage mechanism | Data owner and lifecycle | Isolation consequence |
| --- | --- | --- |
| Container writable root | Container snapshot/storage backend | Usually private to this instance; lost when that storage is removed |
| Bind mount | Explicit execution-host path | Direct sharing of selected host data and its permission model |
| Named volume | Engine-managed volume or external volume driver | Persists independently of a particular container; can be shared |
| tmpfs mount | Memory-backed filesystem on the execution host | Temporary data, charged resources; swap behavior depends on configuration |
| Read-only root | Root filesystem mounted without ordinary writes | Separate writable mounts can still accept changes |

A volume is not automatically a replicated disk, database backup, encrypted store, or access-control boundary. Two containers given the same writable volume can modify common data. The application must handle concurrency and ownership. See [Docker volumes](https://docs.docker.com/engine/storage/volumes/).

Bind mounts connect runtime execution to a host directory. With a remote daemon, the source is on that daemon's host. Desktop can provide an integration layer to share local desktop files into its Linux backend. Ownership, file notification, case sensitivity, and performance may therefore differ from a native Linux directory. See [bind mounts](https://docs.docker.com/engine/storage/bind-mounts/).

**Journey example:** mount source read-only at `/app`, provide a temporary writable `/tmp`, and keep database state in a deliberately managed data volume. A write to `/app` should fail; a write to `/tmp` should succeed temporarily; a write to the database volume may survive container replacement. These are three distinct policies inside one container environment.

A read-only root can reduce unintended modification, but it does not prevent data exfiltration, CPU abuse, or writes through another permitted channel. Always inspect the complete mount list, including sockets and devices. Do not infer immutability from one flag.

## 6.15 · Network namespaces, veth pairs, bridges, and endpoints

A network namespace gives a process a distinct network-stack context: interfaces, routes, addresses, port bindings, and related state. It includes its own loopback interface. Thus `127.0.0.1` refers to the local network namespace, not to an abstract “machine that owns Docker.” The [network namespace reference](https://man7.org/linux/man-pages/man7/network_namespaces.7.html) also distinguishes abstract Unix-domain socket names from pathname-based sockets.

In a common rootful Linux bridge configuration, a veth pair acts like a connected pair of virtual Ethernet endpoints. One end is placed in the container network namespace; the other connects to the host-side bridge. The bridge switches frames among attached endpoints. Host routing and firewall rules can carry traffic beyond that local segment.

| Component | Role in this arrangement |
| --- | --- |
| Container socket | Application endpoint bound to an address and port |
| Container interface | Sends/receives through the namespace's network stack |
| veth pair | Carries frames across the namespace attachment |
| Linux bridge | Connects local Ethernet endpoints |
| Host routing | Chooses paths between networks |
| Firewall/connection tracking | Applies policy and tracks supported flows |
| NAT or proxy mechanism | Implements selected address/port translations or forwarding |
| DNS service | Resolves names; it does not carry application traffic itself |

This is a common design, not a requirement for every container. Host networking, macvlan/ipvlan, overlay networks, rootless userspace networking, and Desktop integration use different paths. An image does not encode the chosen network driver.

A separate network stack prevents accidental port-namespace collisions and limits direct access to peer interfaces. It does not mean peers are unreachable. On an intentionally shared bridge, communication may be allowed. Reachability is determined by topology and policy, not by the word “isolated.”

## 6.16 · Trace an HTTP packet and a database connection

{{CT_NETWORK}}

Assume a current native-Linux rootful Engine, a user-defined bridge, Journey listening on `0.0.0.0:8080`, and `-p 127.0.0.1:18080:8080`. The host endpoint is port 18080; the application endpoint remains port 8080.

1. The host browser opens a connection to `127.0.0.1:18080`.
2. The configured publishing implementation maps or forwards that connection toward the container endpoint. Depending on platform, backend, and route, kernel translation and/or a proxy may participate.
3. The bridge/veth path delivers traffic into Journey's network namespace.
4. The container network stack applies its routing/socket lookup and relevant policy.
5. Journey accepts the connection and reads the request.
6. Replies follow the established path back to the browser.

The Engine's API is not on this per-request path. The runtime created the environment; the network machinery carries the traffic. IPv6, direct routing, alternative gateway modes, and Desktop/rootless configurations can change implementation details. See [port publishing](https://docs.docker.com/engine/network/port-publishing/) and [Docker firewall integration](https://docs.docker.com/engine/network/packet-filtering-firewalls/).

Journey then connects to `db:5432` on the same user-defined network. DNS provides the database endpoint address; Journey creates a separate TCP connection to that endpoint. It does not need a published database host port for this internal connection. `localhost:5432` would instead target Journey's own network namespace unless the two workloads deliberately shared one.

If Journey listens only on container `127.0.0.1`, forwarding to its container interface will ordinarily miss that listener. If both containers publish the same host address and port, the host endpoint conflicts despite their separate internal port spaces. These failures follow directly from the diagram.

## 6.17 · Network modes, DNS, and policy boundaries

| Arrangement | What is shared or attached | Appropriate reasoning |
| --- | --- | --- |
| User-defined bridge | A selected local network among endpoints | Service-name resolution and local reachability; explicit external publishing |
| Default bridge | Default local Docker bridge behavior | Do not assume identical automatic name resolution to a user-defined bridge |
| Host mode | Execution-host network namespace in supported configurations | No private container port space; host binding conflicts apply |
| None | No ordinary external attachment; loopback remains | Useful when the workload needs no network connectivity |
| Peer namespace | Network stack shared with another container | Same loopback and port space; deliberately reduced separation |
| Overlay | Logical networking across participating hosts | Encapsulation/routing plus cluster policy; encryption is a separate setting |
| macvlan / ipvlan | Alternative attachment to underlying networks | Different address, routing, host-reachability, and infrastructure requirements |
| Rootless/Desktop backend | Additional helpers or VM/backend paths | Diagnose the actual forwarder and execution-host boundary |

A user-defined bridge provides automatic name resolution between connected containers and better-scoped network grouping than the default bridge. See [Docker bridge behavior](https://docs.docker.com/engine/network/drivers/bridge/). Name resolution is not authentication: resolving `db` does not prove that any connected client is authorized to read the database.

Network separation also does not imply encryption. TLS, overlay encryption, database credentials, egress controls, and application authorization are distinct decisions. A private address can still be reachable by other workloads or the execution host.

A published port may be exposed more widely than intended if no host address is specified. Conversely, binding the published endpoint to loopback does not make the application invisible to peers already connected to its container network. Evaluate every route, not just the browser URL. Product-version fixes and gateway/firewall settings can affect reachability; inspect current configuration rather than relying on old firewall recipes.

## 6.18 · User namespaces, UID mappings, and the meaning of root

A Linux user namespace permits different numeric UID/GID interpretations inside and outside the namespace. The process might see UID 0 internally while being mapped to an unprivileged host identity. Capability checks are also scoped through user-namespace ownership relationships. Being root in a child user namespace does not grant all privileges in the initial host user namespace. See [user namespace semantics](https://man7.org/linux/man-pages/man7/user_namespaces.7.html).

{{CT_IDENTITY}}

A mapping line such as `0 100000 65536` illustrates an inside range beginning at 0 mapped to an outside range beginning at 100000. The exact map depends on configuration and nesting. This example is not a Docker default. Inspect `/proc/self/uid_map` and `/proc/self/gid_map` in the relevant process context.

Three choices must be distinguished: running the application as a non-root UID, remapping container UIDs with a rootful daemon, and running the daemon itself rootlessly. They change different authorities. Merely writing `USER 10001` in an image does not enable daemon rootless mode or create a user namespace.

**Permission example:** a bind-mounted directory owned by host UID 1000 may not be writable by a mapped container UID whose host identity is 110001. Matching displayed usernames is irrelevant; the actual credentials, mappings, filesystem metadata, ACLs, and mandatory policy decide access.

Without user remapping, rootful container UID 0 corresponds to host UID 0 at the identity level, but reduced capabilities, namespaces, and other restrictions still limit its operations. Avoid both extremes: it is neither automatically unconstrained host root nor harmless merely because a shell prompt is inside a container.

## 6.19 · UTS, IPC, time, and cgroup namespaces

**UTS namespace:** provides independent hostname and NIS domain-name state. A container can report a different hostname without changing the host's hostname. This is naming isolation, not a private DNS service. `uname -r` still reports the shared kernel's release rather than the image distribution's userspace version.

**IPC namespace:** separates System V IPC objects and POSIX message queues. This does not cover every communication mechanism. POSIX shared-memory objects are commonly exposed through a filesystem such as `/dev/shm`, so mount choices matter too. A shared file, inherited descriptor, or explicitly shared memory mapping is still a communication channel. See [IPC namespaces](https://man7.org/linux/man-pages/man7/ipc_namespaces.7.html).

**Time namespace:** supports offsets for selected monotonic and boot-time clocks. It does not provide an independently settable `CLOCK_REALTIME` for arbitrary container wall-clock changes. Kernel support does not imply the container tool enables a new time namespace by default. See [time namespaces](https://man7.org/linux/man-pages/man7/time_namespaces.7.html).

**Cgroup namespace:** changes how the process sees cgroup paths and the apparent hierarchy root. A process may see `0::/` even though its actual group is nested beneath host-managed ancestors. This presentation does not remove those ancestors' limits or create a CPU/memory quota. See [cgroup namespaces](https://man7.org/linux/man-pages/man7/cgroup_namespaces.7.html).

These distinctions prevent misleading observations. A different hostname proves only that a naming property differs. A short cgroup path does not prove an absence of accounting. A private IPC namespace does not prove that `/dev/shm` or other application storage is private. Interpret each observation within the resource it describes.

## 6.20 · Cgroups and CPU: budgets, weights, and placement

Namespaces answer which resource view a process uses; cgroups organize resource accounting and control. On cgroup v2, processes belong to a hierarchical tree with controllers enabled and delegated according to host policy. Limits imposed by an ancestor constrain descendants even if an inner group asks for more. See the [cgroup v2 specification](https://docs.kernel.org/admin-guide/cgroup-v2.html).

{{CT_RESOURCES}}

CPU controls describe several different policies. A bandwidth quota caps CPU time over a period. A weight influences proportional competition when applicable peers contend. CPU affinity/cpuset controls where execution is permitted. None should be casually translated into “the container owns this many physical cores.”

For illustration, a quota of 50,000 microseconds per 100,000-microsecond period represents an aggregate budget of half a CPU's time. Multiple threads may consume that budget quickly on multiple allowed CPUs and then be throttled. Thus a nominal half-CPU limit can produce bursts and tail-latency effects; it need not resemble one core running continuously at half speed.

Consider Journey and an image-processing worker. Separate PID namespaces do nothing to keep the worker from consuming scheduler time. A resource policy can cap the worker or adjust competition, while monitoring reveals whether throttling correlates with request latency. CPU affinity can improve locality but also concentrate contention.

Docker exposes resource controls through runtime options; support depends on the host and controller setup. Containers do not receive useful per-workload CPU or memory caps merely because they exist. See [Docker resource constraints](https://docs.docker.com/engine/containers/resource_constraints/). Record configured limits and observed throttling separately from application throughput.

## 6.21 · Memory: address spaces, accounting, reclaim, and OOM

There are two distinct questions: **can process A access process B's memory**, and **how much memory may A's workload consume**? The first involves ordinary process memory protection and authority. The second involves accounting, reclaim, limits, and host capacity. A cgroup is not a replacement for virtual-memory protection.

A workload's memory cost includes more than its language heap. Anonymous memory, charged file cache, temporary memory-backed files, and other accounted kernel/application allocations can contribute. A dashboard showing only Python heap usage may miss important pressure. Shared data and accounting rules also make naive sums misleading.

In cgroup v2, `memory.current` reports usage, `memory.max` expresses a hard boundary, and `memory.high` can induce reclaim/throttling pressure before a hard ceiling. Swap has separate accounting and controls. Read these concepts in the [memory-controller documentation](https://docs.kernel.org/admin-guide/cgroup-v2.html), and consult Docker's flag semantics before assuming `--memory-swap` means only swap capacity.

When memory cannot be reclaimed sufficiently, allocation can fail or OOM handling can terminate processes. The application can also be affected by host-level pressure. An exit code of 137 indicates a SIGKILL-related exit convention, not proof by itself of an OOM kill: an explicit kill or enforced stop timeout can produce a similar result.

**Journey diagnosis:** correlate container state, cgroup memory events, host logs, workload metrics, and application behavior. Increasing the limit might postpone a leak rather than fix it. Reducing cache size might improve host stability without changing process visibility. Isolation design needs both permission boundaries and realistic capacity planning.

## 6.22 · Process counts, I/O, file descriptors, and omitted limits

A PID namespace creates a number space; it does not limit how many tasks can be created. A pids controller can cap task creation, including threads. Reaching that limit may make a thread-pool expansion fail even though the application sees very few top-level processes. Per-process resource limits are another mechanism; they are not identical to a hierarchical workload cap.

I/O controls can account or regulate supported block-device operations. Their effect depends on the storage stack, filesystem, device, scheduler, and how I/O is attributed. Do not assume a container's I/O quota controls a remote database service or all filesystem/network traffic. A writable-layer size limit, where supported, answers a capacity question rather than an I/O-rate question.

File descriptors, sockets, log storage, inode usage, network bandwidth, and shared services also need consideration. There is no universal default “safe container quota” that covers all of them. A workload can exhaust a host filesystem through logs even when its memory is capped; a request flood can overload a shared database without violating the client's CPU quota.

**Useful experiment:** configure a modest pids limit for a disposable workload, inspect its thread count, and reason about expected failure before deliberately stressing it. This tutorial avoids fork-bomb demonstrations because a controlled resource inspection teaches the mechanism without relying on host recovery.

The operational contract should specify CPU, memory, task count, temporary storage, persistent storage growth, logging, and network/external-service budgets where relevant. A container boundary becomes more dependable when each resource has an owner and an observable limit, rather than when one impressive flag substitutes for a complete model.

## 6.23 · Capabilities and no-new-privileges

Linux capabilities split privileged operations into more specific authorities. Network administration, binding restricted ports under applicable settings, changing ownership, and tracing have different checks. Capabilities are thread credentials, with effective, permitted, inheritable, bounding, and ambient sets participating in execution transitions. The [capability reference](https://man7.org/linux/man-pages/man7/capabilities.7.html) defines these sets and individual powers.

A conventional runtime starts with a selected capability policy rather than granting every host privilege. `--cap-drop ALL` can be a useful starting point for an application that needs no privileged operations, but it must be tested with the actual entrypoint, filesystem ownership, and process setup. Some applications legitimately require a narrow additional capability.

`CAP_SYS_ADMIN` is exceptionally broad. Adding it to fix an unexplained error can expose many unrelated kernel operations. Determine which operation failed and whether the application should perform it at all. The correct fix may be preparing permissions or a mount externally, not giving the application administrative authority.

The no-new-privileges flag prevents an execution transition from granting privileges it otherwise would gain through mechanisms such as set-user-ID or file capabilities. It does not remove privileges the process already possesses, make files read-only, or deny network access. See [kernel no-new-privileges](https://docs.kernel.org/userspace-api/no_new_privs.html).

**Example:** Journey serves HTTP on an ordinary high port and reads application files. It generally has no reason to administer network interfaces or mount filesystems. Run it with an appropriate non-root identity, restrict capabilities, and separately define mounts and network access. These controls cooperate; none is an alias for the others.

## 6.24 · Seccomp: reduce the syscall interface

Seccomp filters examine system-call metadata and can permit, deny, terminate, trap, or mediate operations according to the configured filter action. Common filters reason about the syscall number, architecture, and scalar argument values. They are not a general pathname policy engine: classic filters cannot safely treat an argument pointer as an arbitrary string to inspect. See [seccomp semantics](https://man7.org/linux/man-pages/man2/seccomp.2.html).

Docker supplies a default profile on supported systems. Its exact rules can evolve and depend on architecture and capabilities; do not memorize a fixed syscall count as the security contract. See [Docker seccomp profiles](https://docs.docker.com/engine/security/seccomp/).

{{CT_SECURITY}}

Imagine an application compromise that attempts an unusual kernel operation unrelated to serving HTTP. A suitable seccomp policy can deny the syscall even if the binary contains code to issue it. This reduces reachable kernel functionality; it does not prove every allowed syscall is bug-free or every allowed application action is safe.

Seccomp and capabilities overlap in some effects but ask different questions. A capability check evaluates authority for an operation. A filter evaluates the syscall invocation under its rules. An operation can fail either check. Conversely, an ordinary permitted `write()` can still corrupt data if the process has a writable descriptor to sensitive storage.

When debugging, identify the denied syscall, arguments, policy, and application requirement. Making the container broadly unconfined may hide the immediate failure while discarding unrelated protections. Prefer a minimal, reviewed adjustment when the operation is necessary, and verify the surrounding credential and mount configuration.

## 6.25 · AppArmor, SELinux, and mandatory access control

Linux security modules provide hooks for policy decisions throughout kernel operations. AppArmor and SELinux are two important implementations, with different policy models. AppArmor commonly expresses program/profile rules over resources including paths; SELinux uses security labels and policy relationships among subjects and objects. They supplement ordinary UID/GID permissions and capabilities.

On an AppArmor-enabled configuration, Docker can apply its generated default container profile or another loaded profile. Availability and enforcement are host properties, not image properties. See [Docker AppArmor integration](https://docs.docker.com/engine/security/apparmor/). SELinux-enabled systems similarly require compatible labels and policy, particularly around shared host data.

**Example:** a process with apparently correct Unix ownership still gets permission denied when writing a bind mount. The cause may be a mandatory policy decision. Changing the directory to mode 777 does not necessarily fix it and may create an unrelated exposure. Inspect the actual denial and the intended sharing model.

A broad host-directory relabel can affect host services, so label changes are not harmless cosmetic fixes. Shared-versus-private mount labeling is meaningful. Review the container engine's platform guidance and the host's policy before changing labels on an existing directory.

Together, namespace membership, filesystem mode/ACL checks, capabilities, seccomp, and mandatory policies form several enforcement dimensions. Their kernel hooks are not a single universal linear pipeline; an operation can encounter checks at different points. The security diagram is a conceptual set of constraints, not a guaranteed call order. Effective access is the outcome of all applicable checks and the resources deliberately exposed.

## 6.26 · Devices, procfs, sysfs, GPUs, and privileged mode

A device node is an interface to kernel functionality, not an ordinary file whose filename alone defines its authority. Device access involves the node, credentials, device policy, driver behavior, and potentially broader hardware capabilities. On cgroup v2, device access filtering uses a different mechanism from a classic v1 devices-controller file interface; OCI configuration abstracts some of this detail.

Giving a container a GPU typically exposes selected devices and supporting userspace libraries through an integration mechanism. The workload still reaches a shared host kernel driver. GPU memory isolation, scheduling, firmware, and partitioning are device-specific; a generic container memory limit is not automatically a GPU-memory quota.

Similarly, mounting `/dev`, exposing host `/proc` or `/sys`, or sharing host namespaces can enlarge the set of reachable resources. A container requiring hardware access deserves a resource-specific design: which device, which operations, which user, and which isolation guarantees does that driver actually support?

Privileged mode broadly expands authority and device access while relaxing important restrictions. It should not be interpreted as “the same isolation, with one missing permission fixed.” Combined with host mounts or management sockets it can defeat much of the intended separation. The precise effects depend on platform and engine implementation.

**Boundary distinction:** a VM's device passthrough may rely on an IOMMU for DMA restrictions, as discussed in Chapter 5. An ordinary process container does not automatically acquire that separate VM-style hardware-assignment boundary. Do not transfer a passthrough security claim to a container simply because both workloads can see a device name.

## 6.27 · Rootful, remapped, and rootless architectures

Rootless Docker changes the authority of the daemon as well as the workload. Both operate within an unprivileged user's environment using user namespaces and supporting mechanisms. Rootful Docker with `userns-remap` instead keeps a privileged daemon while mapping container identities. Running a non-root application under an otherwise rootful daemon is a third arrangement. See [rootless mode](https://docs.docker.com/engine/security/rootless/) and [userns-remap](https://docs.docker.com/engine/security/userns-remap/).

| Arrangement | Daemon authority | Application identity | Main consideration |
| --- | --- | --- | --- |
| Rootful, root application | Privileged host service | Typically UID 0 without automatic remapping | Broad management authority; workload relies on other restrictions |
| Rootful, non-root application | Privileged host service | Configured non-root identity | Reduces app authority, not daemon authority |
| Rootful with user remapping | Privileged host service | Mapped identities | Host-directory ownership and compatibility |
| Rootless daemon | Unprivileged host user with supporting namespaces | Mapped within that environment | Delegation, network/storage helpers, host-user assets |

Rootless networking may use helpers because an ordinary user cannot configure the host's privileged network environment like a rootful daemon. Resource limits depend on controller support and delegation, commonly involving cgroup v2 and systemd. Inspect effective behavior; an accepted-looking configuration is not enough evidence. Current limitations are documented in [rootless troubleshooting](https://docs.docker.com/engine/security/rootless/troubleshoot/).

The benefit is meaningful reduction of privileged-daemon exposure. The remaining trust is also meaningful: a compromised daemon can still endanger resources available to its host user, and all ordinary containers still reach the shared kernel. Rootless does not mean secret data mounted from the user's home becomes unreadable to the application that was given it.

## 6.28 · Docker Desktop and containers inside VMs

{{CT_DESKTOP}}

On macOS, Linux containers need a Linux execution environment rather than the macOS kernel. On Windows, Linux-container configurations commonly use a WSL 2 or other Linux VM/backend arrangement. The [Docker WSL backend documentation](https://docs.docker.com/desktop/features/wsl/) describes that integration; available backend choices vary with platform and release.

There are now two boundaries. The outer VM/backend supplies Linux execution and its virtual hardware. Inside it, namespaces, cgroups, and policies separate container processes sharing that Linux kernel. A VM's total CPU/memory allocation and each container's limits apply at different layers.

A desktop source directory may be shared into the backend before becoming a container bind mount. A browser connection may cross a desktop forwarder before reaching the Engine's network path. A named volume may live in backend-managed storage rather than as an obvious host directory beside the project.

**Performance example:** repeated metadata lookups in a large bind-mounted source tree can be dominated by file-sharing behavior. Moving a database's hot data to suitable backend-native storage may change performance without changing the database image. Measure the real path rather than assigning all delay to “containers.”

**Failure example:** deleting a container need not delete its named volume; deleting the backend disk can lose both. A host-side `ps` on macOS cannot inspect Linux container namespace IDs as though those Linux processes ran directly under Darwin. Host inspection commands in this chapter therefore mean the Linux execution host, not necessarily the physical desktop.

## 6.29 · Application containers, system containers, and Pods

An application container commonly keeps one service's lifecycle clear: the main process starts, receives signals, exits, and produces observable output. It can still create workers, threads, and helper processes. “One concern per container” is a design guideline, not a kernel limit of one process.

A system-container workflow can run an init system and multiple OS services within the shared-kernel model. LXC exposes Linux containment features for system or application containers; its familiar OS-like environment does not give each instance a separate guest kernel. See the [LXC introduction](https://linuxcontainers.org/lxc/introduction/).

A Kubernetes Pod groups related containers into a jointly managed environment. Containers in a Pod share networking, including localhost and port space; they can share declared volumes. Process-namespace sharing is a separate configurable choice rather than an automatic consequence of sharing networking. See [Kubernetes Pods](https://kubernetes.io/docs/concepts/workloads/pods/).

**Example:** an application and local proxy inside one Pod may communicate through localhost. Two ordinary Compose services on one bridge normally use service names instead, because merely sharing a Docker network does not merge their network namespaces. Applying the Pod mental model to Compose can therefore produce a stubborn connection failure.

A pod sandbox can retain shared namespace resources across application-container lifecycle events. Kubernetes uses runtime interfaces such as CRI and networking integration such as CNI in its node architecture; these are not simply renamed Docker Compose components. The lesson is architectural: resource sharing belongs to a chosen group, and the group's management boundary need not equal the individual container name.

## 6.30 · gVisor, Kata, and Windows: different execution paths

**gVisor:** provides a sandbox with a userspace kernel implementation that handles the application's OS interface and mediates interaction with the host. This reduces direct exposure of the host kernel to the application's full syscall interface. Its execution platform and supporting processes are implementation details with compatibility and performance consequences. It is neither an ordinary runc container nor simply a full general-purpose guest OS VM. See [gVisor architecture](https://gvisor.dev/docs/architecture_guide/intro/).

**Kata Containers:** integrates container workflows with a VM-backed sandbox. A guest kernel, virtual-machine monitor, host-side runtime integration, and guest agent cooperate to run workloads. The hardware virtualization boundary changes the trust model, while sharing, devices, and management remain explicit concerns. The isolation unit can be a pod/sandbox rather than each process. See [Kata architecture](https://github.com/kata-containers/kata-containers/blob/main/docs/design/architecture/README.md).

**Windows containers:** process isolation shares the Windows host kernel using Windows-specific mechanisms. Hyper-V isolation uses an optimized VM arrangement with its own kernel boundary. Linux namespace/cgroup explanations should not be projected directly onto Windows internals. Image and host compatibility still matter. See [Microsoft isolation modes](https://learn.microsoft.com/en-us/virtualization/windowscontainers/manage-containers/hyperv-container).

These approaches trade compatibility, overhead, density, management complexity, and exposure differently. A workload with unusual syscalls or devices may need special validation under a sandbox. A stronger boundary can be valuable for less-trusted workloads, but no product label eliminates the need to examine exposed mounts, network access, secrets, and host control paths.

The family diagram at the beginning intentionally separates interface compatibility from execution mechanics. An OCI-compatible workflow is a packaging/runtime integration promise, not proof that every implementation exposes exactly the same kernel to the application.

## 6.31 · Runtime lifecycle, signals, logs, and checkpointing

A container's configured main process anchors its ordinary lifecycle. Starting launches that process; an exec operation launches an additional process in the existing environment. Pause suspends execution through supported runtime mechanisms; it does not create a backup. Stop requests termination, waits according to configuration, and can forcibly kill remaining execution if it does not exit in time.

Signal behavior depends on the executable and process tree. A shell wrapper that fails to forward signals can delay shutdown. An exec-form entrypoint or a wrapper that uses `exec` appropriately helps the intended service receive lifecycle signals. An init helper solves selected process-management problems; application cleanup still belongs to the application.

Logs are another I/O path. Standard output and error are connected to runtime/logging facilities, whose drivers and retention settings affect storage and access. A program writing only to an internal file will not automatically expose that file through `docker logs`. Log growth can exhaust storage independently of the application volume policy.

Health status, process state, and readiness are different observations. A running process can be unhealthy, and a standalone Engine healthcheck does not itself become a general replacement controller. Restart policies respond to their defined lifecycle conditions, not every application-level failure.

Checkpoint/restore mechanisms can capture selected process state under compatible conditions, but they do not automatically rewind external databases, sockets, credentials, or remote queues. A filesystem export is also not a capture of every mounted volume and external dependency. Recovery needs an application-consistent design, not just a successful runtime state transition.

## 6.32 · Threat model: what remains shared or reachable?

| Question | Ordinary container answer | Extra design needed when it matters |
| --- | --- | --- |
| Does each container have a kernel? | No; conventional Linux containers share one | A suitable VM or sandbox boundary |
| Can the host administrator inspect it? | Normally yes, given sufficient host authority | A specifically designed confidential-computing environment |
| Are image and volume bytes encrypted? | Not by the isolation abstraction alone | Storage encryption, key management, transport protection |
| Is the network private from all peers? | Only as configured by topology and policy | Segmentation, authentication, TLS, egress controls |
| Are CPU and memory reserved? | Only under the effective configured policy | Limits, reservations where supported, capacity management |
| Can shared mounts change host data? | Yes, if the granted access allows it | Minimal mount scope and appropriate read-only/permission policy |
| Can kernel bugs cross the boundary? | Shared-kernel vulnerabilities can threaten it | Maintenance, reduced attack surface, stronger isolation where needed |
| Do caches and hardware become private? | No | Workload placement and hardware-specific mitigations |

Isolation should be judged against a stated attacker and resource. Protecting one trusted developer project from accidental dependency conflicts is different from executing arbitrary hostile code for multiple tenants. The same flags need not satisfy both requirements.

For Journey, list the intended crossings: HTTP ingress, database egress, application configuration, persistent data, and logs. Everything added beyond that list should have a reason. A Docker socket, broad host mount, or host PID namespace can introduce powerful authority unrelated to serving requests.

A capability reduction cannot compensate for deliberately exposing a powerful management API. A CPU limit cannot prevent an authorized read of a secret file. A private PID namespace cannot authenticate a database client. The architecture becomes understandable when each security claim names the mechanism that actually enforces it.

## 6.33 · Six inspection labs: observe the architecture

These exercises target a compatible Linux-container Docker Engine and a POSIX shell. Desktop can run the container commands, but native-host namespace inspection requires the actual Linux execution host. Images may need network access to pull. The examples use `alpine:3.22` for small diagnostic tools; the tag is illustrative and mutable, so record an approved digest for repeatable use. The exercises below have not been executed against a live Engine during authoring.

**Lab A — identify the execution target and kernel.** These commands inspect configuration and launch one temporary diagnostic process:

```sh
docker context show
docker version
docker info
docker run --rm alpine:3.22 sh -c 'uname -srm; cat /etc/os-release; id'
```

Compare the kernel release with the image's userspace distribution. On Desktop, compare with the backend's Linux identity rather than expecting it to match macOS. `docker info` also reveals storage, cgroup, runtime, and security information. Read it as evidence about this daemon, not every Docker installation.

**Lab B — compare namespace references and user mappings.** Start two uniquely named short-lived diagnostic containers in the same shell. If setup reports an error, stop and inspect it before continuing.

```sh
CT_LAB_PREFIX="ct6-$(date +%s)-$$"
CT_LAB_A="$CT_LAB_PREFIX-a"
CT_LAB_B="$CT_LAB_PREFIX-b"
docker run -d --name "$CT_LAB_A" --network none alpine:3.22 sleep 900
docker run -d --name "$CT_LAB_B" --network none alpine:3.22 sleep 900
for CT_LAB_NAME in "$CT_LAB_A" "$CT_LAB_B"; do
  docker exec "$CT_LAB_NAME" sh -c '
    echo "Namespace references:"; ls -l /proc/self/ns
    echo "UID mapping:"; cat /proc/self/uid_map
    echo "GID mapping:"; cat /proc/self/gid_map
    echo "Processes:"; ps
  '
done
```

Compare bracketed namespace identifiers within this one kernel. Different PID, mount, and network identities indicate different namespace instances. User or time identities may match depending on configuration. Matching IDs indicate sharing of that namespace, not unrestricted access to everything. The extra shell launched by `docker exec` is another process in the existing environment.

On the native Linux execution host, an optional read-only comparison is:

```sh
CT_LAB_PID=$(docker inspect --format '{{.State.Pid}}' "$CT_LAB_A")
ls -l "/proc/$CT_LAB_PID/ns"
```

Host permissions can restrict access. Do not run this against a macOS `/proc`, a different remote machine, or an unrelated WSL environment and conclude Docker's reported PID is wrong.

**Lab C — distinguish a read-only root from writable tmpfs.** This creates no persistent application data:

```sh
docker run --rm --network none --read-only \
  --tmpfs /tmp:rw,nosuid,nodev,size=16m \
  --user 10001:10001 --cap-drop ALL \
  --security-opt no-new-privileges=true \
  alpine:3.22 sh -c '
    if touch /etc/ct6-probe; then
      echo "Unexpected root-filesystem write"
    else
      echo "Root write denied; inspect the reported reason"
    fi
    printf "%s\n" "Temporary data" > /tmp/ct6-probe
    cat /tmp/ct6-probe
  '
```

The root write can fail because of both mount policy and ordinary file permissions, so this alone does not isolate the cause. Inspect the mount flags or repeat the same disposable command with UID 0 while retaining the read-only root and other restrictions to distinguish them. The tmpfs file succeeds because that path has a separate writable mount and suitable permissions. Removing the container discards it.

**Lab D — observe configured resource and security state.** This inspects a bounded workload without stress-testing the host:

```sh
CT_LAB_LIMIT="$CT_LAB_PREFIX-limits"
docker run -d --name "$CT_LAB_LIMIT" --network none \
  --memory 64m --cpus 0.5 --pids-limit 32 \
  --cap-drop ALL --security-opt no-new-privileges=true \
  alpine:3.22 sleep 900
docker inspect --format \
  'memory={{.HostConfig.Memory}} nanoCPUs={{.HostConfig.NanoCpus}} pids={{.HostConfig.PidsLimit}}' \
  "$CT_LAB_LIMIT"
docker exec "$CT_LAB_LIMIT" sh -c '
  cat /proc/self/cgroup
  grep -E "^(Cap|NoNewPrivs|Seccomp)" /proc/self/status
  for f in cpu.max memory.max pids.max; do
    if [ -r "/sys/fs/cgroup/$f" ]; then
      echo "$f:"; cat "/sys/fs/cgroup/$f"
    fi
  done
'
```

The direct controller files assume a compatible cgroup v2 view. If absent, inspect host version/delegation and mount layout instead of treating absence as proof of no limits. A seccomp status value shows mode, not the full policy contents. Configuration output and effective kernel state are complementary evidence.

**Lab E — trace DNS, internal traffic, and host publishing.** Use one dedicated network and a short-lived BusyBox HTTP server. Port 18080 must be available locally; use another host port if necessary.

```sh
CT_LAB_NET="$CT_LAB_PREFIX-net"
CT_LAB_WEB="$CT_LAB_PREFIX-web"
docker network create "$CT_LAB_NET"
docker run -d --name "$CT_LAB_WEB" \
  --network "$CT_LAB_NET" --network-alias journey \
  -p 127.0.0.1:18080:8080 alpine:3.22 sh -c \
  'mkdir -p /www; printf "%s\n" "Hello from Journey" > /www/index.html; exec httpd -f -p 8080 -h /www'
docker run --rm --network "$CT_LAB_NET" alpine:3.22 \
  wget -qO- http://journey:8080
curl --max-time 3 http://127.0.0.1:18080
docker network inspect "$CT_LAB_NET"
```

The first request targets the container endpoint through service-name resolution; the second targets the published host endpoint. Retry after a brief startup interval if the server is not ready yet. If the CLI targets a remote daemon, run the curl on that daemon's host or through an explicitly configured tunnel: your laptop's localhost is different.

**Lab F — show volume persistence across replacement.** This uses a new dedicated volume, never an existing database volume:

```sh
CT_LAB_VOLUME="$CT_LAB_PREFIX-data"
docker volume create "$CT_LAB_VOLUME"
docker run --rm --network none \
  --mount "type=volume,src=$CT_LAB_VOLUME,dst=/data" \
  alpine:3.22 sh -c 'printf "%s\n" "Survives the writer container" > /data/probe'
docker run --rm --network none \
  --mount "type=volume,src=$CT_LAB_VOLUME,dst=/data,readonly" \
  alpine:3.22 cat /data/probe
```

The writer container disappears; the volume retains the file; the reader sees the same data through a read-only mount. That proves independent lifecycle, not redundancy or backup. Cleanup below deliberately deletes only the named lab containers and the newly created lab network/volume. Run it in the same shell after checking the names; it removes the lab's disposable volume data.

```sh
docker rm -f "$CT_LAB_A" "$CT_LAB_B" "$CT_LAB_LIMIT" "$CT_LAB_WEB"
docker network rm "$CT_LAB_NET"
docker volume rm "$CT_LAB_VOLUME"
```

The [Docker run reference](https://docs.docker.com/reference/cli/docker/container/run/) documents the options. None of these examples requires privileged mode, a daemon-socket mount inside a container, or deliberate resource exhaustion.

## 6.34 · Diagnose by following the failed boundary

| Symptom | Plausible mechanism | Evidence to gather before changing policy |
| --- | --- | --- |
| Cannot connect through published port | Wrong daemon, bind address, listener, forwarder, or firewall | Context, port mapping, application listener, logs, route |
| `localhost` cannot find another service | Different network namespace | Network attachments, intended hostname, actual endpoint |
| Bind mount says permission denied | UID mapping, mode/ACL, read-only mount, or mandatory policy | Numeric IDs/maps, mount flags, host permissions, policy denials |
| Command exists but cannot execute | Wrong architecture, missing loader/interpreter, permission/policy | Image platform, executable format, interpreter path, launch error |
| Container exits with 137 | SIGKILL path, potentially OOM or stop timeout | OOM state/events, stop history, host pressure, process behavior |
| Thread creation fails | pids limit, memory pressure, or another process limit | Task counts, effective limits, controller events, app error |
| High latency despite low average CPU | Quota throttling, I/O latency, lock contention, backend sharing | Per-interval throttling, traces, storage path, application metrics |
| File disappears after replacement | Written only into container writable root | Mount destination, volume existence, container lifecycle |
| `ps` sees unexpected processes | Shared PID namespace or incorrect procfs assumptions | Namespace references and mount configuration |
| Security flag seems ineffective | Unsupported/delegated feature, different target, wrong assumption | Runtime version, security options, effective kernel state |

Use observations to separate configuration, mechanism, and symptom. A denied operation may be correct enforcement. A successful operation may use an intentionally shared resource rather than proving isolation failed. Start with the actual process, mount, network, and daemon identities, then move outward to shared infrastructure.

Avoid changing several controls simultaneously while debugging. If dropping security policy, changing ownership, and switching to host networking all happen at once, success no longer reveals which condition caused the failure. A narrow experiment makes both the explanation and the final configuration more defensible.

## 6.35 · Design decisions and expert reasoning exercises

Containers are valuable when the main problem is packaging userspace, repeating an execution environment, and managing service lifecycle with efficient resource sharing. They are less sufficient when the requirement is an independent kernel, arbitrary kernel-module experimentation, strong separation from a hostile host, or hardware behavior beyond supported device integration.

For a trusted web application, a useful starting design is a non-root process, minimal mounts, explicit network attachments, deliberate published endpoints, realistic resource limits, and effective default security policies. Add mechanisms based on actual application needs. For less-trusted multi-tenant workloads, evaluate a stronger sandbox or VM boundary and the management controls around it. Neither choice removes the need for application authentication and data recovery.

**Exercise 1: two containers share a volume but have different mount namespace IDs. Is that contradictory?** No. The topology is separate while one mounted resource is intentionally common. The mount namespace describes the view, not exclusive ownership of every object in that view.

**Exercise 2: both containers report UID 0. Are their host identities equal?** Not enough information. Inspect mappings and credentials. Even equal host UIDs do not establish equal capabilities, namespace ownership, mandatory policy, or mount access.

**Exercise 3: a container has 0.5 CPU configured but reports many processors. Is the limit necessarily broken?** No. CPU visibility/affinity and time quota are different properties. Inspect effective quota and throttling rather than using processor count as the only evidence.

**Exercise 4: a private network namespace reaches the host database. Is it a breakout?** Not necessarily. Routing and policy may permit that endpoint. Decide whether that connection belongs in the intended access contract, then restrict the specific route or authorization if needed.

**Exercise 5: a read-only root container modifies host data. How?** A separate writable mount, a network service, a passed descriptor, or an exposed management interface can provide a write path. Read-only root constrains one filesystem mount, not every possible side effect.

**Exercise 6: removing runc from a process listing did not stop the service. Why?** The launcher can finish after establishing the process. Kernel enforcement and runtime supervision remain. The service is not a program continuously interpreted by runc.

**Exercise 7: the same image behaves differently on two hosts. What can differ?** Kernel features, architecture selection, runtime policy, UID maps, mounts, resource limits, networking, environment, secrets, and external services. An image is one input to an environment, not the whole environment.

**Exercise 8: a sandbox accepts OCI configuration. Must it share the host kernel directly?** No. An interface can be implemented with ordinary processes, a userspace-kernel sandbox, or a VM-backed arrangement. Identify the real syscall and resource path before making an isolation claim.

## 6.36 · Reference map, glossary, and scope

| Term | Meaning here |
| --- | --- |
| Execution host | The machine/kernel environment actually running container processes |
| OCI image | Portable filesystem content and execution-default metadata |
| OCI runtime configuration | Inputs describing the environment in which a process should execute |
| Namespace | Selected kernel-resource view and naming context |
| Cgroup | Hierarchical resource-accounting/control membership |
| Capability | A specific class of privileged kernel authority |
| Seccomp | Syscall-level filtering/mediation facility |
| LSM | Kernel security-policy hook framework used by implementations such as AppArmor/SELinux |
| Snapshotter | Component preparing/managing filesystem snapshots for runtime use |
| veth | Paired virtual network endpoints |
| Rootless | Daemon/workload arrangement without normal host-root daemon authority |
| Sandbox boundary | The actual isolation unit, which can differ from an individual container name |

Primary documentation checked for this expansion on **16 November 2026**:

- Architecture and artifacts: [Docker overview](https://docs.docker.com/get-started/docker-overview/), [BuildKit/Buildx](https://docs.docker.com/build/concepts/overview/), [OCI image model](https://github.com/opencontainers/image-spec/blob/main/spec.md), [OCI Linux runtime configuration](https://github.com/opencontainers/runtime-spec/blob/main/config-linux.md), [containerd Runtime v2](https://github.com/containerd/containerd/blob/main/docs/runtime-v2.md).
- Kernel views: [namespaces](https://man7.org/linux/man-pages/man7/namespaces.7.html), [PID](https://man7.org/linux/man-pages/man7/pid_namespaces.7.html), [mounts](https://man7.org/linux/man-pages/man7/mount_namespaces.7.html), [network](https://man7.org/linux/man-pages/man7/network_namespaces.7.html), [users](https://man7.org/linux/man-pages/man7/user_namespaces.7.html), [IPC](https://man7.org/linux/man-pages/man7/ipc_namespaces.7.html), [time](https://man7.org/linux/man-pages/man7/time_namespaces.7.html), [cgroup namespaces](https://man7.org/linux/man-pages/man7/cgroup_namespaces.7.html).
- Resources and storage: [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html), [Docker resource flags](https://docs.docker.com/engine/containers/resource_constraints/), [OverlayFS](https://docs.kernel.org/filesystems/overlayfs.html), [image-store backends](https://docs.docker.com/engine/storage/containerd/), [bind mounts](https://docs.docker.com/engine/storage/bind-mounts/), [volumes](https://docs.docker.com/engine/storage/volumes/).
- Networking: [bridges](https://docs.docker.com/engine/network/drivers/bridge/), [port publishing](https://docs.docker.com/engine/network/port-publishing/), [firewalls](https://docs.docker.com/engine/network/packet-filtering-firewalls/).
- Authority: [capabilities](https://man7.org/linux/man-pages/man7/capabilities.7.html), [no-new-privileges](https://docs.kernel.org/userspace-api/no_new_privs.html), [seccomp](https://man7.org/linux/man-pages/man2/seccomp.2.html), [Docker seccomp](https://docs.docker.com/engine/security/seccomp/), [AppArmor](https://docs.docker.com/engine/security/apparmor/), [rootless](https://docs.docker.com/engine/security/rootless/), [user remapping](https://docs.docker.com/engine/security/userns-remap/).
- Other boundaries: [LXC](https://linuxcontainers.org/lxc/introduction/), [Pods](https://kubernetes.io/docs/concepts/workloads/pods/), [gVisor](https://gvisor.dev/docs/architecture_guide/intro/), [Kata](https://github.com/kata-containers/kata-containers/blob/main/docs/design/architecture/README.md), [Windows isolation](https://learn.microsoft.com/en-us/virtualization/windowscontainers/manage-containers/hyperv-container), [Desktop WSL backend](https://docs.docker.com/desktop/features/wsl/).

Diagrams explain responsibilities and common paths, not immutable implementation layouts. Exact defaults depend on Engine, kernel, runtime, platform, and configuration. The chapter covers the principal architecture families and components relevant to Docker; it is not an exhaustive catalog of all historical operating-system containment systems. The inspection labs are provided with assumptions and expected observations, and have not been validated against a live Engine during this expansion.
