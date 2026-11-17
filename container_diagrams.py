"""Self-contained component and isolation diagrams for Chapter 6."""
from html import escape
from vm_diagrams import box, path_figure


def figure(title, body, caption):
    return '<figure class="diagram ct-figure"><p class="vm-diagram-title">'+escape(title)+'</p>'+body+'<figcaption>'+escape(caption)+'</figcaption></figure>'


def arrow(label='↓'):
    return '<div class="vm-arrow">'+escape(label)+'</div>'


def boundary(label, body):
    return '<div class="vm-boundary"><p class="eyebrow">'+escape(label)+'</p>'+body+'</div>'


def steps(title, values, caption):
    return path_figure(title, values, caption).replace('vm-figure', 'ct-figure')


CT_DIAGRAMS = {
    'CT_FAMILIES': figure('Execution families · follow the application’s OS interface', '<div class="ct-grid">'+
        boundary('NATIVE PROCESS', box('Application', 'Image userspace')+arrow('↓ system calls')+box('Shared Linux kernel', 'Namespaces + cgroups + policies', 'vm-control'))+
        boundary('USERSPACE-KERNEL SANDBOX', box('Application', 'Supported OS interface')+arrow('↓ sandbox mediation')+box('Userspace kernel', 'Constrained host interactions', 'vm-control')+arrow('↓')+box('Host kernel', 'Outer execution environment'))+
        boundary('VM-BACKED SANDBOX', box('Application', 'Container workflow')+arrow('↓ system calls')+box('Guest kernel', 'VM/sandbox scope', 'vm-control')+arrow('↓ virtual hardware boundary')+box('VMM + host', 'Physical resources'))+
        '</div>', 'Rootless changes authority within a shared-kernel design. Desktop can place multiple ordinary containers inside one Linux VM. These are different architectural axes.'),
    'CT_OVERVIEW': figure('The whole system · three paths with different jobs',
        '<div class="ct-grid">'+
        boundary('BUILD & DISTRIBUTE', box('Source + recipe', 'Explicit build inputs')+arrow()+box('Buildx → BuildKit', 'Build graph, cache, exports')+arrow()+box('Image ↔ registry', 'Manifest, config, layer blobs'))+
        boundary('CONTROL & LIFECYCLE', box('CLI / Compose', 'Select context → Engine API')+arrow()+box('dockerd', 'Objects, policy, network/storage coordination')+arrow()+box('containerd → shim → runtime', 'Task lifecycle and environment setup'))+
        boundary('RUNNING APPLICATION', box('Journey processes', 'Threads, descriptors, virtual memory')+arrow('↓ system calls')+box('Shared Linux kernel', 'Namespace views, resource accounting, authority checks', 'vm-control')+arrow('↓ allowed operations')+box('Files · sockets · devices', 'Configured access to real resources'))+
        '</div><div class="vm-management">Image data supplies the root filesystem. Control components configure execution. Ordinary application syscalls do not traverse the Docker API.</div>',
        'Simplified responsibility map for a conventional Linux runtime. Storage services and runtime grouping vary by Engine configuration; build and runtime targets may be different machines.'),
    'CT_STARTUP': steps('Creation path · prepare the boundary before application execution', [
        ('Resolve inputs', 'Target daemon + image content + runtime overrides'),
        ('Prepare resources', 'Root snapshot, mounts, network attachments'),
        ('Construct process context', 'Namespace memberships and cgroup placement'),
        ('Apply execution policy', 'Credentials, capabilities, seccomp, mandatory policy'),
        ('Execute and supervise', 'Start command; track streams and exit'),
        ('Check readiness', 'Application can satisfy its service contract')
    ], 'Conceptual dependencies, not a literal syscall ordering. Runtime implementations coordinate setup across processes and must handle partial failure safely.'),
    'CT_NAMESPACES': figure('One process · several independent views',
        box('Journey task', 'Kernel tracks execution, credentials, memory, descriptors, and resource membership', 'vm-control')+arrow('↓ references to selected namespace instances')+
        '<div class="ct-grid ct-four">'+''.join(box(a,b) for a,b in [
            ('PID', 'Process identifiers and hierarchy'), ('Mount', 'Filesystem mount topology'),
            ('Network', 'Interfaces, routes, sockets/ports'), ('User', 'UID/GID maps and scoped privilege'),
            ('UTS', 'Hostname and NIS domain name'), ('IPC', 'System V IPC and POSIX message queues'),
            ('Cgroup', 'Presented hierarchy root/path'), ('Time', 'Selected monotonic/boot clock offsets')])+ '</div>'+
        '<div class="vm-management">Separate mechanisms: cgroup controllers limit resources; credentials and security policies constrain authority. Namespace membership does not replace either.</div>',
        'A runtime may create, reuse, or join namespaces. Different containers can intentionally share selected views; not all namespace types are newly created by default.'),
    'CT_STORAGE': figure('Filesystem view · shared image content, selected writable destinations',
        '<div class="vm-twins">'+boundary('CONTAINER A', box('Merged root /', 'Image-backed view with its own writable snapshot')+box('/data → shared volume', 'Explicitly attached data storage', 'vm-control'))+
        boundary('CONTAINER B', box('Merged root /', 'A different writable snapshot')+box('/data → shared volume', 'The same intentionally shared data', 'vm-control'))+'</div>'+arrow('↓ root views can reuse immutable data; volume mounts bypass root snapshots')+
        box('Read-only image data', 'Common lower content with per-container changes layered above')+box('Volume backend', 'Separate lifecycle; access and concurrency require policy', 'vm-hardware'),
        'Conceptual overlay/snapshot model. OverlayFS copy-up and deletion markers preserve lower image data; actual storage backends vary. A private mount topology can still expose shared files.'),
    'CT_NETWORK': figure('Network path · host publishing and internal service traffic',
        boundary('LINUX EXECUTION HOST', box('Host browser → 127.0.0.1:18080', 'Explicitly published host endpoint')+arrow('↓ mapping / forwarding implementation')+box('Host networking + user-defined bridge', 'Routing, filtering, optional NAT/proxy, veth attachments', 'vm-control')+arrow('↓ endpoint delivery')+
            '<div class="vm-twins">'+boundary('JOURNEY NET NAMESPACE', box('Interface → socket', 'App listens on 0.0.0.0:8080')+box('Private loopback', '127.0.0.1 refers to this namespace'))+
            boundary('DATABASE NET NAMESPACE', box('Interface → socket', 'Database listens on port 5432')+box('Private loopback', 'Separate from Journey’s loopback'))+'</div>'+
            '<div class="vm-management">Journey → DNS resolves db → bridge/veth path → database:5432. This internal connection needs no published database host port.</div>'),
        'A common rootful Linux bridge configuration. Desktop, rootless, direct routing, and alternative network drivers can use different forwarding paths.'),
    'CT_IDENTITY': steps('Identity translation · container root need not be host root', [
        ('Inside user namespace', 'Illustrative UID 0'),
        ('Mapping policy', 'Example range: 0 → 100000, length 65536'),
        ('Outside identity', 'Illustrative host UID 100000'),
        ('Resource permission check', 'Credentials + mappings + filesystem/security policy')
    ], 'This is an illustrative mapping, not a Docker default. Rootful, userns-remap, rootless, and non-root application configurations have different daemon and workload authority.'),
    'CT_RESOURCES': figure('Cgroup hierarchy · children cannot override ancestor constraints',
        boundary('HOST / ANCESTOR RESOURCE POLICY', box('Available resources and controller delegation', 'Host capacity constrains every descendant', 'vm-hardware')+arrow()+
            '<div class="vm-twins">'+boundary('JOURNEY GROUP', box('CPU policy', 'Quota / weight / allowed CPUs')+box('Memory and tasks', 'Accounting, limits, pressure'))+
            boundary('WORKER GROUP', box('CPU policy', 'A separate configured budget')+box('Memory and tasks', 'A separate configured ceiling'))+'</div>')+
        '<div class="vm-management">Quota ≠ dedicated core. Memory accounting ≠ address-space isolation. PID namespace ≠ task-count limit.</div>',
        'The hierarchy is simplified. systemd, Engine, and rootless delegation determine actual paths; a cgroup namespace may hide ancestor path names without removing their limits.'),
    'CT_SECURITY': figure('Authority checks · complementary constraints, not interchangeable flags',
        box('Requested operation', 'Example: open a file, administer an interface, create a process', 'vm-control')+arrow('↓ evaluated in the caller’s context')+
        '<div class="vm-twins">'+''.join(box(a,b) for a,b in [
            ('Resource view', 'Namespace and mount context determine the reachable object'),
            ('Credentials + capabilities', 'UID/GID, ACLs, and specific privileged authority'),
            ('Seccomp', 'Syscall and supported argument-level policy'),
            ('Mandatory security policy', 'AppArmor/SELinux decisions under host policy')])+'</div>'+arrow('↓ all applicable requirements must be satisfied')+
        box('Allowed operation or denial', 'A permitted descriptor or mount remains an intentional channel', 'vm-hardware'),
        'Conceptual enforcement dimensions, not a fixed kernel hook order. These controls do not encrypt data, reserve hardware, or make allowed syscalls immune to vulnerabilities.'),
    'CT_DESKTOP': figure('Desktop / VM deployment · identify which “host” you mean',
        boundary('PHYSICAL DESKTOP', box('Browser + source files + CLI', 'Desktop paths and localhost')+arrow('↓ explicit file sharing, API access, and port forwarding')+
            boundary('LINUX BACKEND / EXECUTION HOST', '<div class="vm-twins">'+box('Journey container', 'Own selected namespaces + runtime policy')+box('Database container', 'Own selected namespaces + runtime policy')+'</div>'+box('Shared Linux guest kernel', 'Enforces container views, accounting, and authority', 'vm-control')+box('Backend storage and networking', 'Volumes, virtual disk, bridges/endpoints'))+arrow('↓ outer VM/backend boundary')+box('Virtualization + physical resources', 'Separate from the inner container boundary', 'vm-hardware')),
        'Container inspection uses the Linux execution host. The physical desktop may run another OS; backend file sharing and forwarding add their own paths and failure modes.'),
}
