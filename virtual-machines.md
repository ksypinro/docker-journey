A virtual machine is an engineered execution environment that lets a guest operating system behave as though it controls a machine, while another layer retains authority over the actual resources. To understand a VM, follow two questions: **what does the guest believe it owns, and which component enforces the real boundary?**

This chapter follows Journey, our web application, into a Linux VM. We examine the principal architectural families and the complete resource path: CPU execution, memory, devices, network, disks, shared directories, identities, and lifecycle. Concrete internals use Linux/KVM/QEMU as a reference stack, with comparisons to Hyper-V, Xen, hosted desktop virtualization, Arm virtualization, and microVMs. Implementation details vary; a mechanism described for one stack is not automatically present in every product.

{{VM_OUTLINE}}

## 5.1 · What isolation actually promises

Isolation means that one workload cannot access or change another workload's resources except through explicitly permitted interfaces. It is not one switch. A VM may have private memory mappings but an intentionally shared filesystem; a private guest kernel but unrestricted access to a production network. Evaluate each resource independently.

Four properties are easy to confuse. **Visibility** determines which objects a guest can discover. **Authority** determines which operations it can perform. **Capacity** determines how much resource it can consume. **Failure containment** determines which other workloads a crash or overload affects. A private IP address is not a CPU limit, and a vCPU allocation is not a guarantee against storage failure.

| Resource or state | Guest's view | Typical enforcement | What can still be shared |
| --- | --- | --- | --- |
| CPU execution | Own registers and virtual CPUs | Virtualization controls, saved execution state, scheduling | Physical cores, caches, execution bandwidth |
| Memory | Own physical-address space | Second-stage translation or shadow mappings | Physical DRAM hardware, bandwidth, explicitly shared pages |
| Kernel and processes | Own OS, process IDs, scheduler | Separate guest kernel executed under the VMM | Host controls the VM; applications inside one guest share its kernel |
| Network | Own NICs, IPs, routes, sockets | Virtual-device assignment plus switch/router/firewall policy | L2 segments, uplinks, DNS, external services |
| Filesystem | Own mounts, paths, users, permissions | Guest kernel and assigned virtual disks | Backing storage hardware, explicitly exported directories |
| Device DMA | A device-visible address space | IOMMU mappings and device-assignment policy | Device hardware, firmware, buses, supported shared functions |
| Time and interrupts | Virtual timers and interrupt controller | VMM/hypervisor state and injection rules | Real elapsed time, host scheduling delays |
| Administration | Guest root or Administrator | Guest privilege model, hypervisor boundary | Management APIs may grant authority over multiple guests |

An ordinary VM primarily protects the host and sibling guests from guest actions. It does not normally protect guest data from an authorized host administrator who can inspect memory or attach disks. Confidential-computing architectures change parts of that trust model; they do not make every channel private or guarantee availability.

**Reasoning example:** Journey and a second app each listen on `0.0.0.0:8080` inside different VMs. Their separate guest network stacks permit this. If both request the same host forwarding endpoint `127.0.0.1:8080`, the conflict returns at the host layer. Isolation relocates a namespace; it does not remove the need to allocate shared endpoints.

## 5.2 · Classify architectures along independent axes

Textbook labels become confusing when used as if they describe the same design choice. Classify a system along several axes instead:

| Axis | Main choices | What the choice explains |
| --- | --- | --- |
| Placement of virtualization control | Type 1 / bare-metal; Type 2 / hosted; kernel-integrated arrangements | Where the trusted execution and resource-control layers live |
| CPU execution strategy | Hardware-assisted execution; software interpretation/dynamic translation | How guest instructions execute |
| Guest cooperation | Unmodified hardware-oriented guest; paravirtualized interfaces | Whether the guest explicitly collaborates with the virtualization layer |
| Device path | Emulated device; paravirtual device; assigned hardware | How network/storage/device requests reach a backend |
| Machine shape | General-purpose VM; microVM; specialized appliance | Which virtual hardware and boot facilities are exposed |
| Nesting | Single-level; nested hypervisors | Whether a guest itself hosts guests |
| Trust model | Conventional VM; confidential VM | Whether the host is trusted with guest memory/state |

One deployment can be hardware-assisted, use virtio paravirtualized devices, run a minimal microVM, and use a Linux/KVM host simultaneously. “Paravirtualized I/O” does not imply that every CPU instruction is implemented through a hypercall. “Full virtualization” does not mean every instruction is interpreted in software.

**Full-system emulation** can model an entire machine, including a foreign CPU architecture. **Process-level emulation**, such as executing a foreign userspace binary through a translator, is different: it need not supply a guest kernel at all. These are useful tools for compatibility testing, but their boundaries must not be casually equated.

The broad families below cover the important design patterns for web development and contemporary server virtualization. They are not an inventory of every historical hypervisor or processor architecture. QEMU's [system introduction](https://www.qemu.org/docs/master/system/introduction.html) illustrates why accelerator, target CPU, and machine/device model must be considered separately.

## 5.3 · The component map: who does what?

{{VM_COMPONENTS}}

| Component | Role | What it does not automatically provide |
| --- | --- | --- |
| Physical CPU and virtualization extensions | Execute guest code under controlled entry/exit and privilege rules | A complete VM management platform |
| MMU and translation caches | Translate addresses and enforce memory permissions | DMA isolation for arbitrary hardware devices |
| IOMMU | Translate/restrict supported device DMA requests | General guest filesystem permissions |
| Hypervisor / kernel virtualization subsystem | Control vCPU state, memory mappings, interrupts, and privileged operations | Every device backend or cloud API |
| Userspace VMM / device model | Construct the virtual machine and service selected device requests | Independent security if granted unrestricted host access |
| vCPU | Guest-visible processor state and schedulable execution context | A permanently dedicated physical core unless configured that way |
| Guest RAM backing | Host resources assigned to guest memory | A separate physical memory module per VM |
| Virtual firmware / boot configuration | Establish the guest's initial boot environment | A full running guest OS |
| Virtual devices and guest drivers | Exchange network, storage, console, and other I/O | Automatic policy on where packets or files may go |
| Host device backends and drivers | Perform actual host I/O | Guest application correctness |
| Guest kernel | Manage guest processes, filesystems, sockets, and its own permissions | Authority over arbitrary host resources |
| Guest agent / integration tools | Cooperate with management for selected operations | A mandatory component of basic CPU virtualization |
| Management layer, such as libvirt | Define, start, stop, inspect, and coordinate VMs | Execution of every ordinary guest instruction |
| Provisioning system | Configure the guest after or during boot | A guarantee of runtime isolation or application readiness |

“Hypervisor” and “VMM” are sometimes used interchangeably. Here, **VMM** emphasizes the software constructing and operating a virtual machine; **hypervisor** emphasizes the privileged layer enforcing execution/resource rules. In some products they are packaged together. In KVM/QEMU, understanding their division is especially useful.

The management interface is part of the security boundary. An operator able to replace a VM's disk, change boot parameters, read its console, or attach an additional NIC has substantial authority even without a guest login. Protecting guest SSH while leaving the management socket exposed protects the wrong door.

## 5.4 · Type 1 architecture: a hypervisor beneath guests

A Type 1 design places the hypervisor at the hardware-facing virtualization layer. Guest operating systems execute above it. Administrative functions and device backends may still live in a privileged operating-system partition or service domain; “bare metal” does not mean “there is no management OS anywhere.”

```text
Application guests               Management / service partition
guest OS A    guest OS B         control tools + selected drivers
      \          |                         /
          hardware-facing hypervisor
                     |
             CPU, memory, devices
```

**Xen-style design.** Xen separates the hypervisor from domains. A conventional deployment uses a privileged control domain, often called dom0, to run management tools and commonly device backends. Other domains host workloads. Guest frontends and backends can communicate through controlled shared-memory and notification mechanisms. Driver-domain arrangements can move selected backends out of the main control domain. See the [Xen architecture overview](https://xenproject.org/projects/hypervisor/).

**Hyper-V-style design.** Hyper-V uses a root/parent partition for the management stack and substantial device access, with child partitions for guest workloads. Synthetic I/O uses guest-side consumers and parent-side providers connected through VMBus. The hypervisor governs partition isolation; the visible Windows management environment does not turn the architecture into a simple “VM app on top of Windows” model. See [Microsoft's Hyper-V architecture](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/architecture).

**Advantages:** centralized hardware/resource control, a design oriented toward multiple guests, and opportunities to separate management or driver services from workload kernels. **Tradeoffs:** privileged management partitions and backend code remain important trusted components; hardware/driver support and operational tooling matter as much as the category label.

Do not infer that all Type 1 systems have identical scheduling, live-migration, storage, or security behavior. A compact hypervisor with a powerful service domain and a more integrated hypervisor distribute responsibilities differently. Draw the actual trusted components before comparing them.

## 5.5 · Type 2 and hosted desktop architectures

In a classic hosted design, a virtualization application runs within a general-purpose host OS and uses host services for files, scheduling, display, and devices. It may include a privileged kernel component or use an operating-system virtualization API. Its user interface is only the visible part of the implementation.

```text
Guest application → guest OS → virtual devices
                                  ↓
                  hosted VMM / device backends
                                  ↓
          host OS services + virtualization facilities
                                  ↓
                       physical hardware
```

This arrangement integrates naturally with a developer's desktop: VM windows, shared folders, clipboard integration, USB redirection, and host-local networking. It is useful for trying another OS or reproducing a Linux environment without replacing the host.

The convenience features are also explicit crossing points. A shared clipboard transfers data between environments. A writable shared directory exposes selected host files. A USB device assigned to a guest changes who can interact with that device. Those connections should appear in the architecture diagram rather than being hidden behind the word “isolated.”

Hardware-assisted desktop virtualization can execute compatible guest instructions directly on the CPU under virtualization controls. Hosted does not imply that every instruction is interpreted. QEMU, for example, supports platform accelerators such as KVM, Apple's Hypervisor Framework, and Windows Hypervisor Platform, as well as software translation; available combinations depend on host and target. See [QEMU accelerators](https://www.qemu.org/docs/master/system/introduction.html).

**Advantages:** convenient lifecycle management, easy access to existing host storage and peripherals, and a familiar desktop workflow. **Costs:** contention with interactive host tasks, additional integration layers, and dependence on host configuration. A host sleep, disk-space shortage, or update can interrupt the guest.

For analysis, ask which layer actually enters guest CPU execution, which process parses guest device requests, and which host files that process can open. Those answers explain the boundary more precisely than the appearance of a desktop VM window.

## 5.6 · KVM, QEMU, and libvirt: trace VM creation

KVM is Linux's kernel virtualization facility. QEMU can provide the userspace machine model and use KVM to execute compatible guest code with hardware assistance. libvirt is a management layer that can configure and operate QEMU/KVM VMs. None of these names is a synonym for the entire stack.

A simplified creation sequence is:

1. A management tool receives a VM definition: CPU model, memory size, disks, network interfaces, firmware/boot inputs, and policy.
2. It prepares access to the necessary host resources and starts a suitably constrained VMM process.
3. The VMM opens `/dev/kvm`, checks capabilities, and creates a VM object through the KVM API.
4. It establishes guest memory backing and registers guest-physical memory regions.
5. It creates vCPU objects, sets initial execution state, configures devices/interrupt infrastructure, and prepares boot data.
6. vCPU execution threads enter the kernel through the run interface. The kernel and processor run the guest until a relevant exit or scheduling event requires handling.
7. The guest boots, initializes its own OS, and eventually starts Journey. A separate readiness check decides whether Journey can serve traffic.

The [KVM API](https://docs.kernel.org/virt/kvm/api.html) exposes system, VM, vCPU, and device handles using file descriptors and ioctls. Exact setup calls and responsibility splits depend on architecture and features. The sequence above explains the control flow rather than serving as a complete low-level implementation recipe.

QEMU normally has host threads representing vCPU execution plus threads or event loops for I/O and other work. A VM is therefore visible to the host as one or more processes/threads and associated resources; it is not outside the host's accounting. The guest's processes are scheduled by its own kernel inside that environment.

**Why KVM complicates the Type 1/Type 2 shorthand:** Linux supplies both ordinary host services and kernel-level virtualization control. QEMU is userspace, but compatible guest instructions need not be software-emulated. Describing the actual layers is more informative than concluding that a userspace executable makes the entire design a simple interpreter.

## 5.7 · CPU strategies: direct execution, traps, and translation

The virtualization layer must allow useful guest computation while retaining control over operations that affect the machine. There are several ways to accomplish this.

**Hardware-assisted virtualization:** the CPU exposes controls for entering guest execution, maintaining guest state, and returning control on selected events. Most ordinary compatible guest arithmetic and loads/stores can execute on hardware. Privileged state changes, device accesses, or configured intercepts may require intervention.

**Trap-and-emulate:** when a sensitive operation traps to the controlling layer, software implements the appropriate guest-visible effect and resumes execution. Hardware virtualization uses this idea for selected operations; it does not imply that every instruction traps. Earlier architectures also needed special treatment for sensitive instructions whose behavior was not conveniently trapped.

**Dynamic binary translation:** a translator converts blocks of guest instructions into executable host instructions while preserving the intended semantics. This can implement foreign CPU architectures or handle cases without suitable hardware assistance. Translation introduces compilation, caching, and compatibility concerns distinct from simply scheduling a vCPU.

**Paravirtualization:** a guest explicitly uses an interface designed for a virtual environment. A hypercall is a request to the hypervisor, analogous in purpose to a controlled service request across a boundary. A paravirtual device driver is a narrower form of cooperation focused on I/O. Modern systems often combine hardware-assisted CPU execution with paravirtual I/O.

**Software emulation:** an implementation models the behavior of a CPU/device rather than relying on a matching physical implementation. Interpretation and dynamic translation are implementation strategies. Emulation can be valuable for testing and compatibility, but its performance and security support depend on the emulator, target, and configuration.

Avoid assuming every emulator configuration is supported for hostile guests. QEMU's [security model](https://www.qemu.org/docs/master/system/security.html) distinguishes supported virtualization scenarios from other emulation uses. A complete-looking virtual machine model is not automatically an evaluated security boundary.

## 5.8 · vCPU state, privilege, VM exits, and system calls

A vCPU includes guest-visible register state and the control information needed to execute it: instruction pointer, general registers, control registers, interrupt state, and architecture-specific virtualization metadata. When execution switches between contexts, the relevant state must be preserved and restored correctly.

On Intel x86, VMX root/non-root operation is a virtualization distinction separate from the guest's normal privilege rings. A guest kernel can execute at its own ring 0 in non-root operation while the virtualization controls retain higher-level authority. “Guest root” is an OS account; it is not the same concept as VMX root operation.

The VMCS describes guest/host execution state and controls for transitions. A VM exit records why execution returned to the controlling layer. AMD provides analogous functionality through its own SVM mechanisms and VMCB; details are not interchangeable instruction-for-instruction. Intel documents the model in its [system programming manual, Volume 3C](https://cdrdv2-public.intel.com/789585/326019-sdm-vol-3c.pdf).

{{VM_CPU}}

A normal application `read()` or `write()` system call transfers control to the **guest kernel**, not automatically to the host kernel. If the guest kernel satisfies a read from its own page cache, the operation may require no virtual-device request. If it needs storage I/O, a backend path is involved. A system call, an interrupt, and a VM exit are therefore different events.

Some exits are handled entirely in the kernel virtualization subsystem; others return to the userspace VMM for device handling or another action. Hardware features and optimized backends can avoid or reduce particular exits. Counting every guest syscall as a QEMU round trip is a fundamentally wrong performance model.

Arm uses different terminology. In a common AArch64 arrangement, applications execute at EL0, the guest OS at EL1, and virtualization controls at EL2. Stage-2 translation and controlled exceptions enforce key boundaries. This is not an x86 ring diagram with renamed labels. See [Arm's virtualization guide](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/Learn%20the%20Architecture/Armv8-A%20virtualization.pdf).

## 5.9 · Memory isolation: two translations and two owners

A process in a guest uses **guest virtual addresses**. The guest kernel maps them to **guest physical addresses**, as if it controlled physical RAM. The virtualization layer separately controls which real host pages those guest physical addresses can reach.

{{VM_MEMORY}}

In a hardware-assisted two-stage model:

1. Guest page tables translate a guest virtual address to a guest physical address and apply guest-defined permissions.
2. Hypervisor-controlled mappings translate that guest physical address to an allowed host physical address and apply the outer permissions.
3. Hardware combines the translation/protection rules. Translation caches reduce repeated page-table walking; software does not manually perform every load/store.

Intel EPT, AMD nested page tables, and Arm stage-2 translation implement related ideas with architecture-specific details. A guest kernel can change its own page tables, but that does not grant it authority to install arbitrary mappings in the outer translation layer.

For a purely illustrative mapping, guest A's physical page `0x2000` may map to one host page, while guest B's identically numbered page maps to another. Both guests can legitimately use the same address numbers. They are names within different mapping contexts, not a claim to the same physical bytes.

KVM userspace also works with host virtual addresses for the memory backing it registers. That management relationship is distinct from the guest CPU's two-stage hardware translation path. Do not add “host virtual address” as a mandatory third hardware translation for every guest access. The [KVM MMU documentation](https://docs.kernel.org/virt/kvm/x86/mmu.html) explains these address spaces and mappings.

**Shadow paging** is another strategy: the virtualization layer maintains effective mappings that incorporate guest intent while enforcing host ownership. It requires tracking relevant guest changes. Its tradeoffs differ from hardware-supported second-stage translation, and modern implementations may use shadow techniques for specialized cases such as nesting.

A guest page fault can mean that its own OS needs to map or load a page. An outer translation fault can require intervention by the virtualization layer, for reasons including missing backing or permission/tracking policy. Neither automatically means a security attack; inspect the specific fault and owner.

## 5.10 · Scheduling, limits, NUMA, and memory pressure

The guest scheduler assigns guest tasks to vCPUs. The host or hypervisor scheduler assigns those vCPUs to physical execution capacity. This produces two scheduling layers. Giving a VM eight vCPUs does not necessarily reserve eight physical cores for it.

CPU pinning controls eligible processors; quotas or shares govern time allocation under their respective policies. Pinning alone does not prove exclusive ownership of a core, its sibling SMT thread, or shared caches. Other workloads and host interrupts can still contend unless the entire placement/isolation policy accounts for them.

**Overcommit** allocates more virtual capacity than can be simultaneously delivered, relying on workloads not reaching all their peaks together. It can improve utilization, but it converts correlated demand into queueing and latency. The guest may observe delayed scheduling or steal-time indicators where supported; low guest CPU utilization does not prove the host had spare CPU.

Memory has similar complexity. Guest allocations consume backing resources according to the host policy. A balloon driver can cooperate with the guest to surrender pages; host swapping and guest swapping operate at different layers. Double paging can create severe latency, and reclaiming memory is not free merely because a guest appears idle.

On NUMA systems, processors access nearby and remote memory with different characteristics. vCPU placement and memory placement should be considered together. Huge pages can reduce translation overhead in suitable workloads but alter allocation granularity and operational flexibility. These are performance choices layered on the isolation design, not replacements for it.

**Analytical example:** a host has enough memory for four average guest footprints but not four simultaneous peaks. Adding a fifth VM based only on average utilization can increase failure risk even if each guest believes it has a stable memory size. Capacity planning needs peak behavior, host overhead, and recovery headroom.

Use the same questions for disk IOPS and network bandwidth: which resource is shared, which policy allocates it, and what happens under simultaneous demand? Logical separation prevents unauthorized access; resource controls and provisioning address starvation. A VM boundary is not a reservation of all underlying hardware bandwidth.

## 5.11 · Firmware, boot, virtual buses, and guest initialization

Before Journey runs, the guest must reach a functioning OS. A general-purpose VM can present virtual firmware, a machine model, boot devices, timers, interrupt controllers, and hardware-description tables. These allow the guest kernel to discover the virtual machine using familiar boot protocols.

A typical firmware-based path is: virtual reset state → firmware → bootloader on a virtual disk → guest kernel and optional initramfs → root filesystem → guest init/service manager → application services. A direct-kernel-boot arrangement can skip the usual firmware and disk bootloader stages by supplying a kernel, boot parameters, and an initial filesystem through the VMM.

| Component | What the guest uses it for | Isolation or compatibility significance |
| --- | --- | --- |
| BIOS/UEFI or direct-boot interface | Find and start the guest OS | Establishes initial code/state; has its own trust and update considerations |
| Virtual chipset/bus model | Discover and address devices | Defines compatibility and the device interfaces exposed to the guest |
| ACPI tables or device tree | Describe hardware and platform behavior | Must match the architecture and guest's expectations |
| Virtual interrupt controller | Deliver device/timer events to guest CPUs | Prevents arbitrary guest control of host interrupt routing |
| Virtual timer/clock sources | Scheduling, timeouts, timekeeping | Must account for pauses and scheduling; wall-clock correctness still needs policy |
| Boot disk / initramfs | Supply kernel/userspace/root filesystem | Assigned artifacts determine the guest's initial software environment |
| Guest agent | Provide selected management cooperation | Adds a host↔guest channel and privileged functionality inside the guest |
| Provisioning data | Configure accounts, packages, services | Can carry credentials or authority; not merely harmless metadata |

An emulated device appears through a guest-visible interface even when no matching physical device exists. The guest's driver interacts with that interface, while a backend implements the behavior. A virtual disk controller can therefore serve a host file; a virtual serial port can connect to a host socket.

Virtual Secure Boot can enforce a guest boot-signature policy when configured with the appropriate firmware and keys. It does not automatically prove that a hostile host cannot inspect or replace guest state. Likewise, a virtual TPM is useful for particular key/measurement workflows, but its security depends on the implementation, backing, and trust model.

Boot complete is not application ready. A VM can answer ping while PostgreSQL is recovering, or accept SSH before the app's migration finishes. Define readiness at the layer whose service you are promising.

## 5.12 · Device emulation, virtio, vhost, and interrupt delivery

CPU virtualization alone does not deliver network packets or storage blocks. A VM needs device interfaces and an implementation behind them. Three major I/O paths are emulation, paravirtualized devices, and hardware assignment.

**Emulated devices** imitate a hardware interface expected by an existing driver. This improves compatibility, but register accesses and device behavior may require substantial software handling. The guest's driver does not need to know that the physical model is being simulated.

**Paravirtual devices**, such as virtio devices, expose an interface designed for virtualization. The guest driver and backend agree on shared data structures and notifications. That can avoid much of the overhead of imitating a legacy device's fine-grained behavior. It does not remove the need to validate guest-supplied requests.

{{VM_VIRTIO}}

A simplified virtio request uses these stages:

1. The guest driver prepares buffers and descriptors in permitted guest memory.
2. It makes work available through a virtqueue and notifies the backend when required.
3. The backend validates and consumes the descriptors, performs the I/O, and writes completion information.
4. The guest observes completion through notification, interrupt delivery, or polling and continues its work.

Descriptor chains describe buffers; feature negotiation establishes supported behavior; notification suppression and batching reduce overhead. The precise layout differs between split and packed queues. The [virtio specification](https://docs.oasis-open.org/virtio/virtio/v1.2/virtio-v1.2.html) defines the protocol; the sequence above is a conceptual reading aid, not a driver implementation.

**vhost** can move selected virtio data-path work into another backend, such as a kernel subsystem or a separate userspace service. **vhost-user** is a protocol for communicating with a userspace backend. These are backend choices, not a new guest kernel. They can change performance, memory-sharing requirements, and which component belongs in the trusted computing base.

A physical I/O completion may first reach a host driver. The virtualization stack then makes an appropriate virtual interrupt pending for the guest, with hardware assistance available in some configurations. Do not assume that the physical NIC's interrupt is simply handed to an arbitrary guest unchanged. Interrupt routing and DMA access require their own control mechanisms.

**Tradeoff:** emulation favors compatibility, paravirtualization favors an efficient agreed interface, and assignment favors direct access to suitable hardware. The best path depends on guest drivers, isolation requirements, latency, migration, and operational support.

## 5.13 · Device passthrough, IOMMU, and SR-IOV

Direct memory access lets a device transfer data without asking the CPU to copy every byte. That creates an isolation problem: CPU page tables do not, by themselves, stop a badly configured device from accessing unrelated memory.

An IOMMU can translate device-visible addresses and enforce which memory a device or device group may reach. When assigning suitable hardware to a guest, the host configures the relevant mappings and interrupt-remapping behavior so the device's authority is constrained to the intended resources.

```text
Guest driver configures assigned device
                  ↓
Device issues DMA using its device-visible addresses
                  ↓
IOMMU applies ownership / translation / permission rules
                  ↓
Only mapped host memory is reachable through that path
```

The hardware topology matters. A multifunction device or devices behind a bridge may not be independently isolatable. Linux exposes **IOMMU groups** to represent relevant ownership boundaries; grouping is not cosmetic. The [VFIO documentation](https://docs.kernel.org/driver-api/vfio.html) explains why DMA protection and group-level ownership are central to device assignment.

**PCI passthrough** assigns a suitable device to a VM rather than fully emulating its data path. It can improve access to GPUs, high-performance NICs, and specialized hardware, but requires compatible hardware, firmware, host setup, guest drivers, and a supported assignment model. Reset behavior and device state become important during guest shutdown or reuse.

**SR-IOV** lets supported hardware expose virtual functions alongside a physical function. VFs may be assigned to separate workloads, while the PF and management stack retain broader control. A VF is not a small independent physical card; firmware, queues, link bandwidth, and other resources may remain shared. Device-specific isolation guarantees matter.

**Costs and limits:** passthrough can restrict migration, snapshots, oversubscription, and portability. A device driver inside a guest still talks to real firmware. An IOMMU reduces one major attack path but does not prove the device, interconnect, firmware, or all supported sharing modes are bug-free.

Distinguish a **virtual IOMMU**, presented to a guest, from the host's real DMA-remapping machinery. Exposing a virtual device model alone does not establish safe physical assignment; the outer host configuration must enforce the actual hardware boundary.

## 5.14 · Network architecture: NIC, backend, switch, router, policy

A guest network stack owns its own interfaces, IP addresses, routes, neighbors, sockets, and local port bindings. Its virtual NIC connects that stack to a backend. What happens beyond the backend is a topology and policy choice, not a universal property of “being a VM.”

| Component | Role in the path | Important distinction |
| --- | --- | --- |
| Guest socket/listener | Accept application traffic | Binding only guest loopback does not accept guest-NIC traffic |
| Guest TCP/IP stack | Process TCP/UDP/IP and guest firewall rules | Separate stack does not imply encrypted traffic |
| Virtual NIC and driver | Exchange frames/packets with backend | MAC/IP identity is not authorization by itself |
| TAP interface | Host-side Ethernet-frame endpoint used in some designs | A TAP is not by itself a router or NAT service |
| Virtual bridge/switch | Connect ports at a switching layer | Same switch can permit direct peer communication |
| Router/NAT implementation | Forward between networks, possibly translate addresses | NAT and firewall policy are distinct concepts |
| DHCP/DNS services | Supply addresses and name resolution | They do not define the full access policy |
| Host/virtual firewall | Permit or reject selected traffic | Must cover the actual forwarding and device paths |
| Physical NIC/uplink | Carry traffic to external networks | Multiple VMs can share the same bandwidth/failure domain |

Common modes have different connectivity contracts:

**NAT network.** Guests usually initiate connections through a host/router address-translation path. Incoming connections may require forwarding or another routing arrangement. Guest-to-host and guest-to-guest reachability depend on implementation and rules. NAT should not be used as shorthand for “this guest cannot attack anything.”

**Bridged network.** The VM connects through a bridge or equivalent integration to an external network segment. It may appear as another participant on that network, with its own addressing requirements. Exposure depends on guest and network policy; a bridge does not automatically filter hostile peers.

**Host-only network.** A private network typically connects guests with the host without a default external forwarding path. Products differ in naming and details. Host-only still intentionally permits a path to the host, and additional adapters or routing can change the result.

**Isolated/internal network.** A network can connect selected guests without external forwarding. Whether the host has an interface on it is product/configuration-dependent. In libvirt, omitting external forwarding does not mean that all guest-to-host communication or every other VM interface disappears. Check the [libvirt network model](https://libvirt.org/formatnetwork.html).

**Overlay or routed tenant network.** A cloud can carry guest networks across hosts using encapsulation/routing and enforce distributed policy. Tenant identity, address allocation, anti-spoofing, and routing become control-plane responsibilities. A unique-looking private subnet alone does not establish tenant separation.

**No virtual NIC.** Removing network devices eliminates those ordinary paths, but console, shared folders, guest-agent sockets, and other configured channels can still exchange data. “No NIC” is narrower than “no communication of any kind.”

## 5.15 · Follow a web request through a VM

Suppose Journey runs at guest address `192.168.122.50:8080`. Those numbers are illustrative, not a promise about your VM tool. The application listens on `0.0.0.0:8080` inside the guest, and the host exposes `127.0.0.1:8080` through an explicitly configured forwarding mechanism.

{{VM_NETWORK}}

For a host-side forwarded request:

1. The browser opens a connection to host loopback port 8080.
2. A host forwarding rule or userspace proxy selects the VM-side destination. These are alternative implementations; not every system uses the same kernel NAT path.
3. The packet/connection reaches the VM network backend and virtual NIC.
4. The guest driver and TCP/IP stack process it, applying guest rules and locating the listening socket.
5. Journey handles the HTTP request and sends a response through the reverse path.

For guest outbound traffic, the guest performs its own routing decision, commonly sending through a virtual gateway. A host/router implementation may then translate the source address before external transmission. DNS resolution is a separate dependency: a guest can have a working IP route yet fail hostname resolution.

**Two firewalls can disagree.** The host forwarding path may allow traffic that the guest drops; the guest may allow traffic that an upstream security rule rejects. A successful ping proves neither a correct TCP port mapping nor application readiness. A TCP connection proves more than DNS resolution, but less than a successful authenticated application transaction.

**Two guests can each bind port 8080.** They have distinct network stacks. They cannot both exclusively own the same host listening endpoint in one host network namespace. Use distinct host ports, distinct host addresses, or a reverse proxy that deliberately routes requests.

For a database in the same VM, Journey can use guest localhost. For a database in another VM, it needs that VM's reachable address/name and a permitted path. Docker Compose service DNS is not automatically available between independently managed VMs.

## 5.16 · Storage architecture: a file write becomes block I/O

A virtual disk presents a block device to the guest. The guest may partition it and create ext4, XFS, NTFS, or another supported filesystem. The host backend may store the disk as a file, logical volume, raw block device, or remote storage object. **The guest filesystem and the host storage representation are different layers.**

{{VM_STORAGE}}

A simplified write path is:

1. Journey calls a guest OS filesystem API to write a file.
2. The guest kernel applies its own path lookup, permissions, filesystem semantics, and caching.
3. The guest filesystem submits block operations when needed through its virtual storage driver.
4. The virtual-device backend translates those requests into operations on the assigned host backing resource.
5. The host storage stack and physical/remote storage complete the work according to their durability semantics.

For an ordinary virtual block disk, the backend often sees block offsets and bytes rather than Journey's filename or guest UID. The guest filesystem is responsible for interpreting directory entries and permissions. The host still controls access to the backing image/device as a whole.

**Raw image** describes a simple representation of disk contents. Whether the host file is sparse or preallocated is a separate choice. **QCOW2** can support copy-on-write allocation and backing chains. **Thin provisioning** presents virtual capacity that can exceed currently allocated physical storage. Each can be useful; none creates free physical disk space.

If several virtual disks share one host filesystem, guest data separation does not prevent a host-wide out-of-space condition. A guest may report free virtual space while its backend can no longer allocate physical blocks. Storage quotas, monitoring, and reserve capacity address this risk.

A successful `write()` can mean data reached a cache. Durability requires the appropriate synchronization operation and a correctly configured chain of guest filesystem, virtual device, host backend, cache policy, and storage hardware. Do not assume a VM image file makes a database durable regardless of flush behavior.

libvirt distinguishes storage pools and storage volumes as management objects; their backend capabilities vary. See [libvirt storage](https://libvirt.org/formatstorage.html). These management objects are not the same as Docker named volumes even though both use the word “volume.”

## 5.17 · Filesystem isolation, shared folders, and integration channels

Inside a VM, `/etc`, `/home`, user IDs, mounts, and filesystem permissions belong to the guest OS. Guest root can normally control those guest resources, but does not thereby obtain arbitrary access to the host's `/etc`. The separation comes from the guest's assigned disks and mediated I/O, not merely from using different path strings.

For a virtual disk backed by `journey.qcow2`, the host sees that backing object and its permissions. The guest sees the filesystem within its virtual disk. A host administrator with sufficient authority can generally copy or attach the image and inspect its contents, subject to any separate encryption/key protections.

**Shared directories deliberately connect the trees.** With virtiofs or another sharing mechanism, a selected host directory becomes visible through a guest filesystem interface. Requests now involve host files and a sharing daemon or backend. Identity mapping, read-only policy, symbolic-link/path handling, and permitted operations matter.

The [virtiofs integration guide](https://libvirt.org/kbase/virtiofs.html) explains host-directory export and notes that VM snapshots do not automatically snapshot those shared files. Rolling back the VM's disk while leaving a shared host tree at a newer state can produce an inconsistent application environment.

| Channel | What crosses the boundary | Design question |
| --- | --- | --- |
| Writable shared folder | File contents and filesystem operations | Can a compromised guest alter host source, keys, or scripts? |
| Read-only shared folder | File contents visible to the guest | Does it expose confidential information even without write access? |
| Clipboard / drag-and-drop | User data and files | Is convenience appropriate for this guest's trust level? |
| Guest agent | Management requests and responses | Which privileged guest operations can the host request? |
| Virtual socket / serial channel | Application or management messages | Which endpoint authenticates requests and validates data? |
| USB redirection | Device protocol and data | What device authority moves to the guest? |

A read-only export protects against certain writes; it does not make the exported data secret. A separate guest UID does not establish a safe host UID mapping without an actual mapping policy. Integration options should be reviewed as part of the VM definition, especially for untrusted code.

**Developer tradeoff:** shared source files can improve the edit loop, but the authoritative build should still be tested from a known checkout without unexplained host dependencies. Otherwise the VM can hide, rather than remove, environmental drift.

## 5.18 · Kernel, processes, identities, and guest root

Each ordinary system VM runs its own guest kernel. That kernel maintains process IDs, users, groups, sockets, mounts, scheduler queues, and OS-specific state. Two guests can both have PID 1 and UID 0 because those identifiers are interpreted by different guest kernels.

The host usually does not see each guest process as an ordinary host process with the same PID. In a QEMU/KVM setup it sees the VMM process and its threads/resources. Guest-aware inspection or introspection tools can expose more, but that is additional functionality rather than identical process tables.

**Guest root** can load supported guest drivers, manage its assigned network interfaces, change guest file permissions, and potentially compromise every application inside that guest. It cannot normally rewrite the hypervisor's mappings just by using its own administrative APIs. The virtualization boundary separates guest administration from host administration.

**Host authority** is broader in a conventional VM. The host can stop vCPUs, alter device attachments, provide boot artifacts, and often inspect guest memory/storage. Disk encryption with a key available in a running guest does not automatically protect that running guest from a sufficiently privileged conventional host.

**Failure containment has layers.** A guest process crash may be handled by its guest service manager. A guest kernel panic normally takes down that VM's services. A host kernel or hypervisor failure can stop many VMs. A compromised management account can affect every VM in its administrative scope. Separate kernels reduce some shared failure paths, but do not create separate physical failure domains.

Applications inside one VM still share that guest kernel. If you install two incompatible database versions directly into a single guest without separate paths/services, you may recreate the original local-development conflict inside the VM. A VM supplies a machine boundary, not automatic per-application organization.

This is why production frequently places containers inside VMs: the VM provides a guest/hardware-facing boundary, while containers organize application packaging and per-workload runtime views within the guest. Each layer has a distinct purpose and an operational cost.

## 5.19 · Snapshots, cloning, backup, and live migration

These operations preserve or move different kinds of state. Treating them as synonyms can destroy recovery assumptions.

**Disk snapshot:** preserves a point-in-time disk view, often through copy-on-write metadata or an external backing chain. Future writes go to another layer or allocation set. A snapshot can depend on earlier storage and is not necessarily an independent copy.

**Memory/state snapshot:** also captures guest RAM, vCPU registers, and relevant virtual-device state. Restoring it requires a compatible configuration and coordinated device/backend support. External systems have continued moving forward while the saved guest state has not.

**Clone:** creates another VM from selected source artifacts. It must address duplicate machine identifiers, host keys, MAC addresses, guest network settings, application node IDs, and secrets. A byte-identical disk may be exactly the wrong identity for a second live machine.

**Backup:** provides a recoverable copy under a retention and failure-domain policy. A useful backup must survive the failures it is intended to address and be restorable into a known environment. A snapshot located only on the original failed host may not meet that requirement.

QEMU documents backing chains and operations such as stream, commit, mirror, and backup in its [block-operation guide](https://www.qemu.org/docs/master/interop/live-block-operations.html). These operations modify the storage dependency graph; do not manually delete a “base image” still referenced by an active overlay.

**Consistency matters.** A crash-consistent snapshot resembles storage after an abrupt stop; the filesystem/database may need recovery. Filesystem freezing can improve coordination but does not automatically make every multi-service application transaction consistent. Databases and distributed systems may need their own quiescing, logs, or backup protocols.

**Live migration** moves a running VM's state to another host while aiming to limit interruption. A pre-copy approach copies memory while the guest runs, tracks dirtied pages, iterates, then pauses briefly to transfer remaining state and switch execution. A high dirtying rate can make convergence difficult. Post-copy designs move some pages on demand after switching, with different failure and performance risks.

CPU compatibility, virtual-device state, storage availability, network continuity, and supported passthrough/memory features all matter. A migrated VM does not magically relocate its external dependencies or repair active database transactions. See [QEMU migration architecture](https://www.qemu.org/docs/master/devel/migration/main.html).

Snapshot and migration streams can contain credentials, plaintext application data, and cryptographic state. Protect them as sensitive artifacts. After resume, reconnect external sessions and handle expired leases, deadlines, and potentially repeated work deliberately.

## 5.20 · MicroVMs and specialized guest designs

A microVM retains a guest kernel boundary while reducing the general-purpose machine model and associated overhead. The aim is often to start and manage many focused workloads without emulating a desktop PC's broad device collection.

Firecracker is a concrete example of a VMM built around KVM with a deliberately limited device model and API-driven lifecycle. Its design includes host-side process restrictions, and its jailer prepares selected resources, drops privileges, and executes the VMM in a constrained environment. See [Firecracker's design](https://github.com/firecracker-microvm/firecracker/blob/main/docs/design.md).

```text
One workload or focused guest userspace
                 ↓
           guest Linux kernel
                 ↓
Minimal virtual devices + microVM VMM
                 ↓
          KVM + host resources
```

**What gets smaller:** exposed device variety, boot machinery, guest userspace, and sometimes the number of processes/services managed per guest. **What remains:** a guest kernel, virtual CPUs, memory mappings, I/O backends, host scheduling, storage/network policy, and a management interface.

Fewer device models can reduce exposed code and operational complexity, but “micro” is not a formal security guarantee. A minimal VM with a writable host secret directory is still poorly isolated for that secret. Host patching, resource limits, backend validation, and workload policy remain necessary.

**Container-style packaging with a VM boundary** is also possible: a runtime can use a small VM to execute a container workload. The application delivery interface and the isolation implementation are separate decisions. The exact VM-per-container or VM-per-group relationship is runtime-specific.

**Unikernels and library-OS appliances** combine an application with a specialized OS/runtime surface into a focused guest image. This can reduce conventional userspace, but changes debugging, driver support, updates, and sometimes the separation between the application and its in-guest privileged code. They are not ordinary containers simply because the image is small.

Choose a microVM or specialized guest when its supported device model, operational tooling, and lifecycle suit the workload. A general-purpose VM may be preferable for interactive OS administration, broad hardware support, or existing machine-oriented software. Compare actual workload readiness and fleet operation, not an isolated boot-time benchmark.

## 5.21 · Nested virtualization: L0, L1, and L2

Nested virtualization lets a guest operate as a hypervisor for further guests. A common notation is **L0** for the outer host hypervisor, **L1** for the guest hypervisor, and **L2** for its nested guest. Hardware capability, host policy, and the selected virtualization implementation determine which nested features are available.

```text
L2: Journey application + nested guest OS
                  ↓
L1: guest OS running its own hypervisor/VMM
                  ↓
L0: outer host hypervisor/VMM
                  ↓
          physical hardware
```

The L1 hypervisor believes it is configuring guest CPU controls and physical memory for L2. L0 must virtualize those virtualization controls and preserve the outer resource boundaries. Memory translation now has additional logical layers; implementations may compose or shadow mappings so the hardware can enforce the effective result.

This is useful for hypervisor development, training labs, and CI systems that need to test VM creation inside a rented VM. It adds compatibility, scheduling, debugging, and sometimes migration constraints. L2 cannot obtain more real CPU or memory merely because L1 allocates it virtual resources.

**Nested virtualization is not the same as containers inside a VM.** Ordinary Linux containers inside L1 share L1's guest kernel; they do not create an L2 guest kernel. They therefore do not need nested hardware virtualization merely to run normal containers. A tool inside the VM that tries to start another VM is a different case.

When a cloud VM lacks `/dev/kvm`, the cause may be unavailable host exposure, unsupported instance type, missing guest setup, or permissions. Installing QEMU alone does not grant hardware virtualization. QEMU may offer a software-emulation path, but that changes execution and support assumptions.

The [KVM nested-guest guide](https://docs.kernel.org/virt/kvm/x86/running-nested-guests.html) documents the layered model and implementation-specific requirements. Treat its x86 details as x86 details; other architectures can arrange privilege and nesting differently.

## 5.22 · Confidential VMs: changing trust in the host

In conventional virtualization, the host is normally trusted with guest memory and execution management. Confidential-VM technologies aim to reduce that trust for selected confidentiality and integrity properties. Examples include AMD SEV-family technologies and Intel TDX; capabilities differ by technology generation and deployment.

**Memory encryption** protects selected guest memory using hardware-managed keys under the relevant design. Encryption alone does not establish every integrity property. Later mechanisms can add protections for register state, page ownership, or memory integrity under their specific models. Do not describe original SEV, SEV-ES, SEV-SNP, and TDX as identical security features.

**Attestation** supplies evidence about a workload/platform state that a relying party can evaluate. A remote key service might release a secret only after checking expected measurements, policy, platform status, and freshness. Receiving a report is not equivalent to successfully verifying it against the right trust policy.

The Linux documentation describes [AMD memory-encryption integration](https://docs.kernel.org/virt/kvm/x86/amd-memory-encryption.html), [SEV guest attestation interfaces](https://docs.kernel.org/virt/coco/sev-guest.html), and [TDX guest/host separation](https://docs.kernel.org/arch/x86/tdx.html). Consult the chosen platform's full threat model before making a security promise.

**What remains outside the promise?** The host can still deny service or withhold resources. Data intentionally shared with a host backend requires an appropriate protocol. Network data may need TLS; persistent data may need storage encryption; malicious application input still needs validation. Side channels and physical attacks have technology-specific coverage, not a blanket guarantee.

**The I/O tension:** ordinary backends often need access to buffers. Confidential designs therefore distinguish private memory from memory deliberately shared for communication or use other supported mechanisms. Data crossing into a shared buffer is no longer protected merely because the rest of the guest is confidential.

This is a different objective from using a VM to isolate an untrusted guest from the host. Both objectives can matter, but they protect different parties. Begin by stating whose secrets must remain safe from whom, then identify the hardware, firmware, software, and operational assumptions supporting that claim.

## 5.23 · Security boundaries, escapes, and side channels

The trusted computing base includes the components whose failure could defeat the property you care about. For a conventional QEMU/KVM guest, that may include CPU/microcode, host kernel/KVM, VMM/device code, selected backends, management services, firmware, and storage/network policy. The exact set changes with the resource and architecture.

**Device emulation is an input parser.** A guest controls device requests and some shared descriptors. Backends must validate addresses, lengths, ownership, state transitions, and resource use. A bug in this boundary can be more consequential than a bug in an ordinary guest application because the backend may have host authority.

**Least privilege around the VMM** limits the damage from a failure: run it with only necessary host-file access, constrain process privileges and syscalls where supported, separate guests appropriately, and protect management endpoints. QEMU's [security guidance](https://www.qemu.org/docs/master/system/security.html) explains why supported machine models and deployment configuration matter.

**Logical isolation is not perfect timing isolation.** Guests can share caches, memory bandwidth, execution units, storage queues, and network links. Contention can leak timing information or cause interference even when direct memory access is blocked. Hardware/software mitigations, placement policies, and the threat model determine which residual risks are acceptable.

| Property | VM mechanisms can help with | Additional design still needed |
| --- | --- | --- |
| Confidentiality between guests | Address mappings, separate assigned storage, controlled interfaces | Shared-channel review, side-channel policy, backend security |
| Integrity of host and peers | Privilege controls, validated device requests, DMA restrictions | Patching, management access control, safe device assignment |
| Availability | Per-VM scheduling/limits and failure containment | Capacity planning, redundancy, abuse handling, host recovery |
| Confidentiality from host operator | Specialized confidential-VM mechanisms | Correct attestation, secret release, protected I/O, declared trust assumptions |
| Operational separation | Separate guest OS administration | Distinct credentials, backups, audit, tenant/network policy |

A stronger boundary is not the same as an invulnerable boundary. Avoid unsupported generalizations such as “VMs cannot escape,” “any VM is safe for malware,” or “Type 1 always beats Type 2.” State the workload, attacker access, exposed devices, management authority, and tested supported configuration.

For an ordinary trusted web-development VM, the useful controls may be straightforward: maintained software, loopback-bound forwarding, limited source sharing, no unnecessary device passthrough, and explicit resource limits. For hostile multi-tenant execution, the required evidence and operational isolation are substantially greater.

## 5.24 · Docker inside a VM: two boundaries, two meanings of host

On a native Linux machine, Docker can run Linux containers using that machine's kernel. On a desktop system that needs a Linux backend, Docker commonly runs its Engine in a Linux VM/backend. Cloud deployments also frequently place Docker or another container runtime inside Linux VMs.

{{VM_DOCKER}}

The outer boundary is **physical host ↔ guest VM**. The inner boundary is **guest kernel ↔ container processes**. The container image supplies userspace files, while the Linux guest kernel supplies system calls. The physical desktop OS kernel does not directly execute those Linux system calls as if it were Linux.

This produces layered meanings for familiar words:

| Observation | What it means in this arrangement |
| --- | --- |
| Container sees PID 1 | PID numbering inside its configured guest-kernel namespace |
| Container runs `uname -r` | Reports the Linux kernel it uses, ordinarily the VM/backend kernel |
| Docker named volume exists | Data lives in storage managed by the Engine's execution host, often inside the VM's storage |
| Host source is bind-mounted | Desktop file-sharing integration may bridge physical-host files into the VM and then into the container |
| Browser uses a published port | Desktop/VM forwarding and container publishing cooperate to reach the workload |
| Container uses localhost | Its own network namespace, unless explicitly shared or using another mode |

**Performance diagnosis:** a source-tree operation can cross the desktop→VM sharing boundary and then be exposed through a container mount. A database on guest-native storage may behave differently from one writing thousands of small files through a shared desktop directory. Identify the actual storage path before blaming “Docker overhead.”

**Security diagnosis:** the VM's guest kernel is shared among its ordinary containers. A container escape into that guest is a serious event, even if the outer physical host is not automatically compromised. Shared directories, forwarded management sockets, and privileged integrations can create further paths.

**Recovery diagnosis:** deleting a container, deleting a Docker volume, deleting the Linux backend's virtual disk, and losing the physical host are different lifecycle events. Record which data survives each. A named volume can survive container recreation while still being lost with its backing VM storage.

This architecture combines VM infrastructure boundaries with application-oriented container delivery. It is not redundant merely because two kinds of virtualization appear in the diagram; the layers control different objects.

## 5.25 · Practical inspection labs: observe each boundary

These exercises are observational or create disposable local artifacts. They are provided for a compatible environment; they have not been executed against a live VM in this tutorial's authoring environment. Do not infer that a command available on Linux will exist on macOS, Windows, or inside every guest.

**Lab A — inspect an existing Linux/libvirt VM.** Use the intended host and an existing VM name. The commands below read state; `qemu:///system` may require configured administrative access. Replace `journey-dev` if your guest has another name.

```sh
# On the Linux virtualization host, with libvirt tools installed:
VM_NAME=journey-dev
virsh -c qemu:///system list --all
virsh -c qemu:///system dominfo "$VM_NAME"
virsh -c qemu:///system vcpuinfo "$VM_NAME"
virsh -c qemu:///system domblklist "$VM_NAME" --details
virsh -c qemu:///system domiflist "$VM_NAME"
virsh -c qemu:///system domifaddr "$VM_NAME"
```

Identify the assigned vCPU count, guest memory setting, disk backend, and network attachment. Address reporting may be incomplete without DHCP information, a guest agent, or another supported source; an empty result is not proof that the guest has no IP address. Inspect addresses inside the guest as well.

```sh
# Inside a Linux guest, when these utilities are installed:
uname -r
id
ps -p 1 -o pid,comm,args
ip -brief address
ip route
lsblk -f
findmnt /
ss -lnt
```

Compare the guest's root filesystem and NICs with the host's backing resources. The names need not match. Explain why guest `/dev/vda` can correspond to a host image file, and why a guest PID does not directly identify a host process.

**Lab B — inspect a copy-on-write disk chain without booting a VM.** Requires `qemu-img`. The commands create new files in a fresh temporary directory; never substitute the backing image of an active VM into mutation experiments.

```sh
VM_DISK_LAB=$(mktemp -d)
qemu-img create -f qcow2 "$VM_DISK_LAB/base.qcow2" 64M
qemu-img create -f qcow2 -F qcow2 \
  -b "$VM_DISK_LAB/base.qcow2" "$VM_DISK_LAB/experiment.qcow2"
qemu-img info --backing-chain "$VM_DISK_LAB/experiment.qcow2"
du -h "$VM_DISK_LAB/base.qcow2" "$VM_DISK_LAB/experiment.qcow2"
```

Expect a virtual capacity of 64 MiB and a backing relationship, while actual allocated host space can be much smaller. These are empty virtual disks, not installed operating systems. The overlay depends on its backing file. Deleting that backing file is not a harmless cleanup of “an old version.”

**Lab C — distinguish guest loopback from guest NIC access.** Inside a disposable Linux guest with Python 3, create an empty test directory and serve only that directory:

```sh
VM_HTTP_LAB=$(mktemp -d)
printf '%s\n' 'Hello from the guest network namespace' > "$VM_HTTP_LAB/index.html"
python3 -m http.server 8080 --bind 127.0.0.1 --directory "$VM_HTTP_LAB"
```

From another terminal in the same guest, `curl http://127.0.0.1:8080` should succeed. A host forward targeting the guest NIC will not reach that loopback-only listener. Stop the server with Ctrl+C, then rerun with `--bind 0.0.0.0`. With the correct forwarding and firewall configuration, the host path can now succeed.

A QEMU user-network configuration can express loopback-bound host port 18080 forwarding to guest port 8080 with the following **arguments to an otherwise complete compatible VM launch**, not as a standalone shell command:

```text
-netdev user,id=n0,hostfwd=tcp:127.0.0.1:18080-:8080
-device virtio-net-pci,netdev=n0
```

This requires a supported machine, virtio guest driver, and user-network backend. Other VM tools configure forwarding differently. From the host, test `curl --max-time 3 -v http://127.0.0.1:18080`. The [QEMU command reference](https://www.qemu.org/docs/master/system/qemu-manpage.html) documents backend-specific options.

**Lab D — inspect deliberate sharing.** In the guest, identify any shared host-source mount using `findmnt` or the VM tool's settings. Determine whether it is read-only and which host directory it exposes. Use a disposable test file if testing writes. Record that a successful write demonstrates an intentionally permitted channel, not a VM escape.

**Acceptance evidence:** you should be able to draw the CPU, memory, disk, and network owners; explain every shared directory and forwarding rule; and predict what survives stopping the app, stopping the guest, and deleting the guest disk.

## 5.26 · Architecture decisions, benefits, and costs

Choose an architecture by requirements rather than by a universal ranking. A general-purpose VM, a microVM, and a container can all be appropriate in different parts of one system.

| Requirement | Candidate design | Tradeoff to examine |
| --- | --- | --- |
| Test guest OS boot, drivers, service manager | General-purpose system VM | Guest maintenance, device compatibility, resource footprint |
| Fast local access to another supported OS | Hosted desktop VM | Host integration channels and desktop resource contention |
| Operate many guest machines on servers | Hardware-assisted virtualization with fleet management | Host capacity, management authority, storage/network design |
| Run a foreign CPU architecture for testing | Full-system emulation or an appropriate native test host | Performance, semantic coverage, supported isolation model |
| Focused workloads with a guest kernel boundary | MicroVM-based design | Supported devices, guest tooling, lifecycle integration |
| Exercise a hypervisor inside a VM | Nested virtualization | Capability exposure, multi-level scheduling, migration support |
| Reduce host access to guest secrets | Suitable confidential-VM platform | Attestation policy, hardware/firmware trust, I/O and availability limits |
| Access specialized hardware with low overhead | Supported passthrough or device-sharing design | IOMMU topology, drivers, firmware, migration and reset behavior |
| Package ordinary web services consistently | Containers, often on VMs or a managed platform | Shared-kernel boundary plus application operations |

**The benefits of VMs** are concrete: a complete guest OS, an independently managed guest kernel, broad compatibility with machine-oriented software, repeatable infrastructure images, and useful failure/administrative boundaries. They enable testing and deployment patterns that package environments alone cannot provide.

**The costs are also concrete:** guest OS maintenance, image distribution, boot/readiness work, duplicated background services, additional storage/network layers, resource fragmentation, and powerful management infrastructure. A VM can become a snowflake if engineers make undocumented changes inside it.

Performance depends on the workload path. CPU-bound compatible computation can run efficiently with hardware assistance. Frequent emulated-device interactions, oversubscribed memory, remote storage, or a slow shared-folder backend can dominate other workloads. Measure throughput, tail latency, resource pressure, startup-to-readiness, and recovery behavior separately.

For Journey, a sensible design might be a maintained Linux VM hosting containerized web services and a separately operated database. If the main task is to test a different Linux distribution's system behavior, a dedicated VM is directly useful. If the task is only to resolve Python package conflicts, a venv and lock may be enough. Match the boundary to the problem.

## 5.27 · Review scenarios and expert checkpoints

**Scenario 1: guest root cannot read the host's `/etc`. Why?** Guest path lookup occurs in the guest kernel against its assigned filesystems. The guest has not been assigned the host's root filesystem. A shared-directory export, disk attachment, management vulnerability, or other permitted/compromised channel could change that situation.

**Scenario 2: two VMs use the same physical-address number. Why is that safe in the intended model?** Each guest's physical-address space is mapped through separately controlled outer translation state. The same numeric address need not identify the same host page. Correct enforcement—not the uniqueness of guest address numbers—establishes separation.

**Scenario 3: a guest has free disk space, but writes fail. What should you inspect?** The guest filesystem, virtual-disk backend, thin-provisioning capacity, host filesystem, storage quotas, and underlying device/service health. Logical virtual capacity and physically available backing space are different measurements.

**Scenario 4: a NAT-connected VM reaches a host service. Is that automatically a breakout?** No. NAT topology may permit guest-to-host communication. Decide whether the policy intended to allow it. A network path and an unauthorized execution escape are different observations.

**Scenario 5: a container inside a VM calls `open()`. Which kernel handles it?** The VM's Linux guest kernel, under the container's namespace and permission configuration. If the file is on a shared desktop mount, additional backend communication may eventually involve the physical host, but the initial syscall does not bypass the guest kernel.

**Scenario 6: a VM snapshot restores but the application corrupts shared state. Why?** The snapshot may rewind guest memory/disk without rewinding an external database, shared folder, queue, or lease. Restoring one component is not an atomic rewind of the entire distributed system.

**Scenario 7: assigned hardware performs unexpected DMA. Which boundary matters?** The actual IOMMU mappings, device ownership group, interrupt/device configuration, and hardware topology. CPU page tables alone do not define the device's access authority.

**Scenario 8: a confidential VM is deliberately paused by its host. Was its confidentiality promise necessarily broken?** No. Confidentiality and availability are different properties. Evaluate the technology's specific threat model rather than expecting protected memory to force the host to schedule execution.

## 5.28 · Terminology, primary references, and scope

| Term | Precise role in this chapter |
| --- | --- |
| VMM | Software constructing and operating a virtual machine |
| Hypervisor | Privileged virtualization/control layer; usage overlaps with VMM |
| vCPU | Guest processor state and execution context |
| VM entry / exit | Controlled transition into/out of hardware guest execution |
| GVA / GPA / HPA | Guest virtual, guest physical, and host physical address spaces |
| EPT / NPT / stage 2 | Architecture-specific outer memory-translation mechanisms |
| Hypercall | Guest request through a hypervisor-defined interface |
| Virtqueue | Shared queue mechanism used by virtio device protocols |
| DMA / IOMMU | Device-initiated memory access and its translation/protection machinery |
| TAP / bridge / NAT | Frame endpoint, switching component, and address-translation function |
| Backing chain | Dependency relationship between disk images/overlays |
| TCB | Components trusted to enforce a specified security property |
| Attestation | Evidence evaluated against policy to establish selected claims about a platform/workload |

Primary references consulted for this expansion on **15 November 2026**:

- [QEMU system architecture and accelerator choices](https://www.qemu.org/docs/master/system/introduction.html)
- [KVM system, VM, and vCPU interfaces](https://docs.kernel.org/virt/kvm/api.html)
- [KVM memory translation and shadow MMU](https://docs.kernel.org/virt/kvm/x86/mmu.html)
- [Intel system programming: VMX execution and transitions](https://cdrdv2-public.intel.com/789585/326019-sdm-vol-3c.pdf)
- [Arm virtualization: exception levels and stage-2 translation](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/Learn%20the%20Architecture/Armv8-A%20virtualization.pdf)
- [Hyper-V partitions and synthetic I/O](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/architecture)
- [Xen architecture](https://xenproject.org/projects/hypervisor/)
- [Virtio device protocol](https://docs.oasis-open.org/virtio/virtio/v1.2/virtio-v1.2.html)
- [VFIO, DMA isolation, and IOMMU groups](https://docs.kernel.org/driver-api/vfio.html)
- [libvirt virtual networks](https://libvirt.org/formatnetwork.html) and [storage backends](https://libvirt.org/formatstorage.html)
- [virtiofs shared directories](https://libvirt.org/kbase/virtiofs.html)
- [QEMU disk chains and block operations](https://www.qemu.org/docs/master/interop/live-block-operations.html)
- [QEMU migration framework](https://www.qemu.org/docs/master/devel/migration/main.html)
- [Firecracker's microVM design](https://github.com/firecracker-microvm/firecracker/blob/main/docs/design.md)
- [KVM nested guests](https://docs.kernel.org/virt/kvm/x86/running-nested-guests.html)
- [AMD SEV integration](https://docs.kernel.org/virt/kvm/x86/amd-memory-encryption.html), [guest attestation interface](https://docs.kernel.org/virt/coco/sev-guest.html), and [Intel TDX](https://docs.kernel.org/arch/x86/tdx.html)
- [QEMU security model](https://www.qemu.org/docs/master/system/security.html) and [machine/network command options](https://www.qemu.org/docs/master/system/qemu-manpage.html)

The component maps and request traces are teaching models. Hardware, kernel, VMM, firmware, and backend versions determine exact behavior. The chapter explains principal architecture families and their relationships; it does not claim exhaustive coverage of every product or instruction-set variation. Lab commands require the stated platform and tools, and no live VM experiment was performed while authoring this expansion.
