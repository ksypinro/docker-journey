"""Offline architecture and operation traces for Chapters 11 and 12."""
from container_diagrams import figure as base_figure, steps as base_steps, boundary, arrow
from vm_diagrams import box


def figure(kind, title, body, caption):
    return base_figure(title, body, caption).replace('diagram ct-figure', f'diagram ct-figure {kind}-figure')


def steps(kind, title, values, caption):
    return base_steps(title, values, caption).replace('diagram ct-figure', f'diagram ct-figure {kind}-figure')


def grid(*items):
    return '<div class="ct-grid">'+''.join(items)+'</div>'


def twins(*items):
    return '<div class="vm-twins">'+''.join(items)+'</div>'


NET_DIAGRAMS = {
    'NET_ARCHITECTURE': figure('net', 'Network architecture · configure once, carry traffic continuously', twins(
        boundary('CONTROL PATH', box('CLI / Compose → selected Engine', 'Network objects, attachment and publication requests')+arrow()+box('Driver + IPAM + resolver configuration', 'Allocate addresses; prepare connectivity and name records', 'vm-control')+arrow()+box('Runtime joins network context', 'Process inherits prepared interfaces and routes')),
        boundary('LIVE DATA PATH', box('Application socket', 'Connect, send, receive, accept')+arrow()+box('Execution kernel networking', 'Transport, route, interface, policy, optional translation', 'vm-control')+arrow()+box('Peer socket or external transport', 'Bridge peer, physical uplink, tunnel, or backend'))),
        'The Engine coordinates setup. Ordinary application traffic does not traverse the Docker API. Proxies, Desktop, and rootless backends add specific data-path components.'),
    'NET_BOUNDARIES': figure('net', 'Separate network contexts · shared execution infrastructure', twins(
        boundary('NAMESPACE A', box('Loopback A + socket ports A', '127.0.0.1:8080 belongs to A')+box('Interfaces + routes A', 'Endpoint attachments and next hops')),
        boundary('NAMESPACE B', box('Loopback B + socket ports B', '127.0.0.1:8080 belongs to B')+box('Interfaces + routes B', 'Independent configuration')))+arrow('↓ explicit interfaces, routes or proxies connect these contexts')+box('Shared Linux kernel and host capacity', 'Namespaces separate views; cgroups, credentials, and application identity are different controls', 'vm-hardware'),
        'Network separation does not create a separate filesystem, private NIC capacity, or separate kernel. Shared-network modes intentionally remove part of this separation.'),
    'NET_BRIDGE': figure('net', 'Bridge architecture · veth pairs connect separate namespaces', twins(
        boundary('JOURNEY NAMESPACE', box('Socket :8080', 'Application listener')+arrow()+box('eth interface → veth peer', 'Container-side endpoint')),
        boundary('DATABASE NAMESPACE', box('Socket :5432', 'Database listener')+arrow()+box('eth interface → veth peer', 'Container-side endpoint')))+arrow('↕ paired devices cross namespace boundaries')+
        boundary('HOST NETWORK CONTEXT', box('Host veth ports ↔ Linux bridge', 'MAC learning and layer-2 frame delivery', 'vm-control')+arrow('↓ off-subnet traffic when routing and policy allow')+box('Host routing / firewall → uplink', 'Gateway, forwarding, and optional source translation')),
        'Same-bridge traffic can remain inside the execution kernel. A physical NIC capture alone may not show it. Interface names and addresses are observed values.'),
    'NET_DNS': steps('net', 'Name resolution · a control answer precedes a connection', [
        ('Application asks for db', 'Resolver library uses the container’s configuration'),
        ('Network-scoped answer', 'Embedded DNS resolves eligible aliases; other queries use upstream paths'),
        ('Application selects an address', 'Address-family preference and caching can affect selection'),
        ('Connect and pool', 'A socket may outlive the DNS answer or a naming change')],
        'DNS does not proxy the SQL payload and does not certify readiness. Recreated endpoints require applications to reconnect and resolve appropriately.'),
    'NET_EASTWEST': steps('net', 'Internal database request · no host publication required', [
        ('Journey resolves db', 'Select database address and container port 5432'),
        ('Route in Journey namespace', 'Choose interface and next hop; resolve link-layer neighbor'),
        ('Veth → bridge → peer veth', 'Deliver between the attached endpoints'),
        ('Database socket accepts', 'TLS/authentication/query processing follow transport delivery'),
        ('Reply follows its route', 'Return traffic must also be permitted and deliverable')],
        'This is the conventional same-host bridge path. A host mapping such as 15432:5432 is a different entry point, not the destination used by this conversation.'),
    'NET_INGRESS': figure('net', 'Published ingress · distinguish host endpoint and container listener',
        box('Client → host address :18080', 'Local example binds publication to 127.0.0.1')+arrow('↓ publication implementation')+
        box('Translation / forwarding / optional proxy', 'Common Linux NAT path tracks connection tuples for return traffic', 'vm-control')+arrow('↓ destination container address :8080')+
        boundary('CONTAINER NETWORK NAMESPACE', box('Interface receives traffic', 'Route and policy must permit delivery')+arrow()+box('Application listens on reachable address :8080', 'Binding only container loopback does not serve this interface path')),
        'External and host-local traffic can traverse different hooks. Desktop and rootless add backend boundaries. EXPOSE neither creates this mapping nor starts the listener.'),
    'NET_FIREWALL': figure('net', 'Firewall reasoning · inspect the tuple at each enforcement point',
        box('Original flow', 'Client address:port → published host address:port')+arrow('↓ translation may change the destination before forwarding policy')+
        box('Forwarding policy', 'Evaluate current tuple, connection state, and original tuple when needed', 'vm-control')+arrow('↓ permit or reject/drop')+
        twins(box('Allowed delivery', 'Container interface → listener → application authorization'),box('Denied / missing response', 'Observe policy counters and the return path')),
        'Exact hooks and rule APIs depend on backend and traffic origin. iptables DOCKER-USER guidance must not be copied unchanged into an nftables design.'),
    'NET_SEGMENTATION': figure('net', 'Application topology · attachments define intended conversations',
        box('External client', 'HTTPS to deliberately published proxy endpoint')+arrow()+
        boundary('FRONTEND NETWORK', box('Reverse proxy', 'Also attached to application network'))+arrow('↓ proxy-to-app request')+
        boundary('APPLICATION NETWORK', box('Journey', 'Also attached to database network'))+arrow('↓ authenticated database request')+
        boundary('DATABASE NETWORK', box('PostgreSQL', 'No ordinary host publication in this design')),
        'A multi-network process can relay traffic in its own code. Segmentation reduces direct reachability; it does not replace authentication or control-plane access policy.'),
    'NET_OVERLAY': figure('net', 'Overlay transport · inner service traffic crosses an outer host network', twins(
        boundary('NODE A', box('Source container', 'Inner endpoint address and frame')+arrow()+box('VXLAN endpoint', 'Encapsulate inner frame in outer transport packet', 'vm-control')),
        boundary('NODE B', box('VXLAN endpoint', 'Decapsulate received outer packet', 'vm-control')+arrow()+box('Destination container', 'Deliver inner frame to target endpoint')))+arrow('↔ routed underlay connects node transport endpoints')+
        box('Outer network and distributed state', 'Host routes, transport policy, membership, endpoint discovery, MTU', 'vm-hardware'),
        'Overlay connectivity, service VIP selection, and ingress routing mesh are distinct layers. Encrypted application data transport requires the appropriate explicit configuration.'),
    'NET_UNDERLAY': figure('net', 'Underlay integration · two endpoint identity models', twins(
        boundary('MACVLAN', box('Container A: MAC A / IP A', 'Separate link-layer identity')+box('Container B: MAC B / IP B', 'Additional MAC appears through parent')+arrow()+box('Parent → LAN', 'Switch and cloud policy must accept the design', 'vm-control')),
        boundary('IPVLAN', box('Container A: IP A', 'Shares parent MAC model')+box('Container B: IP B', 'L2 or routed L3 design')+arrow()+box('Parent → underlay routing', 'Upstream reachability and IP coordination', 'vm-control'))),
        'Neither design automatically supplies bridge-style NAT isolation. Host-to-child communication and physical-network restrictions require driver-specific planning.'),
    'NET_PLATFORM': figure('net', 'Platform boundaries · locate the kernel and forwarding backend', grid(
        boundary('NATIVE LINUX', box('Host network stack', 'Execution kernel is the native Linux kernel')+arrow()+box('Bridge → container namespace', 'Native routing and firewall visibility')),
        boundary('DOCKER DESKTOP', box('Native OS backend', 'Host publication and traffic integration')+arrow()+box('Linux VM → container namespace', 'Bridge and execution kernel live inside VM')),
        boundary('ROOTLESS', box('User-scoped transport', 'RootlessKit / configured network backend')+arrow()+box('Nested network context', 'Authority and host-mode meaning differ'))),
        'A remote context adds a machine boundary: publication belongs to the daemon host. Do not interpret remote process IDs or interface names as local workstation objects.'),
    'NET_DIAGNOSIS': steps('net', 'Diagnose in layers · keep the caller and destination constant', [
        ('Locate caller', 'Context, namespace, backend, address family'),
        ('Resolve name', 'Actual answer and resolver path'),
        ('Inspect listener', 'Destination address, port, protocol, readiness'),
        ('Trace transport', 'Route, policy, translation, MTU and return traffic'),
        ('Verify identity', 'TLS trust, hostname, credentials and authorization'),
        ('Measure workload', 'Latency, pools, retransmissions and resource pressure')],
        'A successful test at one layer does not prove the next. Preserve the original failure and change one relevant variable at a time.'),
}

ST_DIAGRAMS = {
    'ST_ARCHITECTURE': figure('st', 'Storage architecture · mount preparation and live I/O', twins(
        boundary('CONTROL PATH', box('Image + runtime configuration', 'Root snapshot, mount declarations, identity')+arrow()+box('Engine + snapshotter / volume driver', 'Resolve resources and prepare mount inputs', 'vm-control')+arrow()+box('Runtime builds mount view', 'Apply mount options and start process')),
        boundary('DATA PATH', box('Application open / read / write / sync', 'Ordinary filesystem system calls')+arrow()+box('VFS + access checks + target filesystem', 'Resolve the mounted backing path', 'vm-control')+arrow()+box('Cache → device or storage service', 'Actual persistence and failure semantics'))),
        'The Docker API prepares storage; it is not normally the per-write transport. Remote or userspace filesystems can introduce additional data-path servers.'),
    'ST_BOUNDARIES': figure('st', 'Private views can expose shared data', twins(
        boundary('MOUNT NAMESPACE A', box('Root filesystem A', 'Own writable container state')+box('/data → shared volume', 'Read-write attachment', 'vm-control')),
        boundary('MOUNT NAMESPACE B', box('Root filesystem B', 'Different writable container state')+box('/reports → same shared volume', 'Read-only attachment', 'vm-control')))+arrow('↓ distinct paths refer to common backing objects')+
        box('Shared backing filesystem', 'A’s permitted writes can become visible to B; B cannot write through its read-only attachment', 'vm-hardware'),
        'Namespace separation is a view boundary. Ownership, read-only flags, resource limits, and recovery are independent properties.'),
    'ST_LOOKUP': steps('st', 'Open a file · from a pathname to a live reference', [
        ('Resolve /data/message', 'Start from process filesystem context and traverse directories'),
        ('Cross the /data mount', 'Select the volume or other backing filesystem'),
        ('Check access', 'Credentials, traversal, mode/ACL, mount flags and security policy'),
        ('Return a descriptor', 'Open file description refers to the selected object'),
        ('Read or write through descriptor', 'Later renaming does not automatically retarget this reference')],
        'A pathname, a directory entry, an inode, and an open file descriptor are related but different concepts. This distinction explains stale config handles and deleted-open logs.'),
    'ST_COW': figure('st', 'Two write destinations · root overlay versus mounted data', twins(
        boundary('UNMOUNTED ROOT PATH', box('Read image-backed file', 'May resolve to shared lower content')+arrow('↓ first modifying operation')+box('Writable upper state', 'Copy-up or backend-specific preparation', 'vm-control')+arrow()+box('Container lifecycle', 'Discarded with this container’s root state')),
        boundary('EXPLICIT /DATA MOUNT', box('Resolve through /data', 'Mount overrides that subtree')+arrow()+box('Volume backend', 'Write via its filesystem; bypass root upper path', 'vm-control')+arrow()+box('Independent data lifecycle', 'Retained according to volume and backend policy'))),
        'Overlay is one implementation. Other snapshotters differ. Neither destination alone guarantees synchronized writes, redundancy, or a usable backup.'),
    'ST_LIFECYCLE': figure('st', 'Replacement · separate software identity from data identity',
        twins(box('Container A', 'Image + private writable root + attachment to volume V'),box('Volume V', 'Persistent application files; separate managed object', 'vm-control'))+arrow('↓ remove A; retain V under the intended lifecycle policy')+
        twins(box('Container B', 'Fresh root from selected image + attachment to V'),box('Same volume V', 'Existing contents remain; no automatic schema migration', 'vm-control')),
        'A retained volume survives this container replacement. Deleting V, losing its host/backend, or corrupting its contents are different failures that need separate protection.'),
    'ST_MOUNT_VISIBILITY': figure('st', 'Mount visibility · hiding is not merging or upgrading', grid(
        boundary('IMAGE PATH', box('/app/default.conf', 'Packaged initial bytes')+box('/app/program', 'Packaged executable')),
        boundary('RUNTIME MOUNT', box('/app → supplied tree', 'Bind source or volume contents', 'vm-control')+box('Lookup follows mount', 'Underlying image entries are obscured')),
        boundary('INITIALIZATION POLICY', box('Empty volume', 'May receive destination content unless nocopy')+box('Existing volume', 'Retains state; needs deliberate migrations'))),
        'Bind mounts do not automatically merge image files. Volume initial population is a specific operation, not continuous synchronization with future images.'),
    'ST_BACKENDS': figure('st', 'One container path · several possible storage architectures',
        box('Application → /data', 'Same pathname can hide very different operational contracts', 'vm-control')+arrow()+grid(
        boundary('LOCAL FILESYSTEM', box('VFS → local FS → device', 'Host capacity and device failure domain')),
        boundary('NETWORK FILESYSTEM', box('Client → network → server', 'Protocol, caching, locks and server availability')),
        boundary('BLOCK-BACKED FILESYSTEM', box('Filesystem → attached block device', 'Attachment ownership and coordinated writers required')))+arrow('Separate alternative: change the application storage interface')+
        box('Object API / database service', 'Service credentials and API semantics; not automatically a POSIX mount', 'vm-hardware'),
        'A driver establishes access. It does not make every backend equally durable, fast, or safe for simultaneous writers.'),
    'ST_IDENTITY': steps('st', 'Permission decision · numeric identities cross mapping boundaries', [
        ('Process identity', 'Effective UID/GID, supplementary groups and capabilities'),
        ('User-namespace mapping', 'Container-visible IDs map to execution-host identities'),
        ('Path and mount checks', 'Parent traversal, read-only state, object owner/mode/ACL'),
        ('Mandatory and backend policy', 'SELinux/AppArmor and remote-server authorization as applicable'),
        ('Allow or return an error', 'Fix the specific mismatch instead of granting broad access')],
        'The same username in two environments need not identify the same principal. Rootless authority, remapped IDs, and remote-server policy must be diagnosed explicitly.'),
    'ST_DURABILITY': figure('st', 'Write completion · several buffers before a recovery promise',
        box('Application buffer', 'Library may not have issued a write yet')+arrow('↓ write system call')+
        box('Kernel page cache', 'Buffered write can return before media persistence', 'vm-control')+arrow('↓ writeback / synchronization request')+
        box('Filesystem + device or server', 'Ordering, metadata, caches and error reporting')+arrow('↓ verified storage contract')+
        box('Durable state under a defined failure model', 'File sync and directory sync have distinct roles; host-loss protection is additional', 'vm-hardware'),
        'Successful write, successful sync, committed database transaction, and recoverable off-host backup are different statements. Check errors and the guarantees of the actual backend.'),
    'ST_BACKUP': steps('st', 'Backup pipeline · consistency before transport', [
        ('Identify authoritative state', 'Data, metadata, schema, globals, keys and configuration'),
        ('Obtain consistent input', 'Database-aware backup, stopped writers, or coordinated snapshot'),
        ('Transfer and retain', 'Independent protection, access control, integrity and retention'),
        ('Restore into a fresh target', 'Compatible software, identity, permissions and dependencies'),
        ('Verify application behavior', 'Queries, checksums, completeness, measured recovery time')],
        'An archive command finishing is only one intermediate event. A backup is useful when a tested restore meets the required recovery objective.'),
    'ST_RECOVERY': figure('st', 'Recovery architecture · availability and historical recovery differ', twins(
        boundary('LIVE SERVICE PATH', box('Primary data', 'Current acknowledged application state')+arrow('↓ replication under documented policy')+box('Replica', 'May improve availability and reduce loss windows', 'vm-control')+box('Shared risk', 'Bad writes and deletions can replicate')),
        boundary('HISTORICAL RECOVERY PATH', box('Retained consistent recovery points', 'Independent credentials and failure domains')+arrow('↓ restore + verify')+box('Fresh recovery target', 'Known compatible application and schema', 'vm-control')+box('Measured result', 'RPO, RTO and business-data checks'))),
        'A snapshot on the failed device is not independent protection. Multi-volume snapshots need a consistency contract, and replication does not replace retained recovery points.'),
    'ST_DIAGNOSIS': steps('st', 'Storage diagnosis · find the boundary that returned the error', [
        ('Capture exact failure', 'Operation, error code, path and timing'),
        ('Resolve actual mount', 'Type, source, destination, options and namespace'),
        ('Check authority', 'Numeric IDs, mapping, traversal, labels and backend policy'),
        ('Check resources', 'Blocks, inodes, quota, memory and open references'),
        ('Check persistence path', 'Filesystem/device/server errors, sync latency and recovery evidence')],
        'Do not change ownership or delete data before identifying the true mount source. A container path can refer to host files, shared volumes, or remote storage.'),
}
