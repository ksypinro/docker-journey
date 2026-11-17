Chapter 6 explained the Linux mechanisms that make process isolation possible. Chapter 7 explains **which Docker components configure those mechanisms, how they communicate, what state they own, and what happens when a request crosses a component boundary**. The distinction matters: knowing what a network namespace is does not explain why a published port fails, why an image exists on one builder but not one daemon, or why a container record survives after its process exits.

We follow Journey, our web application, through build, distribution, creation, execution, observation, and recovery. Native Linux with Docker Engine and a conventional OCI runtime is the reference architecture. Remote daemons, rootless mode, Desktop, alternate runtimes, and Windows arrangements are compared where their paths differ. Diagrams describe responsibilities and interfaces rather than promising one exact process layout for every release.

{{DK_OUTLINE}}

## 7.1 · Start with the architectural contract

Docker takes an application artifact and an execution request, prepares resources, starts processes under policy, and exposes lifecycle operations. That sentence contains several independent contracts. Artifact integrity, runtime isolation, application readiness, persistent data, and recovery are not the same guarantee.

For Journey, the artifact might supply Python, libraries, and `/app`. The execution request adds a command, user, database URL, network attachments, writable locations, and limits. The environment also depends on the execution host's kernel, storage, networking, and administrative policy. Reusing the image does not freeze all those other inputs.

A useful analysis identifies four things for every component: its **input**, its **owned state**, the **authority it exercises**, and the **evidence it returns**. A CLI exit status, registry digest, runtime process ID, and HTTP health result each prove something different. Treating them as interchangeable causes unreliable deployment automation.

**Example:** `docker create` succeeds, but `docker start` fails because the executable cannot run. The management record exists while the application never became ready. Retrying the entire workflow with a new name can create another record rather than solve executable compatibility. Good automation inspects the object it already created.

The chapter's objective is that you can draw an arrow for every consequential operation: who requested it, who performed it, which kernel or external service enforced it, and where to inspect the result. This is more durable knowledge than memorizing a collection of daemon process names.

## 7.2 · Overall architecture: three paths, not one pipeline

{{DK_MAP}}

**Build and distribution** move source and image content. Buildx selects a builder; BuildKit evaluates a build graph; an exporter writes the result into an image store, a registry, or another destination. A registry distributes content. None of this alone creates a serving application.

**Management and lifecycle** carry requests. The CLI or another API client addresses an Engine. dockerd manages Docker objects and coordinates networking, storage, and lower-level runtime operations. containerd and its runtime integration arrange task execution and reporting.

**Application execution** happens after the environment is prepared. An ordinary Linux application executes CPU instructions and invokes the shared execution-host kernel. Network and storage paths carry its data. Its system calls do not ordinarily travel through the Docker Engine API.

These paths can overlap without being identical. Standard output can flow through runtime/logging facilities while an application request flows directly through configured kernel networking. A build worker can use container mechanisms without being the same daemon or container that later serves production requests.

If your browser can reach Journey but `docker ps` cannot connect, the application path may be alive while the management path is unavailable. If a build succeeds but `docker run` cannot find the image, the artifact output may have gone somewhere other than the run target. The diagram makes both outcomes unsurprising.

## 7.3 · Deployment layouts: locate the execution host

{{DK_LAYOUTS}}

| Layout | Where management and workloads live | Important consequence |
| --- | --- | --- |
| Native rootful Linux Engine | A privileged daemon manages Linux processes on that host | Daemon access carries powerful host authority |
| Remote Linux Engine | Client and execution host are different machines | Bind paths, volumes, and published ports belong to the remote host |
| Rootless Linux Engine | Daemon and workloads operate with an unprivileged host-user foundation | User mappings, helpers, and resource delegation affect behavior |
| Docker Desktop with Linux backend | Desktop integration fronts a Linux VM/backend | Container host means the backend; files and ports cross integration paths |
| Engine with another runtime | Management interface invokes a different runtime implementation | OCI compatibility does not guarantee identical kernel boundaries |
| Windows container environment | Windows-specific runtime and isolation facilities | Linux namespace/cgroup explanations are not a Windows implementation map |

A cloud VM running Linux Engine still uses the native-Linux container architecture inside the VM, with an additional outer boundary. A remote builder and remote runtime can be two separate hosts even when one laptop CLI controls both.

Do not confuse daemon placement with application identity. A non-root `USER` in a Dockerfile does not make the daemon rootless. Rootful user-namespace remapping does not remove the privileged daemon. A Desktop process on macOS does not make Linux system calls execute in the Darwin kernel.

**Practical habit:** name the client machine, builder, runtime daemon, execution kernel, and registry before investigating an incident. Many apparently mysterious inconsistencies are observations taken from different machines or stores. Architecture begins with location and authority, not a command spelling.

## 7.4 · Complete component and responsibility map

| Component | Inputs and owned state | Main responsibility | Not its promise |
| --- | --- | --- | --- |
| CLI | Arguments, environment, client config, context | Translate user intent into requests | Local execution of every requested workload |
| Context and transport | Endpoint and connection settings | Select and reach a daemon | Automatic least-privilege authorization |
| Engine API | Versioned requests and responses | Expose Docker object operations | Application success merely because HTTP succeeds |
| dockerd | Docker configuration and object metadata | Coordinate lifecycle, networks, storage, policy, logs | A separate kernel for each ordinary container |
| Compose | Resolved service model and project identity | Coordinate related Engine/build operations | Continuous cluster-wide scheduling by default |
| Buildx | Builder selection, build options, outputs | Client-side build orchestration | Automatic loading of every result into every Engine |
| BuildKit | Build graph, worker state, cache records | Execute build operations and export artifacts | Trust in unreviewed build instructions |
| Registry | Manifests, blobs, references, access policy | Store and distribute image artifacts | A live runtime or database backup |
| Image/content store | Content, references, metadata | Track and retrieve image material | A running process or ready service |
| Snapshotter/storage driver | Snapshot relationships and mountable views | Prepare root filesystem storage | Persistent application consistency |
| containerd | Container/task metadata, runtime services, plugins | Manage lower-level execution services | Docker's entire user-facing network/volume model |
| Runtime shim | Task supervision interface, process I/O and exits | Connect workload lifecycle to runtime services | Unlimited availability during infrastructure failure |
| OCI runtime | Bundle/configuration, rootfs, process settings | Establish the process execution environment | Per-syscall interpretation for a conventional runc workload |
| Network driver and IPAM | Network topology, address allocation, endpoints | Build permitted connectivity | Application authentication or encryption by default |
| Volume driver | Volume identity, options, backing storage | Provide requested data mounts | Backup, replication, or safe concurrent database access automatically |
| Kernel and security policy | Process context, mounts, namespaces, cgroups, permissions | Enforce runtime views, access, and limits | Immunity from configuration errors or kernel vulnerabilities |

The same word can mean different objects at different layers. An Engine container is not exactly a containerd container record, a running task, an OCI runtime state object, or a kernel process. They are connected representations with different lifetimes. The next sections examine these distinctions instead of hiding them behind one box labeled “Docker.”

## 7.5 · CLI, client configuration, and context resolution

The Docker CLI parses commands, handles client-side options, selects an endpoint, and uses APIs. Compose and Buildx commonly appear as CLI plugins, but their work and backend choices differ. Installing a client executable does not install or start the daemon it needs.

A context records connection information for a Docker endpoint. Explicit context flags, environment variables, and saved selection influence routing. `DOCKER_CONTEXT` can override the context selected through `docker context use` and the `DOCKER_HOST` setting; avoid combining competing endpoint selectors when a clear explicit choice is possible. The [CLI reference](https://docs.docker.com/reference/cli/docker/) documents precedence and environment settings, and the [context guide](https://docs.docker.com/engine/manage-resources/contexts/) explains context objects.

```sh
docker context ls
docker context show
docker context inspect
docker version
```

The client and server versions are separate. A working client help command proves the binary runs; it does not prove the server is reachable. Context inspection describes the configured endpoint; a server request supplies evidence about the actual target.

Client configuration may include registry authentication settings or credential-helper references. Registry authentication is different from daemon access. Being logged in to a registry does not grant permission to another user's Docker socket, and daemon socket access does not imply permission to pull every private image.

**Remote-path example:** `--mount type=bind,src=/srv/journey,dst=/app` refers to `/srv/journey` on the daemon's execution host, subject to platform integration. In contrast, a local build context can be transferred to a remote builder. The path looks similar in a command line, but the data movement contract is different.

## 7.6 · Transport and Engine API: how a request arrives

{{DK_API}}

The Engine API is an HTTP-based interface with versioned operations. Local Linux clients often reach it through a Unix-domain socket rather than a TCP listener. Supported remote arrangements include SSH-mediated access or appropriately authenticated TLS. Windows and Desktop can expose other local transports/proxies. See the [Engine API](https://docs.docker.com/reference/api/engine/) and [daemon socket protection](https://docs.docker.com/engine/security/protect-access/).

Conceptually, an operation addresses resources such as containers, images, networks, or volumes. Some requests return ordinary JSON; others stream progress, events, or attached I/O. A connection that supports listing objects is not necessarily exercising the same behavior as a long-running output stream.

API negotiation lets compatible clients and servers choose a supported API version. Pinning an API version can disable negotiation and constrain available fields or features. A client/server version mismatch must be diagnosed from their supported API ranges rather than their marketing version numbers alone.

Authentication answers who connected. Authorization answers which operations that identity may perform. Transport encryption protects bytes in transit. These are distinct controls. A TLS client certificate trusted by a powerful daemon can be a highly privileged credential; encrypting the transport does not narrow the operations it permits.

**Failure interpretation:** connection refused points toward endpoint/listener availability; a TLS error concerns trust or identity; an API rejection can concern version or validation; a successful create response can still precede a later start failure. Do not collapse every layer into “Docker permissions.” Never expose an unauthenticated management listener merely to avoid a client setup problem.

## 7.7 · dockerd: object management, coordination, and partial failure

dockerd manages the Docker-facing lifecycle of containers, networks, volumes, and associated configuration. It receives validated requests, determines applicable settings, coordinates dependencies, and exposes resulting state. Its own configuration can come from supported configuration files and startup flags, with conflicts affecting startup. See [daemon configuration](https://docs.docker.com/engine/daemon/).

An Engine container record includes configuration and identity even when no application process is running. Creating the record, preparing all resources, launching the task, and passing application readiness are different milestones. Some resource work occurs during creation, some during start, and details vary by backend.

Think of startup as coordinated work with failure handling, not as one atomic transaction across the filesystem, network stack, runtime, registry, and application. If an endpoint cannot be attached or a mount fails, the Engine reports the failure and attempts appropriate cleanup. Operators should still inspect actual remaining objects rather than assuming nothing was created.

**Example:** a named container exists in a stopped/created state after a failed start. Issuing another `docker run` with the same name can fail on name conflict before reaching the original problem. `inspect`, relevant logs, and a deliberate retry of the existing object give clearer evidence than randomly changing names.

Not every external dependency is continuously reconciled by a standalone daemon. It cannot ensure that an arbitrary database schema, cloud firewall, remote secret, and application configuration remain mutually compatible. Higher-level controllers and application operations own those contracts. The Engine supplies mechanisms and object state, not an automatic deployment proof.

## 7.8 · Image identity: tags, indexes, manifests, config, and layers

An image reference identifies content through several layers of indirection. A tag can point to an image manifest or an index containing platform-specific manifests. A manifest references configuration and layer descriptors. Configuration contains metadata such as execution defaults and root filesystem diff IDs. See the [OCI manifest](https://github.com/opencontainers/image-spec/blob/main/manifest.md) and [image configuration](https://github.com/opencontainers/image-spec/blob/main/config.md) specifications.

| Identifier | What it identifies | Why confusing it causes trouble |
| --- | --- | --- |
| Tag | A named, changeable reference | Reusing a tag need not retrieve the same bytes |
| Index digest | A content-addressed multi-platform descriptor set | It is not necessarily the selected platform manifest digest |
| Manifest digest | A particular manifest's content | It differs from the image configuration digest |
| Config digest / conventional image ID | Image configuration content | It is not universally the repository pull digest |
| Layer blob digest | Distributed layer bytes | Compression changes can change this digest |
| Diff ID | Uncompressed layer changeset content | It is not the same measurement as a compressed blob digest |
| Container ID | One management/runtime instance | Multiple instances can use one image |

A digest validates the addressed bytes; it does not prove the publisher is trusted or the software is suitable. A name identifies a repository; credentials determine permitted access; policy determines whether that artifact should execute.

For Journey, pinning the approved image content improves repeatability, but the selected architecture, runtime overrides, kernel features, mounted data, and external database still matter. Record which digest was approved and which platform artifact actually ran, especially when comparing an ARM laptop to an AMD64 server.

## 7.9 · Pull path: resolution, retrieval, verification, and unpacking

{{DK_PULL}}

A pull workflow resolves the reference, obtains relevant manifest/configuration data, retrieves missing content, verifies descriptors, and makes the image usable in the selected local store. Already available content can be reused. A platform selection may choose one manifest from an index; unsupported platform content is not made executable by downloading it.

Registry communication involves request handling, authentication/authorization, and blob/manifest access. Downloading content and unpacking it into runtime-oriented filesystem storage are separate stages. Network speed can be excellent while unpacking is slow because of compression, metadata operations, or insufficient storage. Lazy-loading snapshotters can change when portions of filesystem data are fetched; the diagram illustrates a conventional eager path.

One important boundary: a raw container-create API request is not a general promise to pull any missing image automatically. A high-level client workflow such as `docker run` can orchestrate a pull according to its policy and then create/start the container. SDK callers must implement the appropriate sequence rather than assuming every server endpoint reproduces all CLI conveniences.

**Diagnosis example:** “image downloaded” followed by “no space left” can mean compressed content arrived but unpacking or snapshot preparation failed. “No matching manifest” points to reference/platform selection rather than application startup. A registry authorization error is separate from access to the Engine socket.

The [OCI distribution specification](https://github.com/opencontainers/distribution-spec/blob/main/spec.md) describes manifest/blob transfer. It does not turn an image into a running process; the next component prepares the filesystem and runtime inputs.

## 7.10 · Content stores, snapshotters, and filesystem state

{{DK_STORAGE}}

A content store retains addressed data such as manifests, configuration, and layer blobs. Image metadata associates names and references with that content. A snapshotter prepares filesystem snapshots and mount descriptions suitable for execution. These responsibilities can cooperate without being one identical storage object. The [containerd content-flow guide](https://github.com/containerd/containerd/blob/main/docs/content-flow.md) describes their relationships.

For a common OverlayFS-backed arrangement, unpacked lower content supplies immutable files, while a container gets a writable upper snapshot. A merged mount presents the combined view. Copy-up and deletion markers preserve the lower content while recording per-instance changes. Other snapshotters and platform backends can implement different storage mechanisms.

Docker Engine can use the containerd image store or a legacy graph-driver arrangement. Fresh Engine 29.0+ installations default to the containerd image store according to the [current storage documentation](https://docs.docker.com/engine/storage/containerd/); upgrades can retain older storage configuration. Never assume one on-disk directory layout from an online diagram.

Storage retention also involves references and garbage collection. A blob needed by an image or active operation should not be removed merely because one container was deleted. Conversely, old cache or image references can retain substantial disk usage. Do not manually delete daemon-managed directories to “fix” accounting; use supported inspection and lifecycle operations after understanding references.

**Capacity example:** compressed layer blobs, unpacked snapshots, writable container data, build cache, logs, and volumes can all occupy storage. Removing one stopped container addresses only part of that graph. A disk-full event needs a storage-category diagnosis, not a generic assumption that every byte belongs to container writable layers.

## 7.11 · containerd services and the container-versus-task distinction

containerd provides lower-level runtime services with a plugin-oriented architecture. Its components can manage content, image metadata, snapshots, runtime tasks, events, and related state. Which services the Docker installation uses depends on its configured image store and runtime path. See [containerd plugins](https://github.com/containerd/containerd/blob/main/docs/PLUGINS.md).

A containerd **container** is a metadata object describing an execution configuration and associated resources. A **task** represents active execution through a runtime integration. The distinction allows metadata to exist without a currently running process. An Engine container record adds another management layer above these objects; do not expect every identifier or state transition to be identical across APIs.

containerd also uses **namespaces** to organize API metadata. These are administrative partitions, not Linux PID, network, mount, or user namespaces. They must not be treated as a security boundary between hostile tenants with access to the same privileged service. See [containerd namespaces](https://github.com/containerd/containerd/blob/main/docs/namespaces.md).

**Operational implication:** querying a lower-level tool against a different containerd socket or metadata namespace can show an apparently empty system while Docker reports running containers. That observation does not prove Docker invented them. First verify endpoint, namespace, and ownership.

Likewise, mutating objects behind the Engine's back can desynchronize its expectations. Lower-level tools are useful for expert diagnosis, but supported Engine operations should normally manage Engine-owned workloads. The architecture teaches which layer knows what, not an invitation to bypass its lifecycle bookkeeping.

## 7.12 · Runtime shims: supervision without a permanent launcher

{{DK_RUNTIME}}

A runtime shim exposes a task interface between containerd and a runtime-managed workload. It participates in creation, start/exec operations, process status, exit reporting, and I/O handling. The integration permits a low-level launcher to finish without making the application's lifetime depend on that launcher's process remaining alive. The [Runtime v2 design](https://github.com/containerd/containerd/blob/main/docs/runtime-v2.md) documents this interface.

With a conventional runc-based integration, a shim invokes the low-level runtime as needed. The application continues under kernel enforcement after setup. A shim may also integrate a VM or another sandbox runtime. Runtime grouping can vary; a universal “exactly one shim per process” diagram would be misleading.

The shim's authority is significant because it operates on workload processes and their streams. Its socket/API and inherited resources belong in the trusted runtime infrastructure. It is not merely a cosmetic process whose health never matters.

**What survives what?** A short-lived CLI can exit while the container keeps running. A completed launcher can disappear while the task runs. Survival across daemon outage, runtime-service restart, shim failure, or host reboot is more conditional and depends on configuration and failure mode. Decoupled lifetimes improve supervision design; they do not guarantee uninterrupted service after every control component fails.

Inspect the symptom at the correct layer. Missing application output, a stale task state, a refused Engine connection, and a dead workload can have different owners. The supervision path reports lifecycle evidence; a separate HTTP probe reports whether Journey can still serve requests.

## 7.13 · OCI runtime and runc: constructing execution

The OCI runtime specification describes lifecycle operations and an execution configuration. A bundle conventionally includes `config.json` and a root filesystem. On Linux, configuration can describe the process, mounts, namespaces, resources, devices, and security settings. This bundle is distinct from an OCI image manifest or a Dockerfile. See [OCI runtime lifecycle](https://github.com/opencontainers/runtime-spec/blob/main/runtime.md) and [Linux runtime configuration](https://github.com/opencontainers/runtime-spec/blob/main/config-linux.md).

A conventional runtime establishes the configured environment through kernel interfaces. That work includes creating or joining namespaces, preparing mounts and a root directory, arranging cgroup membership, setting credentials and capabilities, applying security restrictions, and eventually executing the requested program. Actual ordering and helper processes are implementation details with security consequences.

The runtime must also control inherited file descriptors, synchronization during setup, and access to host-side resources. A process should not execute arbitrary application code while partially constrained and still holding unintended setup authority. This is why a handful of shell commands using `unshare` and `chroot` is not equivalent to a reviewed production runtime.

After `execve()` of the application, ordinary system calls use the kernel directly. runc is not a userspace kernel that interprets them. An alternate OCI-compatible runtime can implement a different architecture; compatibility at the interface does not erase differences beneath it.

**Naming trap:** OCI `create`/`start` and Docker `create`/`start` occur at different abstraction layers. OCI created state can involve a prepared runtime process before the user program starts. Docker's created state is not evidence that the OCI runtime has already established an equivalent process. Inspect the actual lifecycle layer before drawing conclusions from identical verbs.

## 7.14 · Isolation ownership: configuration versus enforcement

{{DK_ISOLATION}}

| Property | Requested through | Setup/coordinating components | Runtime enforcement |
| --- | --- | --- | --- |
| Process visibility | PID namespace settings | Engine/runtime configuration | Kernel PID namespace and process-access checks |
| Filesystem view | Rootfs and mounts | Storage backend, Engine, OCI runtime | VFS, mount namespace, filesystem permissions/policy |
| Network identity/connectivity | Network attachment and mode | Engine network driver/IPAM, runtime namespace coordination | Kernel network stack or configured alternate backend |
| UID/GID interpretation | User/remapping/rootless settings | Daemon/user-namespace helpers and runtime | Kernel credentials and user-namespace mappings |
| CPU/memory/task budgets | Resource settings | Engine/runtime/cgroup manager | Enabled cgroup controllers and scheduler/memory machinery |
| Privileged operations | Capability/security settings | Runtime process setup | Kernel permission/capability checks |
| Syscall surface | Seccomp profile | Runtime/filter setup | Kernel seccomp mechanism |
| Mandatory restrictions | AppArmor/SELinux configuration | Host policy and runtime integration | Applicable Linux security module |
| Device access | Device requests and permissions | Runtime plus optional device integration | Device access rules, kernel drivers, hardware behavior |

The Engine orchestrates; the runtime establishes process context; the kernel and relevant backends enforce ongoing operations. This is a responsibility decomposition, not a claim that each row maps to exactly one function call.

A setting can be requested but unsupported, constrained by an ancestor, or incompatible with the platform. Check both desired configuration and effective state. An image's `USER` default says nothing by itself about daemon privileges; `EXPOSE` metadata does not construct forwarding rules; a cgroup namespace does not impose a memory cap.

Chapter 6 gives the mechanism-level details. Here the operational test is sharper: **which component translated this request into enforcement, and what evidence shows the translation happened?** Use container inspection for requested settings, kernel/runtime observations for effective state, and a bounded application test for the resulting behavior.

## 7.15 · Network control architecture: networks, endpoints, and IPAM

Docker's network model separates a network from the container's connection to it. A network driver implements a connectivity model. IP address management allocates addresses/subnets under the configured rules. An endpoint connects a workload to a network; a network sandbox represents its networking environment in common Linux implementations. These are conceptual responsibilities associated with Engine networking, not extra guest operating systems.

A typical rootful Linux bridge implementation uses a network namespace, virtual Ethernet endpoints, a bridge, addressing/routes, and host filtering/forwarding rules. The runtime and Engine networking must coordinate namespace setup and endpoint attachment before the application relies on connectivity. Exact timing varies with implementation.

| Component | Control-plane job | Evidence to inspect |
| --- | --- | --- |
| Network object/driver | Select topology and options | `docker network inspect` |
| IPAM | Allocate subnets, gateways, and endpoint addresses | Network configuration and endpoint metadata |
| Namespace/endpoint attachment | Place interfaces in the intended view | Runtime/host namespace and interface state |
| DNS integration | Resolve eligible service/container names | Resolver configuration and a name lookup |
| Port publisher | Arrange an external endpoint mapping | Published-port inspection and connection test |
| Firewall backend | Apply forwarding/filtering policy | Host policy under the actual backend |

User-defined bridge name resolution is different from the default bridge's behavior. DNS resolution is also different from reachability and authentication. A correct answer for `db` does not prove that the server is listening or that Journey may log in. See the [networking overview](https://docs.docker.com/engine/network/) and [bridge driver](https://docs.docker.com/engine/network/drivers/bridge/).

Host networking, none, peer namespace sharing, overlays, and alternative attachment drivers change the topology. Do not assume every network has one Linux bridge named `docker0` or that every published-port path uses the same host rules.

## 7.16 · Data plane: trace ingress, service traffic, and egress

{{DK_NETWORK}}

Assume Journey listens on `0.0.0.0:8080` in its network namespace and the host publishes `127.0.0.1:18080` to that endpoint. A host browser connects to the host-side endpoint. The configured forwarding implementation carries the connection toward the container interface; the namespace's network stack delivers data to the listening socket. Replies follow the established path. A proxy, NAT, direct routing, and backend-specific handling can affect the details.

The important negative claim is precise: dockerd does not parse each Journey HTTP request just because it arranged the network. Kernel networking and/or the configured forwarding backend perform data movement. Docker API availability and established application connectivity are related operational concerns, not the same path.

For Journey → PostgreSQL on the same user-defined network, Journey resolves `db`, then connects to the database endpoint at port 5432. Publishing port 5432 on the host is unnecessary for that internal path. Egress to an external API instead uses routes, firewall policy, and possibly address translation or Desktop/rootless forwarding.

Different paths can fail independently. Host ingress can fail while container-to-container traffic works. DNS can fail while a direct-address test works. Outbound DNS can work while an external TLS connection fails. A listener bound only to container loopback can be unreachable through the interface targeted by publishing.

Docker supports different firewall backends and driver behaviors; current rules are documented in [packet filtering and firewalls](https://docs.docker.com/engine/network/packet-filtering-firewalls/). Do not solve an unfamiliar path by flushing host rules. First draw the specific source, destination, namespace, route, and policy points.

## 7.17 · Filesystem control and data paths: rootfs, mounts, volumes

{{DK_MOUNTS}}

The root filesystem snapshot and data mounts are assembled into one visible tree, but they have different owners and lifecycles. A storage driver/snapshotter supplies the root view. Engine configuration identifies bind mounts or volumes. A volume driver can prepare a local or remote backing resource. The runtime arranges mounts in the process environment. The kernel and storage backend handle subsequent file operations.

When Journey writes `/tmp/work`, pathname resolution selects the mount covering that path. If it lies in the writable root snapshot, changes belong to container storage. If `/tmp` is tmpfs, different backing and accounting apply. If `/data` is a volume mount, writes go to that volume's backend rather than the root snapshot. See [Docker storage](https://docs.docker.com/engine/storage/).

A bind mount shares an execution-host path. A volume supplies storage managed through a volume lifecycle. Both can intentionally expose common data to multiple containers. A separate mount namespace determines topology, not exclusive ownership of every mounted byte.

**Under-the-hood write trace:** application descriptor/path → kernel VFS and permission checks → mounted filesystem → applicable storage backend → eventual device or remote service. The Engine does not receive an API call for every `write()`. Buffering, page cache, flush semantics, and the remote backend influence durability.

A local named volume is not automatic replication. A remote volume driver does not automatically make simultaneous database writers safe. Replacing a container can preserve mounted data while removing its writable root. Snapshotting that root does not necessarily capture mounted data or external transactional state. Persistence and consistency must be designed at the actual data boundary.

## 7.18 · CPU, memory, I/O, and task limits: who applies them?

Runtime configuration expresses resource intent. The Engine translates supported settings into lower-level resource configuration; runtime/cgroup integration places processes into the intended hierarchy and applies controls. On systemd-managed hosts, a cgroup manager participates in ownership/delegation. The enabled kernel controllers enforce the effective policy.

CPU quota controls scheduled time, while affinity controls placement and weight affects relative competition. Memory control accounts and constrains charged resources; it does not supply a VM-style second-stage address translation. A task-count limit differs from a PID namespace. I/O controls depend on backend support and attribution. The [cgroup v2 documentation](https://docs.kernel.org/admin-guide/cgroup-v2.html) defines the kernel interfaces.

A container can inherit constraints from ancestors, including the Linux VM/backend's total allocation. Rootless environments need appropriate controller delegation. An inspection field containing a requested value is useful, but effective controller state and measured behavior are stronger evidence of enforcement.

**Journey example:** the configuration allows half a CPU's time. A burst of parallel requests can consume the period budget quickly and then be throttled. The machine may show idle time on other CPUs while Journey waits. Adding network privileges cannot fix that latency because the bottleneck is scheduler policy.

Memory diagnosis similarly needs multiple layers: application heap, total charged memory, cgroup events, host pressure, and runtime exit evidence. A 137 exit code alone does not prove OOM. Resource failures become understandable when the request, controller, and application outcome are connected rather than treated as one opaque Docker setting.

## 7.19 · Identity and security policy: composing authority

An Engine request can select a user, capability set, user-namespace arrangement, seccomp profile, and mandatory policy. The runtime applies process credentials and supported restrictions. The kernel then evaluates operations in that context. A non-root application, rootful user remapping, and a rootless daemon change different parts of the authority graph.

Capabilities divide privileged operations into specific categories. Seccomp restricts the syscall interface. AppArmor or SELinux supplies mandatory policy under the host's security configuration. Filesystem mode bits, ACLs, open descriptors, and mount flags still matter. These mechanisms are complementary, not synonyms. See [Engine security](https://docs.docker.com/engine/security/) and [OCI Linux configuration](https://github.com/opencontainers/runtime-spec/blob/main/config-linux.md).

The management API sits outside the application's ordinary restrictions. If Journey receives the socket of a powerful daemon, it may request another environment with more access. A read-only mount of a Unix socket does not turn the API exposed through that socket into a read-only API. The connected service interprets operations.

Authorization plugins can participate in Engine request decisions, but their supported inputs and streaming behavior require deliberate policy design. They are not a magical proof that every possible management interaction is safe. See [access authorization plugins](https://docs.docker.com/engine/extend/plugins_authorization/).

**Authority review:** identify every credential and handle that crosses into the workload: mounted files, secrets, Unix sockets, devices, inherited descriptors, and outbound service access. Dropping one capability cannot compensate for handing the process an administrative API credential. Isolation is defined by the full permitted graph, not the absence of a root shell prompt.

## 7.20 · End-to-end `docker run`: a request becomes a process

{{DK_RUN}}

Consider this illustrative request against an explicitly selected Linux Engine, assuming the named image and network are prepared:

```text
docker --context lab run -d --name journey-api \
  --network journey-net \
  --user 10001:10001 --read-only \
  --tmpfs /tmp:rw,nosuid,nodev,size=32m \
  --memory 256m --cpus 1 --pids-limit 128 \
  --cap-drop ALL --security-opt no-new-privileges=true \
  -p 127.0.0.1:18080:8080 journey:reviewed
```

The CLI selects the context, interprets options, and coordinates the required image/create/start workflow. The Engine validates requests and resolves image defaults with overrides. It records container configuration and coordinates resources. The runtime path prepares the task, establishes process restrictions, and starts the command. The detached CLI reports an identifier rather than waiting for the application to exit.

Each flag maps to a responsibility. `--network` names connectivity managed by Engine networking. `--read-only` affects rootfs writability; `--tmpfs` adds a separate writable mount. Resource flags express controller policy. `--user` sets application credentials without changing daemon identity. Port publishing establishes a host endpoint; it does not make the app listen. Security flags constrain the task without authenticating incoming HTTP requests.

Possible failures occur at different stages: image unavailable, name conflict, unsupported resource setting, mount failure, runtime failure, executable incompatibility, or application configuration error. A returned container ID is not an HTTP readiness guarantee. Inspect the resulting object and test the service separately.

The example is a contract to adapt, not a universally compatible production profile. An application may need another writable path or a specific permitted operation. The right adjustment names that requirement and its owning component rather than enabling broad privilege to silence an error.

## 7.21 · Exec, attach, logs, and events: four different observations

`docker exec` starts an additional process in an existing running container environment through the management/runtime path. It is not SSH, does not require an SSH daemon in the image, and does not create a new container root snapshot. The process uses its configured user/environment options and the existing isolation context. See [exec semantics](https://docs.docker.com/reference/cli/docker/container/exec/).

`attach` connects the client to the container's configured standard streams. It does not necessarily create a new shell. Terminal allocation changes I/O semantics; without a TTY, stdout/stderr can remain distinguishable through the stream protocol. A terminal session and a historical log query therefore need not behave identically.

`logs` queries available logging output according to the driver/cache configuration. A program that writes only to an internal file does not automatically publish that file as container stdout. Remote logging drivers and local retention affect what can be retrieved. See [container logs](https://docs.docker.com/engine/logging/).

`events` reports lifecycle observations such as creation, start, and exit. It is useful for correlation, but it should not be assumed to be an unlimited durable audit database. An observer that connects late or loses a connection may need to reconcile current state rather than infer it exclusively from a partial stream.

**Diagnosis:** `exec` succeeding proves a new process can launch, not that the original server is healthy. `logs` being empty may mean a different output destination, not an idle application. A `start` event proves a lifecycle transition, not that migrations finished. Match each tool to the question it can actually answer.

## 7.22 · Shutdown, restart policies, and live restore

{{DK_RECOVERY}}

Stopping requests termination of the configured main process using the selected stop behavior, waits for a configured interval, and can force termination if needed. The application's signal handling and child-process management influence whether it exits cleanly. A restart policy then acts according to its defined conditions; it is not a universal application repair controller. See [automatic restart behavior](https://docs.docker.com/engine/containers/start-containers-automatically/).

Restarting a container reruns its configured main command in that existing container lifecycle. Recreating replaces the container object and its writable root, while mounted data can persist. A healthcheck reports health state; a standalone Engine does not automatically recreate every unhealthy running application.

Live restore is a specific Engine feature for keeping supported running containers alive during certain daemon outages. It has configuration and compatibility limits; prolonged daemon unavailability can also affect logging buffers and management. It is different from a restart policy and from high availability across host failure. See [live restore](https://docs.docker.com/engine/daemon/live-restore/).

**Failure hierarchy:** losing a CLI connection, losing dockerd, losing a shim, losing the execution kernel, and losing the storage device are different events. A process decoupled from its launcher can survive the launcher's exit. It cannot continue executing after its kernel disappears. Persistent data survival then depends on storage and recovery design.

Do not test daemon-crash behavior casually on a shared machine. The architectural lesson can be established by inspecting configuration and planning a disposable environment. A real availability claim requires a controlled fault test with measured traffic, logs, data integrity, and recovery—not merely observing that one PID stayed present.

## 7.23 · Compose: resolve a model, then coordinate objects

Compose reads a multi-service application model, resolves configuration and interpolation, identifies a project, and coordinates builds or Engine operations. Services become container configurations; declared networks and volumes become attachments and managed objects. The project name helps group resources, but a Compose project is not a new Linux security namespace.

`docker compose config` reveals the resolved model. That is valuable before execution because environment interpolation, merged files, relative paths, and defaults can change the effective request. Its output can also contain sensitive resolved values, so do not paste it indiscriminately into a public issue.

`up` can build, create, recreate, start, and attach according to options and observed configuration. A changed service may be replaced while its declared volume remains. This is coordination over several objects, not an atomic transaction spanning the application and database. See [Compose up](https://docs.docker.com/reference/cli/docker/compose/up/).

Dependency order is distinct from readiness. Conditions such as waiting for a healthy dependency can gate startup, but a database that becomes unhealthy later still needs application retry/recovery behavior. Compose's supported dependency conditions are explained in [startup order](https://docs.docker.com/compose/how-tos/startup-order/).

**Journey example:** `web` and `db` share a network but ordinarily have different network namespaces. `web` uses `db:5432`, not its own localhost. Their project grouping does not make their filesystems or processes one environment. If both receive the same volume, that is an explicit storage-sharing decision, not an automatic consequence of being in one Compose file.

## 7.24 · Buildx and builder drivers: where the build happens

Buildx is a client for build workflows and builder selection. A builder has a driver describing how/where BuildKit runs and may include multiple nodes/platform capabilities. The Docker context identifies a runtime Engine endpoint; the selected builder can be a separate decision. Inspect both before explaining where output went.

| Buildx driver | Backend arrangement | Architectural implication |
| --- | --- | --- |
| docker | BuildKit integrated with the selected Engine | Features/output behavior depend on Engine integration |
| docker-container | BuildKit in a managed container | Builder state/cache separate from ordinary application images |
| kubernetes | BuildKit deployed through Kubernetes | Cluster access, scheduling, and storage affect builds |
| remote | An externally managed BuildKit endpoint | Builder lifecycle and trust are managed elsewhere |

The [driver documentation](https://docs.docker.com/build/builders/drivers/) describes feature differences. An image exporter, a local filesystem exporter, loading into an Engine, and pushing into a registry are different result paths. Some drivers load image output by default; others need an explicit compatible output choice or configured behavior.

**Example:** the build reports success but the local Engine cannot run the tag. First ask whether the result was exported into that Engine's image store. A successful remote build might exist only in the builder's cache or a registry. Rebuilding repeatedly without changing output selection will not fix the target mismatch.

Cross-platform builds also have several paths: native workers for each platform, emulation, or toolchain cross-compilation. A multi-platform index points to platform-specific outputs; the builder's advertised platforms do not prove every executable and dependency was correctly produced. Validate the resulting artifact on its intended execution path.

## 7.25 · BuildKit internals: frontend, graph, workers, and cache

{{DK_BUILD}}

A BuildKit frontend translates a higher-level build description into a lower-level build graph. For Dockerfile builds, the frontend interprets Dockerfile semantics. BuildKit's LLB representation describes operations and dependencies; the solver determines which results can be reused and which need execution. Independent work can run concurrently rather than being treated as an unconditional linear shell script. See [BuildKit architecture](https://docs.docker.com/build/buildkit/).

Workers perform source, execution, and filesystem operations using their configured runtime and snapshot support. A `RUN` step starts build-time execution in an environment constructed for that operation. A `COPY` changes filesystem content. An exporter turns the selected result into an image, files, or another supported output. Build steps and final runtime containers are separate lifecycles.

Cache keys depend on declared operations and relevant inputs. Cached output is evidence that BuildKit found a reusable result under its model, not proof that every external input was immutable. A package repository can change even when a command string remains identical. Reproducibility needs explicit dependency versions and a considered treatment of network/time-dependent inputs.

External cache exporters make results available across builders or ephemeral CI jobs. Cache records, runtime image tags, and named volumes are different resources. Their retention and permissions should be considered separately. See [cache backends](https://docs.docker.com/build/cache/backends/).

Build secrets and SSH mounts supply selected credentials to eligible operations without requiring them to be copied into image layers. They do not prevent a malicious build command from reading and deliberately exfiltrating the granted secret. A secret's value also should not be assumed to invalidate an otherwise cached step automatically. See [build secrets](https://docs.docker.com/build/building/secrets/).

**Isolation consequence:** the build environment is part of the trust model. Reviewing the final container's capabilities cannot undo a compromised builder that produced malicious binaries. Separate build authority, secret scope, output approval, and runtime authority as explicit responsibilities.

## 7.26 · Registry push and pull: distribution without execution

A registry stores addressed blobs and manifests under repositories and references. A publishing workflow transfers needed content and publishes the manifest/reference describing it. Clients can avoid re-uploading already available content when supported. Pull performs the complementary reference/content retrieval. The [distribution protocol](https://github.com/opencontainers/distribution-spec/blob/main/spec.md) describes these artifact operations.

Registry authentication can use credential helpers and token-based exchanges. Authorization is scoped to repositories/actions according to registry policy. These credentials are independent from the privilege to launch containers on an Engine. A CI job might be allowed to publish to a staging repository but should not thereby gain control over a production daemon.

A registry does not run the image when it receives it. Nor does updating a tag automatically replace every container previously created from that tag. A deployment system must choose the new artifact and perform the required lifecycle operations. Existing containers are not live references that silently mutate whenever a remote tag changes.

**Supply-chain distinctions:** a digest checks content identity; a signature/attestation can support publisher or build claims under a trust policy; a scanner reports detected issues; deployment approval decides whether this artifact should run here. These are separate evidence sources, not interchangeable checkmarks.

For Journey, promote the tested artifact through a known reference/digest, then record the runtime configuration used alongside it. If the database schema changed, reverting the image alone may not restore compatibility. Registry history helps identify code; recovery of application state remains a different contract.

## 7.27 · Desktop, rootless, remote, and Windows adaptations

Desktop introduces integration between the visible host and a Linux execution backend. File-sharing and networking components bridge the environments, while container namespace/cgroup enforcement occurs in the Linux kernel. Desktop's network backend can appear to host firewalls as ordinary host-side connections rather than a native bridge interface. See [Desktop networking](https://docs.docker.com/desktop/features/networking/).

Rootless Engine runs the daemon and containers without the ordinary host-root daemon foundation, using user namespaces and supporting components. Privileged network setup and cgroup configuration depend on helpers and delegation. The host user's accessible files and credentials remain important assets. See [rootless architecture](https://docs.docker.com/engine/security/rootless/).

Remote operation separates request origin from effects. The client's localhost is not the remote daemon's localhost; local source files are not automatically remote bind paths. A build context transfer is explicit data movement, while a runtime bind mount references execution-host storage. Observability must be collected from the correct machine.

Windows process-isolated and Hyper-V-isolated containers use Windows-specific execution facilities. Linux Engine's runc/namespaces diagram is therefore not an implementation explanation for Windows containers. The abstract roles—client, management API, runtime, filesystem, network, policy—still help organize the analysis, but their implementations differ. See [Windows isolation modes](https://learn.microsoft.com/en-us/virtualization/windowscontainers/manage-containers/hyperv-container).

**Comparison principle:** preserve the responsibility map, then redraw the mechanisms. Replacing a Linux bridge with a Desktop forwarder or placing a container inside a VM changes a path; it does not make routing, data ownership, or administration disappear. Product-specific integration belongs in the diagram whenever it handles traffic, files, credentials, or lifecycle.

## 7.28 · Extensions, alternate runtimes, Swarm, and Kubernetes

Docker Engine plugins can extend selected facilities such as volume or network services. Their requested privileges and lifecycle are part of the host's trusted infrastructure. A plugin that mounts remote storage or configures networking is not a harmless library merely because an application container remains restricted. See the [managed plugin system](https://docs.docker.com/engine/extend/).

Alternate runtimes integrate through supported runtime/shim interfaces. A compatible implementation might use conventional kernel process isolation, a userspace-kernel sandbox, a VM boundary, or another supported execution model. Engine configuration chooses the path; an image's packaging alone does not determine it. See [alternative runtimes](https://docs.docker.com/engine/daemon/alternative-runtimes/).

Swarm mode adds cluster orchestration concepts such as managers, workers, services, and scheduled tasks. Its desired-state reconciliation is broader than one standalone container's lifecycle. Service-level networking and scheduling add paths beyond the simple local bridge diagram. See [Swarm concepts](https://docs.docker.com/engine/swarm/key-concepts/).

Kubernetes uses node components such as kubelet and the Container Runtime Interface, with networking and storage integrations defined through its ecosystem. containerd can serve that architecture without a Docker Engine management path. OCI, CRI, and Engine API are different interfaces at different layers. See [Kubernetes CRI](https://kubernetes.io/docs/concepts/containers/cri/).

A familiar image can participate in several systems because artifact standards and execution interfaces are separable. That portability does not mean a Compose file, Swarm service, and Kubernetes Pod have identical lifecycle semantics or security settings. Compare the actual controller, runtime, network, storage, and policy configuration before moving a workload between them.

## 7.29 · Trust boundaries and management authority

| Boundary | Assets or operations crossing it | Main question |
| --- | --- | --- |
| Client → daemon | Management commands and identity | Who can request host-affecting operations? |
| Builder → source/secrets | Code, credentials, dependencies | Which build instructions are trusted with which inputs? |
| Registry → image store | Manifests and filesystem content | Is the artifact intact, trusted, and approved? |
| Engine → runtime | Process/rootfs/device/resource configuration | Does setup translate intent into effective enforcement? |
| Container → kernel | System calls and driver interfaces | What shared-kernel surface is reachable? |
| Container → mounted data | Files, sockets, devices | What authority does each attachment confer? |
| Container → network peer | Requests and credentials | What authenticates and authorizes the application connection? |
| Logging/observability path | Output and operational metadata | Who can read sensitive values or consume storage? |
| Desktop/backend boundary | Shared files, forwarded ports, control traffic | Which integration components mediate access? |

A threat model specifies whose compromise you are defending against. Ordinary containers commonly assume a trusted execution host. A powerful host administrator can normally inspect or alter container resources. User remapping, seccomp, and restricted mounts improve workload confinement but do not turn that host into an untrusted party from which all data is hidden.

Likewise, a registry administrator, builder operator, and runtime administrator have different opportunities to affect the service. Separation of duties can reduce exposure, but only if credentials, caches, signing/approval policy, and execution access reflect that separation.

For Journey, enumerate intended permissions: read the application, use bounded temporary space, connect to the database, accept approved ingress, and emit logs. Every extra socket, directory, device, or privileged setting should have an explicit purpose. Architecture review is most effective when it audits those concrete edges rather than declaring a whole product “secure” or “insecure.”

## 7.30 · Performance and fault diagnosis by component

| Observation | Likely layer to investigate | Evidence that narrows the cause |
| --- | --- | --- |
| CLI help works; server calls fail | Context, transport, daemon | Endpoint, client/server output, socket/listener state |
| Registry login works; pull fails | Repository policy, reference/platform, content transfer | Exact authorization/reference error and selected platform |
| Pull completes slowly after bytes arrive | Decompression, unpacking, snapshot storage | Disk pressure, backend, CPU, filesystem metadata load |
| Container created but not started | Resource preparation or runtime | Engine state/error, mount/network/runtime diagnostics |
| Process runs but service unavailable | Listener, readiness, configuration, routes | App logs, socket binding, dependency probe, network path |
| New build cannot be run locally | Builder/export destination mismatch | Selected driver, exporter, local image inspection |
| Logs stall the app | Stream buffering/logging backend | Driver mode, retention, backend health, write behavior |
| High latency with low average CPU | Quota periods, storage, locking, integration paths | Throttling counters, traces, backend latency |
| Disk remains full after container deletion | Images, cache, volumes, logs, snapshots | Storage-category accounting and references |
| Unexpected files on host changed | Writable bind/volume or management access | Mount configuration, UID mapping, socket/API access |

Performance belongs to a path. A CPU-bound request, a metadata-heavy source-tree scan, a database write, and an image pull exercise different components. “Docker overhead” is too vague to guide a useful experiment.

Logging illustrates the point. Blocking delivery can exert backpressure; non-blocking modes can lose records when buffers fill. Rotation and remote storage change local retention. These are operational tradeoffs, not isolation primitives. See [logging configuration](https://docs.docker.com/engine/logging/configure/).

Change one hypothesis at a time. If a container works only after simultaneously enabling privileged mode, host networking, and a broad host mount, you have not identified the original failure. A focused observation can reveal the missing listener, permission, path, or dependency without discarding unrelated protections.

## 7.31 · Choose a layout by requirements and costs

A single Linux Engine is useful when one host's lifecycle and capacity are sufficient and a small operational model is valuable. Remote Engine access lets a client control execution elsewhere but introduces endpoint authority, network reliability, and location-sensitive storage. Rootless mode reduces privileged-daemon exposure while requiring compatible resource and networking arrangements.

Desktop provides integrated local development across operating systems, with a backend and sharing costs that should be measured for the workload. A dedicated remote builder can centralize toolchains and cache, but also concentrates source/credential access and adds artifact-distribution requirements. A cluster orchestrator adds scheduling and reconciliation at the cost of more components and policy surfaces.

| Requirement | Candidate arrangement | Cost or limitation to examine |
| --- | --- | --- |
| Consistent local web stack | Desktop or native Engine + Compose | File sharing, resource limits, persistent data |
| Reduce host-root daemon authority | Rootless Engine | Supported controllers, networking/storage behavior |
| Reuse expensive build cache across CI | Managed BuildKit service | Builder trust, credentials, cache retention, availability |
| Deploy approved artifacts to a server | Remote Engine with controlled transport | Management access, host maintenance, rollout/recovery |
| Schedule and replace workloads across hosts | Cluster orchestration | Control plane, networking, stateful storage, operational complexity |
| Run less-trusted application code | Appropriate stronger runtime/VM sandbox | Compatibility, devices, overhead, management boundary |
| Preserve database state through replacement | Deliberate persistent storage and backups | Consistency, access modes, failure domain, restore testing |

Avoid treating these as a universal ranking. A cluster does not correct an application that writes important data into its disposable root. A VM-backed runtime does not authenticate an exposed database. A digest does not pin runtime configuration. Choose each mechanism for the property it actually supplies.

The useful deliverable is an environment contract: artifact identity, target, runtime, required mounts/network, resource policy, credential scope, health criteria, and recovery procedure. Chapter 7's component map tells you who must implement every part of that contract.

## 7.32 · Seven labs: inspect requests and lifecycle boundaries

These exercises target a compatible Linux-container Docker Engine, a POSIX shell, and optional Buildx/Compose tooling. They are documented inspection workflows, not a report of experiments executed against a live Engine during this chapter's authoring. Commands can pull an image and create small disposable resources where stated. Use one shell for shared variables, stop if a setup step fails, and select an intended development context before continuing.

**Lab A — distinguish client, daemon, and builder.** Inspect the current selection, then explicitly bind subsequent commands to its saved context. If you intentionally use a direct `DOCKER_HOST` endpoint without a corresponding context, choose/create the appropriate context separately rather than assuming these examples preserve that override.

```sh
docker context ls
docker context show
DK_LAB_CONTEXT=$(docker context show)
docker --context "$DK_LAB_CONTEXT" context inspect "$DK_LAB_CONTEXT"
docker --context "$DK_LAB_CONTEXT" version
docker --context "$DK_LAB_CONTEXT" info
docker --context "$DK_LAB_CONTEXT" buildx ls
docker --context "$DK_LAB_CONTEXT" buildx inspect
```

Record endpoint, server OS/architecture, storage backend, cgroup information, security options, and selected builder/driver. Do not add `--bootstrap` merely to inspect a stopped builder: that option can start its backend. Client, runtime daemon, and builder can each have a different version and location. A missing Buildx plugin is not evidence the Engine is stopped.

**Lab B — issue read-only API requests through a local Unix socket.** This works only when the selected context actually uses a reachable local Unix socket and your user already has access. It does not open a TCP listener, change socket permissions, or extract TLS credentials.

```sh
DK_LAB_ENDPOINT=$(docker context inspect "$DK_LAB_CONTEXT" \
  --format '{{.Endpoints.docker.Host}}')
case "$DK_LAB_ENDPOINT" in
  unix://*)
    DK_LAB_SOCKET=${DK_LAB_ENDPOINT#unix://}
    curl --fail --silent --show-error --max-time 5 \
      --unix-socket "$DK_LAB_SOCKET" http://localhost/_ping
    printf '\n'
    curl --fail --silent --show-error --max-time 5 \
      --unix-socket "$DK_LAB_SOCKET" http://localhost/version
    printf '\n'
    ;;
  *) printf '%s\n' 'This example requires a local Unix-socket context.' ;;
esac
```

The URL's host label does not switch this request to a TCP daemon: `--unix-socket` supplies the transport. Compare `/version` with CLI version output. These unversioned informational endpoints avoid hardcoding an API version for object operations. A successful ping proves transport/API responsiveness, not that an image can be pulled or an application started.

**Lab C — observe image metadata without starting its application.** The pull below writes to the selected daemon's image store. The tag is illustrative and mutable; use an approved digest for repeatable work.

```sh
docker --context "$DK_LAB_CONTEXT" pull alpine:3.22
docker --context "$DK_LAB_CONTEXT" image inspect alpine:3.22 \
  --format 'ID={{.Id}} OS={{.Os}} Arch={{.Architecture}} RepoDigests={{json .RepoDigests}}'
docker --context "$DK_LAB_CONTEXT" image inspect alpine:3.22 \
  --format 'RootFS={{json .RootFS}} Cmd={{json .Config.Cmd}} User={{json .Config.User}}'
```

Distinguish image ID, repository digest, platform, and root filesystem diff IDs. Empty `User` metadata is a default to interpret in the runtime model, not evidence of rootless execution. Pulling the image does not start the program in `Cmd`.

**Lab D — separate Docker create, start, exec, and exit.** This creates one bounded, network-disconnected diagnostic container with a unique name. It does not enable privileged mode or expose a host directory.

```sh
DK_LAB_PREFIX="dk7-$(date +%s)-$$"
DK_LAB_CONTAINER="$DK_LAB_PREFIX-task"
docker --context "$DK_LAB_CONTEXT" create \
  --name "$DK_LAB_CONTAINER" --network none --read-only \
  --tmpfs /tmp:rw,nosuid,nodev,size=16m \
  --memory 64m --pids-limit 32 --cpus 0.5 \
  --cap-drop ALL --security-opt no-new-privileges=true \
  alpine:3.22 sh -c 'echo "main process started"; exec sleep 600'
docker --context "$DK_LAB_CONTEXT" inspect "$DK_LAB_CONTAINER" \
  --format 'status={{.State.Status}} pid={{.State.Pid}} running={{.State.Running}}'
docker --context "$DK_LAB_CONTEXT" start "$DK_LAB_CONTAINER"
docker --context "$DK_LAB_CONTEXT" inspect "$DK_LAB_CONTAINER" \
  --format 'status={{.State.Status}} pid={{.State.Pid}} running={{.State.Running}}'
docker --context "$DK_LAB_CONTEXT" exec "$DK_LAB_CONTAINER" sh -c \
  'id; ps; cat /proc/self/cgroup; ls -l /proc/self/ns'
docker --context "$DK_LAB_CONTEXT" logs "$DK_LAB_CONTAINER"
```

Before start, expect the Engine object to exist without a running application PID. After start, the runtime task exists. Exec introduces another process, not a second container. The reported PID belongs to the execution host's kernel; it is not necessarily a PID your physical desktop OS can inspect.

**Lab E — compare requested isolation with effective observations.** Reuse Lab D's running container; this does not stress memory or spawn unbounded processes.

```sh
docker --context "$DK_LAB_CONTEXT" inspect "$DK_LAB_CONTAINER" \
  --format 'readOnly={{.HostConfig.ReadonlyRootfs}} memory={{.HostConfig.Memory}} nanoCPUs={{.HostConfig.NanoCpus}} capDrop={{json .HostConfig.CapDrop}} security={{json .HostConfig.SecurityOpt}}'
docker --context "$DK_LAB_CONTEXT" exec "$DK_LAB_CONTAINER" sh -c '
  grep -E "^(Cap|NoNewPrivs|Seccomp)" /proc/self/status
  cat /proc/self/uid_map
  for f in cpu.max memory.max pids.max; do
    if [ -r "/sys/fs/cgroup/$f" ]; then
      echo "$f:"; cat "/sys/fs/cgroup/$f"
    fi
  done
'
docker --context "$DK_LAB_CONTEXT" stats --no-stream "$DK_LAB_CONTAINER"
```

The controller filenames assume a compatible cgroup v2 mount view. Missing files require host/backend/delegation diagnosis. A seccomp mode value does not enumerate all filter rules. Compare intent, observable enforcement state, and measured use without treating any one of them as a complete security audit.

**Lab F — inspect Compose and build output without deploying the tutorial stack.** Use the extracted companion lab's actual local directory. The following argument is a placeholder to replace, not a path created by these commands.

```sh
DK_LAB_SOURCE='/absolute/path/to/extracted/docker-lab'
docker --context "$DK_LAB_CONTEXT" compose \
  -f "$DK_LAB_SOURCE/compose.yaml" config --services
docker --context "$DK_LAB_CONTEXT" compose \
  -f "$DK_LAB_SOURCE/compose.yaml" config --images
docker --context "$DK_LAB_CONTEXT" buildx inspect
```

The Compose commands resolve and describe selected model fields; they do not start the services. Trace the lab's web image/build definition, database image, network, and volume through the component map. Then identify where an eventual build would execute and which exporter would make the result available to the runtime daemon. This exercise avoids changing builders or initiating a build just to inspect their relationship.

**Lab G — observe shutdown, retained metadata, and storage categories.** These commands stop and remove only Lab D's uniquely named container. They do not prune unrelated images, caches, networks, or volumes.

```sh
docker --context "$DK_LAB_CONTEXT" stop --timeout 3 "$DK_LAB_CONTAINER"
docker --context "$DK_LAB_CONTEXT" inspect "$DK_LAB_CONTAINER" \
  --format 'status={{.State.Status}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}}'
docker --context "$DK_LAB_CONTEXT" logs "$DK_LAB_CONTAINER"
docker --context "$DK_LAB_CONTEXT" rm "$DK_LAB_CONTAINER"
docker --context "$DK_LAB_CONTEXT" system df
```

The main process may be forcibly terminated after the timeout depending on its signal handling; do not interpret its exit code as an OOM diagnosis without supporting state. After removal, the Alpine image can remain because it has an independent lifecycle. Build cache and named volumes also belong to separate categories. The [disk-usage reference](https://docs.docker.com/reference/cli/docker/system/df/) explains the reporting command. The exercises intentionally leave pulled image content available rather than deleting potentially shared resources.

## 7.33 · Expert review scenarios and glossary

**Scenario 1: Docker lists a created container, but no application PID exists.** This is consistent. Engine metadata, prepared resources, OCI runtime state, and running task state are different lifecycle layers. Start and inspect the correct object rather than assuming create meant readiness.

**Scenario 2: two tools connected to containerd disagree about available objects.** Verify endpoint and containerd metadata namespace. That namespace is not a Linux security namespace; selecting another one changes administrative lookup, not kernel containment.

**Scenario 3: the builder succeeded, but a runtime daemon cannot find the tag.** Identify the exporter and output destination. The artifact might remain in builder cache, be pushed to a registry, or be loaded into another Engine. Build success is not proof of local image availability.

**Scenario 4: an application continues serving while the CLI cannot connect.** Separate management and application paths. Examine daemon availability and supported live-restore/runtime behavior. Do not infer that every control component is healthy merely from successful HTTP traffic.

**Scenario 5: removing a container did not free most disk space.** Inspect images, snapshots, build cache, volumes, logs, and references. Do not delete internal storage directories or issue a broad prune until the retained objects and their owners are understood.

**Scenario 6: a read-only container changes host data.** Check its other mounts, sockets, descriptors, and network permissions. Read-only rootfs constrains one filesystem view; a mounted management API or writable data resource can confer separate authority.

**Scenario 7: DNS resolves the database, but connections fail.** DNS supplied an address. Listener binding, route/filtering, readiness, TLS, credentials, and database policy are separate gates. Follow the actual connection path.

**Scenario 8: a stronger runtime still leaks a mounted secret.** The sandbox was explicitly given that secret. Boundary strength does not prevent an authorized read followed by permitted output. Secret scope and egress remain application design questions.

| Term | Meaning in this chapter |
| --- | --- |
| Control plane | Requests, configuration, and lifecycle management |
| Data plane | Actual application/network/storage data movement |
| Artifact path | Build, content export, distribution, and retrieval |
| Runtime task | Active execution managed through a runtime integration |
| Shim | Adapter/supervisor connecting runtime tasks to containerd |
| Snapshotter | Service producing/managing filesystem snapshots and mountable views |
| IPAM | Allocation and management of IP addressing resources |
| Frontend / LLB | Build-language interpretation and lower-level build graph |
| Exporter | Component writing build results to a selected destination |
| OCI / CRI / Engine API | Different standards/interfaces for artifacts/runtime, Kubernetes runtime integration, and Docker management |

## 7.34 · Primary references, version scope, and verification

Primary documentation checked for this expansion on **16 November 2026**:

- Client and management: [CLI](https://docs.docker.com/reference/cli/docker/), [contexts](https://docs.docker.com/engine/manage-resources/contexts/), [Engine API](https://docs.docker.com/reference/api/engine/), [daemon configuration](https://docs.docker.com/engine/daemon/), [socket protection](https://docs.docker.com/engine/security/protect-access/), [authorization plugins](https://docs.docker.com/engine/extend/plugins_authorization/).
- Runtime internals: [containerd plugin services](https://github.com/containerd/containerd/blob/main/docs/PLUGINS.md), [Runtime v2](https://github.com/containerd/containerd/blob/main/docs/runtime-v2.md), [metadata namespaces](https://github.com/containerd/containerd/blob/main/docs/namespaces.md), [OCI lifecycle](https://github.com/opencontainers/runtime-spec/blob/main/runtime.md), [Linux runtime configuration](https://github.com/opencontainers/runtime-spec/blob/main/config-linux.md).
- Artifact and filesystem paths: [OCI manifests](https://github.com/opencontainers/image-spec/blob/main/manifest.md), [OCI configuration](https://github.com/opencontainers/image-spec/blob/main/config.md), [distribution](https://github.com/opencontainers/distribution-spec/blob/main/spec.md), [containerd content flow](https://github.com/containerd/containerd/blob/main/docs/content-flow.md), [Docker image store](https://docs.docker.com/engine/storage/containerd/), [data mounts](https://docs.docker.com/engine/storage/).
- Runtime resources: [network overview](https://docs.docker.com/engine/network/), [bridge driver](https://docs.docker.com/engine/network/drivers/bridge/), [firewall integration](https://docs.docker.com/engine/network/packet-filtering-firewalls/), [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html), [Engine security](https://docs.docker.com/engine/security/).
- Build and service coordination: [BuildKit](https://docs.docker.com/build/buildkit/), [Buildx drivers](https://docs.docker.com/build/builders/drivers/), [external caches](https://docs.docker.com/build/cache/backends/), [build secrets](https://docs.docker.com/build/building/secrets/), [Compose up](https://docs.docker.com/reference/cli/docker/compose/up/), [dependency readiness](https://docs.docker.com/compose/how-tos/startup-order/).
- Lifecycle and observation: [exec](https://docs.docker.com/reference/cli/docker/container/exec/), [logs](https://docs.docker.com/engine/logging/), [logging configuration](https://docs.docker.com/engine/logging/configure/), [restart policies](https://docs.docker.com/engine/containers/start-containers-automatically/), [live restore](https://docs.docker.com/engine/daemon/live-restore/), [builder inspection](https://docs.docker.com/reference/cli/docker/buildx/inspect/), [storage accounting](https://docs.docker.com/reference/cli/docker/system/df/).
- Deployment variants: [Desktop networking](https://docs.docker.com/desktop/features/networking/), [rootless Engine](https://docs.docker.com/engine/security/rootless/), [Windows isolation](https://learn.microsoft.com/en-us/virtualization/windowscontainers/manage-containers/hyperv-container), [plugins](https://docs.docker.com/engine/extend/), [alternate runtimes](https://docs.docker.com/engine/daemon/alternative-runtimes/), [Swarm](https://docs.docker.com/engine/swarm/key-concepts/), [Kubernetes CRI](https://kubernetes.io/docs/concepts/containers/cri/).

This chapter covers the major architecture families and component interfaces relevant to Docker rather than every historical implementation. Internal process topology, storage layouts, network backends, runtime defaults, and supported flags vary by version/platform. Diagrams intentionally distinguish conceptual responsibility from exact syscall sequencing. The inspection labs state their assumptions and expected observations; they have not been executed against a live Engine during this expansion. Browser/document checks verify the tutorial artifact, not a running Docker deployment.
