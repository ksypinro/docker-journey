Networking is the contract that lets isolated processes communicate deliberately. A web request must cross several independently configured boundaries: a name becomes an address, a route chooses a path, a policy permits forwarding, and a socket delivers bytes to a process. Docker coordinates these pieces; it does not replace TCP/IP with a container-specific protocol.

This chapter builds a working mental model from one Linux network namespace to a multi-host application. Each architecture is explained in terms of components, ownership, packet movement, benefits, and limits. The baseline is rootful Docker Engine running Linux containers on a Linux execution host. Desktop, rootless, Windows, and remote contexts have explicit qualifications. Diagrams are conceptual responsibility maps, not guarantees about a particular release's internal function-call order. Research checked 16 November 2026.

{{NET_OUTLINE}}

## 11.1 · The problem: three meanings of localhost

Imagine Journey running in a web container and PostgreSQL running in a database container. Both processes can listen on port 8080 without conflict if they occupy different network namespaces. Each namespace has its own loopback interface and local socket address space. The same textual destination can therefore identify different endpoints depending on the caller.

| Caller | Destination | Meaning |
| --- | --- | --- |
| Browser on your workstation | `127.0.0.1:18080` | Workstation endpoint, optionally forwarded to a container |
| Journey process | `db:5432` | Resolve a service name on a shared Docker network |
| Journey healthcheck | `127.0.0.1:8080` | Listener inside Journey's own network namespace |
| Database process | `127.0.0.1:5432` | Database namespace's local listener |

Changing the image does not change these relationships. Moving the CLI to a different machine does not move the daemon's network. A useful incident report always identifies the caller, its namespace, the destination address and port, and the actual Docker context.

**Worked diagnosis:** the browser reaches Journey but Journey cannot reach PostgreSQL at `localhost:5432`. The host port publication is already working. The failing request originates inside Journey, so the next question is whether `db` resolves and is reachable there. Rebuilding the frontend or publishing a second host port would not repair the incorrect destination.

## 11.2 · Architecture: the configuration path and packet path

{{NET_ARCHITECTURE}}

The CLI or Compose submits desired network attachments to the selected Engine API. The daemon coordinates a network driver, address allocation, endpoint creation, name records, and any required forwarding policy. Runtime setup joins the process to the prepared namespace. These are configuration operations.

After startup, an ordinary application calls `socket`, `connect`, `send`, and `recv`. The kernel's transport and networking code handles the resulting traffic. The CLI, image registry, and Dockerfile parser do not process each application packet. A userspace proxy, rootless transport, or Desktop backend may participate on particular paths; that is a specific data-path component, not the Engine API receiving every request.

Separate this into two investigations. If network attachment fails before startup, inspect configuration, address pools, privileges, and Engine errors. If attachment succeeds but requests fail, inspect the socket and packet path. A healthy daemon response is evidence about the control path, not proof of application reachability.

In a failure analysis, also distinguish an established connection from the ability to create a new one. An existing TCP connection may continue while DNS is unavailable; a newly recreated container may need name resolution before it can establish its replacement connection.

## 11.3 · Component inventory and responsibility boundaries

| Component | Responsibility | What it does not guarantee |
| --- | --- | --- |
| Docker context and CLI | Select daemon and submit configuration | That a published port belongs to the laptop |
| Engine network management | Maintain network objects and attachments | Application readiness or valid credentials |
| Network driver | Implement bridge, overlay, host, or another connection model | Uniform security semantics across drivers |
| IPAM | Allocate subnet addresses and gateway information | DNS truth outside its network or conflict-free enterprise planning |
| Sandbox / network namespace | Hold the endpoint's networking context | A private kernel or private filesystem |
| Endpoint | Represent a container's attachment to a network | One permanent address for the life of a service |
| Resolver | Translate network-scoped names into answers | Authentication of the service behind the name |
| Linux interfaces and routing | Carry traffic and select next hops | Permission for every attempted connection |
| Firewall and connection tracking | Apply policy and track flows | Application authorization or payload encryption |
| Socket and application listener | Deliver accepted traffic to code | That dependencies are ready or requests succeed |

The terms network, endpoint, and sandbox describe different objects. A network can exist without any containers. A container can attach to several networks. Sharing a namespace can make two processes share interfaces and ports even though their container IDs, filesystems, and lifecycle records differ.

This distinction prevents a common mistake: using the existence of a Docker object as proof of an operating-system fact. Verify the relevant fact directly when possible: interface membership, route, listener, DNS result, or observed packet.

## 11.4 · What a network namespace isolates

A Linux network namespace separates interfaces, protocol-stack state, routes, firewall state, and port/socket namespaces. `/proc/net` reflects the reader's network context. Interfaces can be moved between namespaces; a physical device belongs to one namespace at a time. These are kernel-maintained relationships. See [network_namespaces(7)](https://man7.org/linux/man-pages/man7/network_namespaces.7.html).

{{NET_BOUNDARIES}}

| Resource | Normally separate in bridge containers? | Independent mechanism |
| --- | --- | --- |
| Loopback, interfaces, routes, local ports | Yes | Network namespace |
| Filesystem mount view | Usually, but not because of networking | Mount namespace and mounts |
| Process ID view | Usually | PID namespace |
| CPU and memory budget | Only when configured and enforced | Cgroup controllers |
| Kernel implementation | No | Shared execution kernel |
| Application identity | No automatic business identity | Credentials, TLS, authorization |
| Physical uplink and host capacity | Shared | Scheduling, queueing, resource policy |

Isolation does not mean disconnection. The veth, route, or proxy deliberately connects one context to another. Nor does a namespace guarantee bandwidth reservation: two containers can have separate addresses while competing for the same uplink, conntrack capacity, or NIC queues.

A network namespace also does not stop a process from using credentials or file descriptors it was explicitly given. Treat namespace configuration, privilege configuration, and application authentication as cooperating controls.

**How setup becomes kernel state:** namespace creation uses Linux namespace facilities such as `clone`/`unshare`; joining an existing namespace uses mechanisms such as `setns`, subject to capability checks. The network-management side can configure links, addresses, neighbors, and routes through routing Netlink messages. It creates or selects the network context, places endpoints in it, establishes connectivity, and coordinates the runtime's namespace membership. This is a conceptual sequence; Engine and runtime versions split work differently. See [setns](https://man7.org/linux/man-pages/man2/setns.2.html) and [routing Netlink](https://man7.org/linux/man-pages/man7/rtnetlink.7.html).

Once configured, a process's networking operations use the applicable kernel networking context. Isolation is enforced by kernel object ownership and lookup rules, not by a naming convention such as a container prefix. Holding a namespace reference can keep that namespace alive beyond an individual process. This is why the lifetime of a networking context and the lifetime of one visible shell process need not match exactly.


## 11.5 · Socket mechanics: listen, bind, connect, accept

A server creates a socket, binds a local address and port, listens, and accepts connections. Binding `127.0.0.1` restricts ordinary delivery to loopback in that namespace. Binding `0.0.0.0` accepts IPv4 traffic addressed to applicable local interfaces. It does not configure a host port mapping or make an unreachable route work.

The client chooses a destination and generally receives an ephemeral source port. A TCP connection is identified by its endpoint addresses and ports within the relevant networking context. Several clients can connect to one server port because their connection tuples differ. Two unrelated listeners trying to claim the same local endpoint can still conflict; socket reuse options have precise semantics and should not be treated as a container workaround.

The listen backlog and application worker capacity matter after reachability succeeds. A request can complete its TCP handshake yet wait too long for application processing. Conversely, a connection refusal usually indicates that some endpoint actively rejected it, often because no suitable listener existed; it is not equivalent to a DNS failure.

IPv6 listening is another explicit choice. Binding `::` and accepting IPv4-mapped connections depends on socket options and platform policy. Test the address families your clients actually use instead of assuming an IPv4 test proves IPv6 readiness.

## 11.6 · Veth pairs and the Linux bridge

A veth pair acts as two connected virtual Ethernet devices. Traffic sent into one end arrives at the peer. In a common bridge arrangement, one end appears inside the container and the other attaches to a host-side bridge. A bridge learns source MAC locations and forwards Ethernet frames toward the relevant port; unknown destinations and broadcasts follow bridge behavior rather than application service names. See [veth(4)](https://man7.org/linux/man-pages/man4/veth.4.html).

{{NET_BRIDGE}}

The bridge is a software layer-2 switching component. It is not itself the application's HTTP proxy. The host may also have an IP address on the bridge and act as a router for traffic leaving its subnet. These switching and routing roles coexist but answer different questions: which bridge port receives this frame, and which next hop reaches this IP destination?

A same-host container-to-container exchange can remain entirely inside the kernel and never touch the physical NIC. This explains why physical-interface packet capture alone can miss it. It also explains why a broken internet route does not necessarily break communication between two containers on the same bridge.

**Benefit:** low setup overhead and convenient single-host service communication. **Cost:** a shared switching domain and host-controlled forwarding policy. A bridge membership decision is not a per-request authorization decision.

## 11.7 · IPAM, subnets, routes, and neighbor discovery

IP address management allocates addresses from configured pools. Allocation must fit the surrounding network: a Docker subnet that overlaps a corporate VPN destination can cause the wrong local route to win. An address that is unique within one Docker network is not necessarily globally unique across laptops, hosts, or connected sites.

The route lookup decides whether a destination is directly connected or requires a gateway. For an IPv4 destination on the same Ethernet segment, ARP resolves the destination to a link-layer address. For a routed destination, it resolves the next hop instead. IPv6 uses Neighbor Discovery, with its own control traffic and address configuration rules.

For example, if Journey is `172.30.10.2/24` and the database is `172.30.10.3`, Journey can deliver through the local segment. A destination on another subnet normally requires a route through a gateway. Hardcoding these illustrative values into application configuration would couple the app to allocation details; service discovery is the better application-level contract.

Plan address pools centrally when many Docker hosts, VPNs, and routed container networks must coexist. Do not copy an example CIDR into production simply because it is private address space. Private ranges can conflict with other private ranges just as readily.

## 11.8 · User-defined bridge versus the default bridge

A user-defined bridge gives an application an explicit membership boundary and network-scoped name resolution. The built-in default `bridge` has different discovery behavior; do not assume names resolve there as they do on a custom network. Published ports expose selected listeners beyond the local network under the chosen configuration. See [bridge driver behavior](https://docs.docker.com/engine/network/drivers/bridge/).

Operationally, named networks express intent. A project network named by Compose is easier to inspect than several unrelated services implicitly placed together. Network aliases can represent service roles, but overlapping aliases can produce ambiguous answers. An alias is not a unique cryptographic identity.

A useful web/database topology attaches both services to a backend network and publishes only the web service. This reduces accidental external exposure. It does not make the database inaccessible to everything on the execution host, nor does it authenticate the web process. Another authorized container attached to that backend may obtain network reachability too.

For a single development application, a custom bridge is usually simpler than host networking or an overlay. Its constraints become significant when clients need direct routed addresses, network appliances impose MAC policies, or the service spans hosts. At that point, choose a new architecture deliberately instead of extending assumptions from the default local case.

## 11.9 · DNS: names, scopes, caches, and connection pools

On user-defined networks, Docker provides an embedded DNS resolver, commonly exposed at `127.0.0.11` inside the container. It resolves eligible container/service names and forwards other queries through configured resolution paths. The default bridge instead inherits different resolver behavior. See [Docker networking and DNS](https://docs.docker.com/engine/network/).

{{NET_DNS}}

Name lookup precedes connection establishment; it is not continually repeated for every byte. A connection pool can keep using an already connected socket after a DNS answer changes. When a database container is replaced, applications need bounded connection lifetimes, reconnect logic, and sensible retry policies. A stable service name is useful, but it does not preserve an old TCP session.

Diagnose resolution from the failing process's environment. A successful lookup on the host says little about the resolver file, search suffix, or resolver library inside a minimal container. Some tools use a different resolution path from the application's runtime. Check both the raw DNS answer and an actual application connection.

DNS is also distinct from readiness. A newly created database endpoint can have an address before initialization completes. An answer proves that naming metadata exists; readiness probes and successful authenticated queries prove more.

## 11.10 · Trace one: Journey calls its database

{{NET_EASTWEST}}

Journey resolves `db`, chooses a destination address, and opens a connection to port 5432. Its route selects the appropriate interface. Frames cross the veth pair and the shared bridge to the database attachment. The destination kernel networking context delivers matching traffic to PostgreSQL's listening socket.

There is no requirement to publish PostgreSQL's port on the host for this path. Publishing `15432:5432` creates an additional entry point; Journey still uses `db:5432` on the shared network. Confusing the host port with the container port is a frequent source of avoidable failures.

Follow the response too. A request reaching PostgreSQL is insufficient if a policy, asymmetric route, or middlebox breaks the reply. For TCP, inspect handshake completion before blaming the SQL layer. Once the connection is established, distinguish TLS negotiation, authentication, database selection, and query execution.

**Diagnostic thought experiment:** `db` resolves correctly, a TCP connection succeeds, but login fails. Network transport has delivered the attempt. Investigate credentials and database access rules before changing bridges, NAT, or Docker's DNS configuration. Layered diagnosis keeps a security fix from becoming an accidental exposure change.

## 11.11 · Trace two: a published host port reaches the app

{{NET_INGRESS}}

Consider a Linux bridge container listening on port 8080, published with `-p 127.0.0.1:18080:8080`. The caller reaches the host endpoint. The configured forwarding path sends traffic to the container endpoint. In common kernel-NAT paths, destination translation changes the destination tuple; connection tracking supports the matching return transformation. Local-origin traffic can traverse different hooks from traffic arriving at a physical interface. A proxy may participate in some configurations.

`EXPOSE` is image metadata. It neither starts a listener nor creates this mapping. Omitting the host address typically broadens publication to host interfaces. Current documentation also identifies a localhost-publication exposure caveat in releases older than 28.0.0. IPv6 and routed gateway modes add further distinctions. See [port publishing](https://docs.docker.com/engine/network/port-publishing/).

A reviewable service contract includes all four items: host bind address, host port, destination container port, and transport protocol. UDP and TCP mappings are separate. A healthy TCP mapping does not prove a UDP-based service works.

Test from the intended client location. Host-local success proves a different path from a remote client's success. If the daemon runs remotely, the publication belongs to that remote host; your laptop's localhost remains your laptop's endpoint.

## 11.12 · Trace three: outbound traffic and NAT state

For an external destination, the container route normally selects a gateway. On a conventional private bridge, the execution host forwards the packet toward its uplink and often performs source masquerading. The external service sees an address representing the host-side egress path rather than the container's private address. Replies must return through compatible state and routing.

NAT rewrites addresses or ports; it does not encrypt data, validate certificates, or establish user identity. Many containers can share one egress address. Consequently, an upstream allowlist for that address may implicitly admit workloads beyond the one you intended. Fine-grained service authorization belongs at a different layer.

Connection tracking consumes finite resources. High connection churn, too many concurrent flows, or long-lived stale entries can create failures even while CPU and memory charts look ordinary. Other limits include ephemeral source ports, application file descriptors, upstream rate limits, and NAT device capacity beyond the Docker host.

An expert diagnosis measures new-connection rates, established connections, retransmissions, and timeouts, rather than testing only with one successful `curl`. Connection reuse can reduce overhead, but an unbounded pool can amplify resource exhaustion. Choose pool sizes with the database and upstream limits in view.

## 11.13 · Firewall architecture: routing is not authorization

{{NET_FIREWALL}}

On Linux, Docker configures host firewall rules for bridge connectivity and publication. With the iptables backend, the documented `DOCKER-USER` chain provides a policy insertion point before Docker's forwarding rules. Packets may already have undergone destination translation there; matching the original destination can require connection-tracking fields. See [Docker with iptables](https://docs.docker.com/engine/network/firewall-iptables/).

Docker's documentation currently describes its nftables backend as experimental, introduced in Engine 29.0.0, with overlay/Swarm limitations. It uses a different rule model; there is no equivalent instruction to blindly edit a `DOCKER-USER` chain. Verify the installed backend and current support before designing host policy. See [Docker with nftables](https://docs.docker.com/engine/network/firewall-nftables/).

The design principle is stable even when implementations change: identify the packet hook, address tuple at that hook, policy ordering, and return-path treatment. A host firewall tool that mainly manages traffic addressed to local processes may not apply the policy you expect to forwarded container traffic.

Do not disable Docker's rule management as a generic repair. First capture the effective routing and firewall state, identify the conflicting policy, and test the narrow correction. A change that makes the app reachable by removing all filtering has changed the security contract, not merely fixed a connection.

## 11.14 · Several networks: segmentation and gateway selection

A reverse proxy can join a frontend network and an application network. Journey can join the application network and a database network. PostgreSQL can join only the database network. This reduces direct attachment between unrelated roles and makes the intended paths visible in configuration.

{{NET_SEGMENTATION}}

A multi-homed container receives several interfaces and routes. Which interface carries traffic depends on destination routes and the chosen default gateway; interface order is not a durable policy. Docker exposes gateway-priority configuration in supported versions. Inspect actual routes after changing attachments instead of assuming the first declared network always wins.

An `internal` network is useful for limiting ordinary external connectivity through that network. It is not a universal no-exfiltration guarantee: another attached network, a deliberately provided proxy, host access, or privileged reconfiguration can create an alternate path. Likewise, a dual-homed application can act as a relay in its own code without enabling kernel IP forwarding.

Design each permitted conversation explicitly. For example, “proxy → Journey HTTP; Journey → PostgreSQL; PostgreSQL → backup service under controlled policy” is more useful than “three networks means secure.” Test denied paths as well as allowed paths, and retain database authentication even when the network membership is narrow.

## 11.15 · Host, none, and shared-container network modes

| Mode | Mechanism | Benefit | Cost or limitation |
| --- | --- | --- | --- |
| `host` on native rootful Linux | Join host network namespace | Direct host-stack access; avoids bridge translation | Port conflicts and loss of that namespace boundary |
| `none` | Separate network context without ordinary external attachment | Useful for tasks requiring no network | Loopback still exists; supplied sockets or shared resources need separate review |
| `container:ID` | Join another container's network context | Sidecar diagnostics or tightly coupled local communication | Shared ports, loopback, routes, and a lifecycle dependency |

Native host networking does not give a container a separate container IP, and published-port options are unnecessary there. Docker Desktop supports opt-in host networking in supported versions with layer-4 limitations; it is not identical to exposing every native host interface to a Linux process. See [host network driver](https://docs.docker.com/engine/network/drivers/host/).

Sharing networking does not automatically share mounts, PIDs, or user identity. A diagnostic sidecar can inspect a shared network context while retaining its own installed tools and root filesystem. That makes it useful, but those tools receive real access to the target's networking environment. Keep their image and privilege scope deliberate.

Choose `none` for an offline transformation whose inputs and outputs arrive through files. Choose host mode for a justified integration requirement, not merely to avoid understanding a failed port mapping.

## 11.16 · Overlay architecture: a network across hosts

{{NET_OVERLAY}}

An overlay connects endpoints across an underlying routed network. In Docker's multi-host implementation, VXLAN encapsulates an inner Ethernet frame inside an outer transport packet. The outer network delivers between hosts; the receiving endpoint decapsulates and delivers the inner traffic to the destination environment. Overlay identifiers keep logical networks distinguishable over shared transport.

Swarm membership and distributed networking state support Docker overlay networks. Standalone containers can join an appropriately created attachable overlay on participating hosts. The standard coordination and transport requirements include TCP 2377, TCP/UDP 7946, and UDP 4789, subject to configuration. Open them only across the intended trusted infrastructure. See [overlay driver requirements](https://docs.docker.com/engine/network/drivers/overlay/).

The architecture is useful when service placement changes across nodes and applications should not encode host addresses. Its cost is a larger failure surface: membership, endpoint state, underlay routes, firewall policy, encapsulation overhead, and application behavior can all fail independently.

A pair of healthy containers on different nodes does not prove that the network between those nodes is healthy. Compare same-node and cross-node traffic. If only cross-node requests fail, inspect the underlay and encapsulation path before changing the application image.

## 11.17 · Swarm service discovery, routing mesh, and encryption

Do not collapse three mechanisms into “the overlay.” An overlay supplies endpoint connectivity. Service discovery can return a virtual IP or task addresses according to service mode. A published Swarm service can use the routing mesh so a connection arriving at a node is forwarded to an eligible task, including one on another node. These add forwarding and selection behavior above simple endpoint reachability. See [Swarm ingress networking](https://docs.docker.com/engine/swarm/ingress/).

An HTTP request can therefore cross more than one relevant hop: external client → entry node → selected task node → task. A task's source-address observation may differ from the original client address, depending on the path. Logging and allowlisting need to account for this; trusting arbitrary forwarded HTTP headers is not a substitute for a trusted proxy configuration.

Swarm control-plane security does not mean every application's overlay payload is automatically encrypted. Docker offers encrypted overlay data transport using an explicit option, with performance and platform limitations. Application TLS remains useful for authenticating services and protecting data across boundaries outside that overlay.

Selection is also not application-level readiness in the broad sense. A task may accept TCP while a critical dependency fails. Model readiness, health, retries, and draining together so a rolling update does not become a burst of failed transactions.

## 11.18 · Macvlan and IPvlan: integrate with the underlay

Macvlan gives container interfaces their own MAC identities on the parent network. It suits some legacy appliances or LAN integrations but requires infrastructure that permits the additional MACs. Native host-to-macvlan-child communication is restricted by the Linux arrangement; an explicit host-side attachment or another suitable network is needed when that conversation is required. See [macvlan](https://docs.docker.com/engine/network/drivers/macvlan/).

IPvlan shares the parent interface's MAC while separating endpoints by IP. Its L2 and L3 modes make different assumptions about adjacency and routing; L3 deployments require upstream routes for the container subnets. See [IPvlan](https://docs.docker.com/engine/network/drivers/ipvlan/).

{{NET_UNDERLAY}}

**Macvlan advantage:** a container can resemble a directly attached LAN participant. **Macvlan cost:** switch limits, cloud restrictions, address coordination, and host communication surprises. **IPvlan advantage:** reduced MAC proliferation and deliberate routed designs. **IPvlan cost:** responsibility for correct underlay integration and a less familiar operational model.

Neither architecture should inherit a bridge-NAT security assumption. A directly reachable container address needs policy at the actual traffic path. Coordinate DHCP/address reservations, VLAN membership, router configuration, monitoring, and failure recovery with the network owner. These drivers are infrastructure choices, not portable replacements for every developer's bridge network.

## 11.19 · Docker Desktop, rootless, and remote contexts

{{NET_PLATFORM}}

Docker Desktop runs Linux containers behind a Linux VM and host integration components. The native OS firewall may observe backend processes as the origin of traffic; the Linux bridge is not necessarily an interface on the native OS. Host publication crosses the Desktop forwarding boundary. See [Desktop network architecture](https://docs.docker.com/desktop/features/networking/).

Rootless Docker runs without a root daemon in the host's initial user namespace. Its network transport commonly involves RootlessKit and a userspace backend, with backend-specific port, performance, and source-address behavior. “Host” inside a rootless arrangement may refer to a nested namespace, not unrestricted native host networking. See [rootless troubleshooting and networking](https://docs.docker.com/engine/security/rootless/troubleshoot/).

A remote Docker context changes which machine creates the network. Build, run, and inspect operations can succeed while a local browser cannot reach the remote daemon's loopback publication. An explicit SSH tunnel or a deliberately exposed remote endpoint solves a different problem from changing the container's internal listener.

Windows containers have Windows networking implementations rather than Linux veth and namespace internals. The portable concepts are endpoint ownership, routing, publication, and policy; the Linux commands in this chapter are not universal Windows diagnostics.

## 11.20 · IPv6, MTU, VPNs, and proxies

Dual-stack operation needs valid addressing, routing, DNS answers, listeners, and firewall policy for both families. An AAAA answer can cause a client to attempt IPv6 even when only IPv4 was tested. Distinguish address-selection delays from application latency, and verify whether a publication is IPv4, IPv6, or translated between them under the installed configuration.

Encapsulation reduces usable payload size. If an underlay supports 1500-byte packets, an overlay cannot assume the same inner MTU after adding headers. The exact overhead depends on protocol and encryption. Broken path-MTU discovery can produce a characteristic symptom: small requests work while large responses or TLS handshakes stall. Do not permanently “fix” this by disabling encryption; measure the path and configure an appropriate MTU.

A VPN can install more-specific routes that overlap Docker ranges or change DNS servers and search domains. A corporate HTTP proxy introduces a separate application-layer hop. The daemon pulling an image and the application making HTTPS requests may need different proxy settings. `NO_PROXY` must describe the destinations that should bypass the proxy according to the consuming client's syntax.

Build a path inventory before changing settings: client namespace → local route → Docker forwarding/backend → VPN/proxy → destination. This turns an ambiguous “Docker has no internet” report into a testable boundary failure.

## 11.21 · Security: reachability, identity, and resource limits

A successful network connection establishes a communication path. It does not establish that the peer is authorized to read customer records. Use service credentials or mutual TLS where appropriate, validate server identities, and keep authorization close to the protected operation. Network segmentation reduces reachable attack surface; application authorization limits what reachable clients can do.

Remove unnecessary network-related capabilities. `NET_ADMIN` permits significant changes within the applicable network context; `NET_RAW` enables raw packet operations with implications that depend on the surrounding network. Granting them to make a diagnostic command work can materially change the container's authority. A production app rarely needs the same privileges as a network debugging toolbox.

Bandwidth and latency are shared resources. CPU limits can constrain a busy proxy but are not precise network quotas. Queueing, NIC limits, host traffic control, and upstream service limits need their own design. A container consuming connection-tracking capacity can affect others without exceeding its application memory limit.

Finally, administrative access to Docker itself changes the threat model. Someone who can create privileged containers or attach workloads to protected networks may be able to bypass the segmentation you intended. Protect the control plane as well as the packet path.

## 11.22 · An evidence-driven troubleshooting sequence

{{NET_DIAGNOSIS}}

| Evidence | Likely next investigation | What it does not prove |
| --- | --- | --- |
| Name lookup fails | Resolver configuration, scope, upstream DNS | That the destination server is down |
| TCP immediately refused | Listener, destination, explicit reject | That every firewall allowed the request |
| TCP times out | Route, dropped traffic, return path, congestion | Which hop dropped it |
| TCP works, TLS fails | Certificate identity, trust, protocol, clock | Database credentials are correct |
| Authenticated request fails | Permissions, application state, dependency | A network reconfiguration will help |
| Small transfers work, large stall | MTU, loss, retransmission, buffering | That DNS is the cause |
| Works until recreation | Cached IPs, stale sockets, discovery and retries | That container IPs should be fixed forever |

Start at the failing caller and make one observation per layer. Keep the same destination, protocol, and namespace when comparing tests. A host-side ping is not a substitute for a container-side authenticated database connection.

For packet capture, choose the boundary you are investigating: container interface, host veth, bridge, uplink, or overlay underlay. Capture only traffic you are authorized to inspect. Payloads can contain credentials or private data. Prefer metadata and a tightly scoped filter when that is enough to answer the question.

## 11.23 · Lab preparation and execution assumptions

The next seven labs use Linux containers and a reachable Engine. Commands use a POSIX shell and `alpine:3.22` as a small teaching image. Pulling it requires network access unless cached. Tags are convenient for learning; use reviewed digests for controlled environments. These labs were syntax-checked while authoring, **not executed against a live Docker Engine**; results below are expected observations.

Run Labs 1–7 in the same shell. Unique prefixes avoid collisions with existing containers. Do not substitute an existing production network into the examples. No host firewall rules, daemon configuration, or privileged containers are required.

```sh
set -eu
NET_RUN="journey-net-$(date +%s)-$$"
NET_A="$NET_RUN-a"
NET_B="$NET_RUN-b"
NET_WEB="$NET_RUN-web"
docker context show
docker version
docker pull alpine:3.22
docker network create "$NET_A"
docker network create "$NET_B"
```

Record the Engine version, context, and whether this is Desktop or rootless. Those facts explain why a native-host interface or process ID may not be available locally. A failed pull is a daemon/distribution-path problem; it does not yet test the application network you just planned.

## 11.24 · Lab 1: inspect a network and its endpoint

```sh
docker run -d --name "$NET_WEB" --network "$NET_A" \
  --network-alias web alpine:3.22 sh -c \
  'mkdir -p /www; printf "Journey network lab\n" > /www/index.html; exec httpd -f -p 8080 -h /www'
docker network inspect "$NET_A"
docker inspect --format '{{json .NetworkSettings.Networks}}' "$NET_WEB"
docker exec "$NET_WEB" sh -c 'ip address; ip route; cat /etc/resolv.conf'
```

Identify the subnet and gateway in the network record, then match the container's attachment and interface addresses. Treat actual interface names as observations, not constants. The address output belongs to the container namespace; the network object belongs to the daemon.

The server binds port 8080 inside that namespace. Nothing in this command publishes a host port. If a host can directly reach its private address on native Linux, that is a consequence of the host's route and policy, not an implicit `-p` option.

## 11.25 · Lab 2: service DNS and the correct destination

```sh
docker run --rm --network "$NET_A" alpine:3.22 \
  sh -c 'nslookup web; wget -T 5 -qO- http://web:8080'
docker run --rm --network "$NET_A" alpine:3.22 sh -c \
  'if wget -T 3 -qO- http://127.0.0.1:8080; then echo unexpected-listener; else echo expected-private-loopback; fi'
```

The first request should print the message from the web server. The second targets the temporary client's own loopback and should fail because that container has no server there. The expected failure is the evidence: both clients are on the same Docker network, yet their localhost does not become the web container's localhost.

If name resolution succeeds but HTTP fails, verify that the server remains running and has completed startup. `docker run -d` reports process creation, not HTTP readiness. Repeating a request after checking logs is reasonable; hiding indefinite retries inside a test makes the failure harder to interpret.

## 11.26 · Lab 3: network membership and shared namespaces

```sh
docker run --rm --network "$NET_B" alpine:3.22 sh -c \
  'if nslookup web; then echo investigate-unexpected-name; else echo expected-no-network-alias; fi'
docker run --rm --network "container:$NET_WEB" alpine:3.22 \
  wget -T 5 -qO- http://127.0.0.1:8080
```

The first network has the Docker alias; the second does not. An unexpected successful lookup can also come from an external DNS search domain, so inspect the returned address rather than accepting the word “resolved” as proof of membership. This experiment checks naming scope, not every possible route or firewall bypass.

The second command joins the server's network namespace. Loopback now reaches that server, while the client's filesystem still comes from its own image. This is a precise demonstration that network sharing and filesystem sharing are independent configuration choices.

## 11.27 · Lab 4: publish to a dynamically selected local port

```sh
NET_PUB="$NET_RUN-published"
docker run -d --name "$NET_PUB" --network "$NET_A" \
  -p 127.0.0.1::8080 alpine:3.22 sh -c \
  'mkdir -p /www; printf "Published Journey\n" > /www/index.html; exec httpd -f -p 8080 -h /www'
docker port "$NET_PUB" 8080/tcp
```

Docker chooses an available host port. Use the reported address with a browser or `curl` **on the daemon host**, or through Desktop's local integration when using a local Desktop context. For a remote context, that reported localhost belongs to the remote host. Dynamic selection avoids assuming port 18080 is free.

The server listens on its container interfaces; publication specifies a separate host endpoint. Inspecting one does not replace inspecting the other. This also illustrates why placing `EXPOSE 8080` in a Dockerfile would not reproduce the command's external mapping.

## 11.28 · Lab 5: attach, inspect, and detach a second network

```sh
docker network connect --alias web "$NET_B" "$NET_WEB"
docker exec "$NET_WEB" sh -c 'ip address; ip route'
docker run --rm --network "$NET_B" alpine:3.22 \
  wget -T 5 -qO- http://web:8080
docker network disconnect "$NET_B" "$NET_WEB"
```

The temporary client on network B can now use the explicitly supplied alias and connect. Compare the server's interface and route output before and after attachment. Do not infer default-route behavior from interface numbering. The experiment changes membership without rebuilding the image or changing the server's code.

After detachment, new B-network requests should lose that attachment-based path. Existing sockets can exhibit timing and failure behavior determined by the kernel and application; a connection pool needs to handle that transition. Endpoint management is not a transactional application handoff protocol.

## 11.29 · Lab 6: no network and capability scope

```sh
docker run --rm --network none --cap-drop ALL alpine:3.22 \
  sh -c 'ip address; ip route; cat /proc/net/route'
```

Expect loopback but no ordinary external interface or default route. Reading these facts does not require the power to change them. This makes a useful distinction between observation and administration.

The container can still read its root filesystem and execute installed code. `--network none` does not make the root read-only, prevent a mounted output directory from being modified, or impose a CPU budget. Combine independent controls according to the job. An offline image conversion might need a read-only input mount, one writable output mount, a memory limit, and no network; each flag addresses a separate resource.

## 11.30 · Lab 7: compare namespace identities, then clean up

```sh
docker exec "$NET_WEB" readlink /proc/self/ns/net
docker run --rm --network "container:$NET_WEB" alpine:3.22 \
  readlink /proc/self/ns/net
docker run --rm --network "$NET_A" alpine:3.22 \
  readlink /proc/self/ns/net
```

The first two observations should identify the same network namespace; the separately attached client should have a different namespace even though it can communicate over the same bridge. Namespace identifiers are runtime observations, not stable application IDs across restarts or hosts.

```sh
# Deletes only the disposable resources created in this lab session.
docker rm -f "$NET_WEB" "$NET_PUB"
docker network rm "$NET_A" "$NET_B"
```

If an earlier command failed, inspect which resources exist and remove only those carrying your recorded prefix. Avoid broad network pruning as a substitute for identifying the experiment's resources. On Desktop or a remote context, the process and namespace identifiers belong to the execution environment, not necessarily your workstation's `/proc` tree.

## 11.31 · Performance: identify the expensive boundary

Start with a workload model: request rate, connection rate, payload sizes, concurrent streams, and acceptable tail latency. A bridge, TLS proxy, overlay, or userspace transport can have different costs, but a generic claim that one mode is “fastest” is not enough to justify changing an isolation boundary.

Benchmark connection establishment separately from steady-state transfer. Measure p50 and p99 latency, retransmissions, CPU usage, and queueing under realistic concurrency. A median improvement can coexist with worse tail latency if a shared queue becomes saturated. Test with the same encryption, payloads, and dependency behavior as production.

Connection reuse, bounded pools, batching, and avoiding unnecessary proxy hops often matter more than removing a namespace. A database bottleneck can make every network mode look slow. Conversely, a small CPU-limited proxy can throttle otherwise healthy services.

Record the full platform: native or Desktop, rootful or rootless, kernel and Engine versions, driver, MTU, firewall backend, and hardware. Without that context, benchmark numbers cannot explain which component should change or what security and operational costs the change introduces.

## 11.32 · Choosing an architecture for real workloads

| Workload | Starting architecture | Reason to reconsider |
| --- | --- | --- |
| Local web app and database | User-defined bridge; web published to loopback | Remote collaborators need a deliberately controlled entry point |
| Single-host production services | Explicit networks plus reverse proxy and policy | Host becomes a capacity or availability boundary |
| Offline batch transformation | `none` with explicit file inputs/outputs | Task genuinely needs an authenticated remote dependency |
| Diagnostic sidecar | Shared target network namespace | Tool needs privileges beyond the permitted inspection scope |
| Multi-node Swarm application | Overlay plus documented service publication | Underlay constraints, scale, or operational requirements differ |
| Legacy LAN appliance | Reviewed macvlan or IPvlan design | Switch/cloud policy or host communication conflicts |
| Host-integrated network service | Carefully justified host mode | Direct namespace sharing exposes unnecessary host services |

An architecture decision should say who can reach whom, which component enforces that decision, and how the decision is tested. Include failure behavior: node loss, DNS loss, certificate rotation, VPN reconnect, and service recreation. A diagram of the happy path is only half the operational design.

## 11.33 · Expert review questions and worked answers

**Why can two bridge containers both listen on port 8080, while two host-mode containers conflict?** Separate network namespaces have separate local port spaces. Joining the same host namespace removes that separation for the listeners.

**Does no published port mean no reachable service?** No. Same-network peers and the execution host can have other paths, and routed architectures can expose container addresses. Publication describes one entry mechanism.

**Does an encrypted overlay replace TLS?** It protects a particular transport segment under its own trust model. TLS can authenticate application peers and protect other segments. The requirements overlap but are not identical.

**Why does a renamed service break only some clients?** Clients may retain cached resolution results, old configuration, or long-lived connections. Compare the state of each caller rather than assuming every request resolves afresh.

**A container uses separate mounts but shared networking. Is that contradictory?** No. Namespace memberships are independently selected. The network topology and filesystem topology can be shared in different combinations.

**What must an expert trace include?** Caller namespace, resolved address, chosen route, any translation or proxy, destination listener, application identity checks, and the return path—with platform-specific qualifications at each step.

## 11.34 · References and the transition to storage

The main references are Docker's [networking overview](https://docs.docker.com/engine/network/), [bridge](https://docs.docker.com/engine/network/drivers/bridge/), [host](https://docs.docker.com/engine/network/drivers/host/), [overlay](https://docs.docker.com/engine/network/drivers/overlay/), and [publication](https://docs.docker.com/engine/network/port-publishing/) documentation. Linux's [network namespace](https://man7.org/linux/man-pages/man7/network_namespaces.7.html) and [veth](https://man7.org/linux/man-pages/man4/veth.4.html) manuals explain the kernel mechanisms.

For deployment-specific behavior, use the current [iptables](https://docs.docker.com/engine/network/firewall-iptables/), [nftables](https://docs.docker.com/engine/network/firewall-nftables/), [Desktop](https://docs.docker.com/desktop/features/networking/), and [rootless](https://docs.docker.com/engine/security/rootless/troubleshoot/) documentation. Recheck version-dependent behavior before applying firewall, gateway, or driver configuration to a real host.

Chapter 12 applies the same reasoning to files. A path is meaningful inside a process's mount view, just as localhost is meaningful inside its network context. But a private path view can point to shared data. The next chapter follows that distinction from mount construction through file permissions, writes, backups, and recovery.
