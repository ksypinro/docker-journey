"""Architecture and request-path figures for Chapter 7, with no remote assets."""
from container_diagrams import figure as base_figure, steps as base_steps, boundary, arrow
from vm_diagrams import box


def figure(title, body, caption):
    return base_figure(title, body, caption).replace('diagram ct-figure', 'diagram ct-figure dk-figure')


def steps(title, values, caption):
    return base_steps(title, values, caption).replace('diagram ct-figure', 'diagram ct-figure dk-figure')


def grid(*items):
    return '<div class="ct-grid">'+''.join(items)+'</div>'


def twins(*items):
    return '<div class="vm-twins">'+''.join(items)+'</div>'


DK_DIAGRAMS = {
    'DK_MAP': figure('Docker architecture · artifact, management, and application paths', grid(
        boundary('ARTIFACT PATH', box('Source + Dockerfile', 'Client input or remote source')+arrow()+box('Buildx → BuildKit', 'Frontend → solver → workers')+arrow()+box('Exporter → image store / registry', 'Content, manifests, references')),
        boundary('MANAGEMENT PATH', box('CLI / Compose / API client', 'Context selects the Engine endpoint')+arrow('↓ Engine API')+box('dockerd', 'Object state, policy, networks, volumes')+arrow('↓ runtime services')+box('containerd → shim → OCI runtime', 'Create the process environment')),
        boundary('APPLICATION PATH', box('Journey process', 'Instructions, threads, open descriptors')+arrow('↓ syscalls')+box('Execution-host kernel', 'Namespaces, cgroups, security checks', 'vm-control')+arrow('↓ allowed operations')+box('Network / filesystem / devices', 'Actual data movement and persistence'))
    )+'<div class="vm-management">Artifact → root filesystem inputs. Management → execution configuration. Application traffic → configured data paths, not one API call per syscall.</div>', 'Reference Linux architecture. Component placement and integrations vary; builders and execution hosts may be separate machines.'),
    'DK_LAYOUTS': figure('Deployment location · where do commands take effect?', grid(
        boundary('NATIVE / REMOTE LINUX', box('Client', 'Local or remote API connection')+arrow()+box('Linux execution host', 'dockerd + runtime + workload')+box('Host resources', 'Bind paths, volumes, port bindings', 'vm-control')),
        boundary('ROOTLESS LINUX', box('Client', 'User-scoped daemon endpoint')+arrow()+box('Unprivileged daemon environment', 'User mappings and supporting helpers')+box('Shared Linux kernel', 'Delegated controllers and permissions', 'vm-control')),
        boundary('DESKTOP LINUX BACKEND', box('Physical desktop', 'Client, source, browser')+arrow('↓ sharing / forwarding / control')+box('Linux VM/backend', 'Engine, runtime, containers')+box('Guest kernel', 'Inner container enforcement', 'vm-control'))
    ), 'Rootless describes authority; remote describes location; Desktop adds integration and a Linux backend. These axes can coexist. Windows containers use different execution mechanisms.'),
    'DK_API': steps('Management request · transport is only the first boundary', [
        ('Resolve target', 'CLI options, environment, saved context'),
        ('Establish connection', 'Unix socket, SSH, TLS, or supported platform transport'),
        ('Process API request', 'Version support, identity/policy, validation'),
        ('Coordinate operation', 'Engine metadata and network/storage/runtime services'),
        ('Return state or stream', 'Object ID, response, progress, events, or I/O'),
        ('Verify the intended result', 'Inspect object state and application readiness separately')
    ], 'An API response proves the requested operation’s defined result, not every later deployment property. Connection loss can leave a completed or partially completed operation to reconcile.'),
    'DK_PULL': steps('Image retrieval · from a reference to usable local content', [
        ('Reference + platform', 'Tag/digest, repository, intended OS/architecture'),
        ('Registry resolution', 'Authentication/authorization and manifest selection'),
        ('Content retrieval', 'Fetch missing config/layer blobs; reuse available content'),
        ('Descriptor verification', 'Check addressed bytes against expected identity'),
        ('Unpack / snapshot preparation', 'Prepare filesystem material for the selected backend'),
        ('Image ready for creation', 'Artifact available; no application started by pull alone')
    ], 'A conventional eager path. Lazy snapshotters can defer data retrieval. Digest integrity does not establish publisher trust or application readiness.'),
    'DK_STORAGE': figure('Image storage graph · three distinct kinds of state',
        box('Image reference → manifest / configuration', 'Metadata connects names, platforms, and content identities', 'vm-control')+arrow('↓ referenced content and filesystem changes')+
        twins(boundary('CONTENT STORE', box('Manifest + config blobs', 'Content-addressed metadata bytes')+box('Layer blobs', 'Distributed changesets, possibly compressed')),
              boundary('SNAPSHOT STORAGE', box('Unpacked image snapshots', 'Reusable immutable filesystem content')+box('Per-container writable snapshot', 'Container-specific root changes')))+arrow('↓ prepared mount descriptions')+
        box('Runtime root filesystem', 'A process-visible mount tree, with volumes and bind mounts added separately', 'vm-hardware'),
        'References and active operations influence retention. Exact stores and paths depend on Engine/backend configuration; a layer digest is not a container ID or a volume.'),
    'DK_RUNTIME': figure('Runtime responsibilities · metadata, live tasks, and kernel execution',
        box('dockerd → containerd', 'Docker lifecycle requests mapped to lower-level services', 'vm-control')+arrow()+
        twins(boundary('PERSISTENT DESCRIPTION', box('Container metadata', 'Identity, specification, snapshot association')+box('Can exist without a task', 'A stored description is not a running process')),
              boundary('ACTIVE TASK', box('Shim interface', 'Create/start/exec, I/O, status, exit reporting')+arrow('↓ runtime integration')+box('OCI runtime / alternative sandbox', 'Establish or operate the execution environment')))+arrow('↓ established process context')+
        box('Application → kernel', 'Normal runc-launched syscalls use the kernel directly; the launcher need not stay alive', 'vm-hardware'),
        'The supervision path remains important after setup. Shim grouping and alternate-runtime internals vary; daemon-outage survival needs its own supported configuration.'),
    'DK_ISOLATION': figure('Who asks, who configures, who enforces?',
        box('Intent: command, image defaults, Compose, runtime flags', 'Mounts, identities, namespace choices, resource limits, security policies')+arrow('↓ validation and translation')+
        box('Engine + resource services + runtime', 'Prepare filesystem/network resources and process execution context', 'vm-control')+arrow('↓ effective enforcement state')+
        grid(box('Visibility', 'PID, mount, network, user and other namespace views'),box('Capacity', 'Cgroup controllers, scheduling, limits and accounting'),box('Authority', 'Credentials, capabilities, seccomp, mandatory policy'))+arrow('↓ applicable mechanisms cooperate')+
        box('Allowed application operations', 'Explicit mounts, peers, devices, and management handles remain meaningful channels', 'vm-hardware'),
        'Namespaces do not replace quotas; quotas do not replace permissions. An inspection field records intent, while effective kernel state and bounded behavior tests provide additional evidence.'),
    'DK_NETWORK': figure('Packet paths · configured once, used by ongoing traffic',
        boundary('LINUX EXECUTION HOST', box('Host browser → 127.0.0.1:18080', 'Ingress endpoint created by port publishing')+arrow('↓ configured forwarding path')+
            box('Host networking / bridge / veth', 'Routing and filtering; NAT or proxy where applicable', 'vm-control')+arrow()+
            twins(boundary('JOURNEY NAMESPACE', box('Listener :8080', 'App binds the container interface')+box('Client connection → db:5432', 'DNS then a separate application connection')),
                  boundary('DATABASE NAMESPACE', box('Listener :5432', 'Receives internal network traffic')+box('No host publication required', 'Internal reachability is independently configured'))))+
        '<div class="vm-management">Egress: container route → permitted host/backend path → external service. DNS resolution, packet delivery, TLS, and application authorization are distinct checks.</div>',
        'dockerd configures networking but is not automatically an HTTP proxy for each request. Desktop, rootless, gateway modes, and alternative drivers change the data path.'),
    'DK_MOUNTS': figure('One pathname tree · different destinations and lifecycles',
        box('Journey open/write operation', 'VFS resolves the path and applies access policy', 'vm-control')+arrow('↓ the covering mount selects the backing resource')+
        grid(boundary('/APP OR ROOTFS', box('Image + writable snapshot', 'Per-container root view')+box('Removed with its container storage', 'Image content remains independently managed')),
             boundary('/DATA VOLUME', box('Volume backend', 'Local or remote storage driver')+box('Independent lifecycle', 'May be shared; consistency is application-specific')),
             boundary('/TMP TMPFS', box('Memory-backed filesystem', 'Separate writable mount and accounting')+box('Temporary contents', 'Not a durable database or backup')))+
        '<div class="vm-management">A bind mount supplies another possible branch: an explicit execution-host path. A private mount namespace does not copy the shared files.</div>',
        'File writes follow kernel/backend paths, not per-write Engine API calls. Read-only rootfs does not make every separately mounted resource read-only.'),
    'DK_RUN': steps('docker run · distinguish orchestration milestones', [
        ('Client workflow', 'Resolve target; arrange image pull according to policy'),
        ('Engine container record', 'Merge defaults/overrides; establish identity and configuration'),
        ('Resource coordination', 'Root snapshot, mounts, networking, controller settings'),
        ('Runtime task setup', 'Namespaces, process identity, streams, security controls'),
        ('Main program starts', 'Executes on the chosen execution kernel or sandbox'),
        ('Application becomes ready', 'Separate dependency checks and service evidence')
    ], 'This is a conceptual dependency path, not exact syscall ordering. Docker create is not identical to OCI create, and a returned object ID is not proof of HTTP readiness.'),
    'DK_RECOVERY': figure('Failure boundaries · different components have different lifetimes',
        grid(boundary('CLIENT / MANAGEMENT', box('CLI disconnects', 'A detached workload can continue')+box('Daemon unavailable', 'Management fails; survival depends on supported live-restore/runtime behavior')),
             boundary('RUNTIME / PROCESS', box('Main process exits', 'Task exit reported; policy may restart it')+box('Shim/runtime failure', 'Supervision or execution can be affected; inspect actual state')),
             boundary('HOST / STORAGE', box('Execution kernel stops', 'Processes cannot continue executing there')+box('Storage lost or inconsistent', 'Recover from designed persistence and verified backups'))),
        'Restart policy, live restore, replica replacement, and data recovery solve different problems. A healthy PID does not prove useful service or consistent data.'),
    'DK_BUILD': figure('BuildKit · graph evaluation and explicit output',
        box('Buildx selects builder + options', 'Driver and endpoint determine where BuildKit runs')+arrow()+box('Frontend → LLB graph → solver', 'Translate instructions; track dependencies; reuse eligible results', 'vm-control')+arrow('↓ required operations; independent branches may run concurrently')+
        twins(box('Source / filesystem operations', 'Fetch inputs and construct snapshots'),box('Execution workers', 'Run required build commands under worker configuration'))+arrow('↓ selected result and cache records')+
        grid(box('Load image', 'Make compatible output available in a selected Engine store'),box('Push image', 'Publish artifacts into a registry'),box('Other export / cache', 'Files, archives, or reusable build results')),
        'Build success does not imply every runtime daemon has the image. Cache reuse, artifact identity, build-secret scope, and final runtime policy are separate contracts.'),
}
