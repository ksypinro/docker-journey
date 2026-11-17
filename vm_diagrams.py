"""Accessible, self-contained architecture figures for Chapter 5."""
from html import escape


def box(title, detail, kind=''):
    return f'<div class="vm-box {kind}"><strong>{escape(title)}</strong><span>{escape(detail)}</span></div>'


def path_figure(title, steps, caption):
    return f'<figure class="diagram vm-figure"><p class="vm-diagram-title">{escape(title)}</p><div class="vm-path">' + ''.join(box(a,b) for a,b in steps) + f'</div><figcaption>{escape(caption)}</figcaption></figure>'


VM_DIAGRAMS = {
    'VM_COMPONENTS': '<figure class="diagram vm-figure"><p class="vm-diagram-title">A general-purpose VM · responsibility map</p><div class="vm-twins"><div class="vm-boundary"><p class="eyebrow">GUEST A</p>' + box('Journey application', 'Guest processes, files, and sockets') + box('Guest kernel', 'Scheduler · page tables · filesystems · network stack') + box('Virtual hardware view', 'vCPU · RAM · NIC · disk · timers') + '</div><div class="vm-boundary"><p class="eyebrow">GUEST B</p>' + box('Another application', 'Independent guest OS environment') + box('Another guest kernel', 'Its own processes, users, and mounts') + box('Virtual hardware view', 'Separate state and assigned resources') + '</div></div><div class="vm-arrow">↕ controlled execution, mappings, and I/O ↕</div><div class="vm-twins">' + box('VMM + I/O backends', 'Device behavior · disk/network operations · lifecycle', 'vm-control') + box('Hypervisor / kernel virtualization', 'Guest execution · outer memory controls · interrupts', 'vm-control') + '</div><div class="vm-arrow">↕ hardware enforcement + host policy ↕</div>' + box('Physical CPU · MMU · IOMMU · RAM · NICs · storage', 'Shared physical capacity; access is mediated or explicitly assigned', 'vm-hardware') + '<div class="vm-management">Management plane → configuration, identities, resources, and lifecycle for the layers above</div><figcaption>A conceptual map, not a universal process layout. KVM/QEMU, Hyper-V, and Xen distribute backend and management responsibilities differently.</figcaption></figure>',
    'VM_CPU': path_figure('CPU path · a syscall is not automatically a VM exit', [
        ('Guest application', 'Ordinary instructions execute in the guest context'),
        ('Guest kernel', 'A syscall enters the guest OS'),
        ('Controlled guest execution', 'CPU executes until an intercepted event or required exit'),
        ('Hypervisor / VMM handling', 'Handle the reason, update state, then re-enter')
    ], 'A guest syscall may complete without a userspace VMM round trip. This is a control-flow model; not every operation traverses every box.'),
    'VM_MEMORY': '<figure class="diagram vm-figure"><p class="vm-diagram-title">Memory isolation · the guest controls only the inner mapping</p><div class="vm-path">' + box('Guest virtual address', 'Named by the application') + box('Guest physical address', 'Guest page tables define stage 1') + box('Host physical address', 'Outer mappings define permitted backing') + '</div><div class="vm-twins vm-map-notes">' + box('Guest kernel owns its page tables', 'Separates processes and permissions inside the guest') + box('Virtualization layer owns the outer mapping', 'Stops a guest from reaching unassigned host/peer memory', 'vm-control') + '</div><figcaption>GVA → GPA → HPA is the conceptual CPU translation path. EPT/NPT/stage-2 machinery and translation caches implement supported paths; host virtual backing addresses are a separate management relationship.</figcaption></figure>',
    'VM_VIRTIO': path_figure('Paravirtual I/O · cooperate through a defined device protocol', [
        ('Guest driver', 'Prepare request buffers and descriptors'),
        ('Virtqueue', 'Expose work through permitted shared-memory structures'),
        ('Backend', 'Validate request, then perform host-side I/O'),
        ('Completion', 'Publish result; notify or allow polling')
    ], 'The backend can live in a VMM, a kernel data path, or a separate userspace service. Shared descriptors are an interface to validate, not unrestricted host-memory authority.'),
    'VM_NETWORK': '<figure class="diagram vm-figure"><p class="vm-diagram-title">Host browser → Journey inside the guest</p><div class="vm-boundary"><p class="eyebrow">PHYSICAL HOST</p>' + box('Browser → 127.0.0.1:8080', 'Host-local connection endpoint') + '<div class="vm-arrow">↓ explicit forwarding rule or proxy</div>' + box('Network backend / switch / routing', 'Chosen topology and policy; implementation varies', 'vm-control') + '<div class="vm-boundary vm-guest-nested"><p class="eyebrow">LINUX GUEST</p>' + box('Virtual NIC → guest TCP/IP stack', 'Illustrative guest address: 192.168.122.50') + '<div class="vm-arrow">↓ guest firewall + socket lookup</div>' + box('Journey listens on 0.0.0.0:8080', 'Guest-local address/port binding') + '</div></div><figcaption>The same port number appears in two different network stacks. The mapping is explicit, and host/guest firewalls can independently affect the path.</figcaption></figure>',
    'VM_STORAGE': path_figure('Storage path · files in the guest, backing resources on the host', [
        ('Application write', 'Guest filename and process identity'),
        ('Guest filesystem', 'Permissions · metadata · page cache'),
        ('Virtual block device', 'Offsets, data buffers, and flush requests'),
        ('Host backend + storage', 'Image file, block device, or remote volume')
    ], 'Ordinary virtual block I/O does not require the backend to interpret the application filename. Durability depends on the complete flush/cache/storage chain.'),
    'VM_DOCKER': '<figure class="diagram vm-figure"><p class="vm-diagram-title">Docker inside a VM · layered isolation</p><div class="vm-boundary"><p class="eyebrow">PHYSICAL HOST / DESKTOP</p><div class="vm-boundary vm-guest-nested"><p class="eyebrow">LINUX VM / BACKEND</p><div class="vm-twins">' + box('Container A', 'Image userspace + processes') + box('Container B', 'Image userspace + processes') + '</div>' + box('Shared Linux guest kernel', 'Namespaces · cgroups · security controls', 'vm-control') + box('Guest virtual hardware', 'vCPU · RAM · network · disk') + '</div>' + box('Outer VMM / hypervisor + physical hardware', 'VM execution and resource boundary', 'vm-hardware') + '</div><figcaption>Containers share the guest kernel. The VM uses the outer virtualization boundary. Host-file sharing and port forwarding intentionally cross selected layers.</figcaption></figure>',
}
