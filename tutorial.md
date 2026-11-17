# 01 | Foundations | The journey begins on your laptop

Docker is easiest to understand when you first understand the problem it tries to solve: **how do we move a working application, together with the assumptions it makes about its environment, from one machine to another?** A source-code repository does not fully describe a running system. It leaves out the interpreter, operating-system libraries, services, permissions, environment variables, filesystem layout, network topology, and often the exact steps used to prepare the machine.

This tutorial follows a small Python web application called **Journey**. It starts as a local process, becomes an image, runs as a container, connects to PostgreSQL, and eventually becomes a candidate for a production delivery pipeline. Python is a teaching vehicle; the same reasoning applies to Node.js, Java, Go, PHP, Ruby, and .NET.

## How to use this book

Read chapters 1–6 for the conceptual journey, 7–15 while building the lab, and 16–24 for advanced engineering and operational judgment. Chapters 25–28 provide practice, assessment, reference material, and sources. You need basic terminal familiarity and a rough understanding of HTTP; no Docker knowledge is assumed.

Every code block is labeled by language or filename. Commands assume a macOS/Linux or WSL POSIX shell. Windows PowerShell has different quoting, path, and continuation rules; use a WSL shell for the labs. Commands without a registry placeholder are intended to be usable as shown once their prerequisites are met. Commands with `YOUR_NAMESPACE`, `YOUR_HOST`, or `DIGEST` require your own values.

The main HTML, Chapter 4's nine companion pages, and the dedicated Chapter 5, Chapter 6, Chapter 7, and Chapter 9 reading pages work offline, including navigation, quizzes, diagrams, and the embedded lab download. Keep the `foundations` and `core` folders beside the main HTML so the subchapter links continue to work. Installation, image pulls, package downloads, and source links require internet access. The examples use Linux containers. Native Windows containers have different kernel, image, networking, and compatibility rules.

## What you will be able to explain

- Why a Python virtual environment, a virtual machine, and a container solve different problems.
- What the Docker client, Engine, BuildKit, containerd, runtime, registry, and Compose each do.
- How image layers, caches, namespaces, cgroups, ports, and volumes interact.
- How to debug an unhealthy service without guessing or deleting its data.
- What changes when a local demo becomes a production service.

**The central model:** an image packages a userspace filesystem and configuration; a container runs processes from that image under a runtime configuration; the host provides the kernel and resources. Deployment correctness depends on all three.

# 02 | Foundations | Traditional local web development

Imagine a team building an online bookstore. Each developer installs a language runtime, a package manager, PostgreSQL, and perhaps Redis and a reverse proxy. The operating system starts background services. The application reads configuration from a local file and listens on a port such as 8080.

```text
Browser → localhost:8080 → application process
                              ↓
                         localhost:5432 → PostgreSQL process

All processes use the developer's operating system and local files.
```

When a browser opens `http://localhost:8080`, it resolves the hostname to a loopback address, opens a TCP connection, and sends an HTTP request. The application accepts the connection, performs work, perhaps opens another connection to the database, and returns a response. None of this requires Docker.

## A typical local workflow

After downloading and extracting the companion lab, enter its `docker-lab` folder. The local application initially needs no database:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

In a second terminal:

```sh
curl -fsS http://127.0.0.1:8080/
curl -fsS http://127.0.0.1:8080/healthz
```

Expect JSON with a greeting and the machine's hostname, followed by an alive status. `Ctrl+C` stops the development server. The local Flask server is for development; the container examples use Gunicorn, which manages worker processes. Gunicorn targets Unix-like environments; use WSL on Windows.

## The environment is part of the program

Consider a package that wraps a C library. Its behavior may depend on the Python package version, the compiled extension's architecture, the linked C library, and the OS ABI. A requirements file pins only some of those inputs. A database migration can also depend on a server feature that exists in one PostgreSQL version but not another.

An application is therefore better modeled as:

```text
Observed behavior = code + dependencies + configuration + data
                  + runtime + OS/kernel behavior + external services
                  + timing + available resources
```

This is a reasoning model, not a numerical equation. The purpose is to ask what changed when behavior changes. Source control tracks code well; it does not automatically track every other input.

## Why local development remains useful

Running directly on the host gives fast edit cycles, simple debugger access, and fewer infrastructure layers. A small static site or a script may need nothing more. Containerization should solve a concrete coordination or deployment problem, not serve as a prerequisite for writing software. A useful intermediate arrangement is a host-run application with containerized dependencies.

# 03 | Foundations | Why “works on my machine” happens

The phrase usually describes an **unrecorded difference**, not mysterious behavior. Reproducing a bug means identifying the relevant difference and controlling it.

| Failure | Hidden difference | Why it matters |
| --- | --- | --- |
| Package installs on one laptop only | Compiler or system headers | A native extension must compile against compatible libraries |
| Database query fails on staging | Different database major version | SQL syntax, extensions, or behavior differ |
| App cannot bind to 8080 | Another local process owns the port | Port ownership belongs to a network namespace |
| File is present locally but missing on Linux | Case-insensitive versus case-sensitive path handling | `Config.json` and `config.json` may be different files |
| CI passes, production fails | Different dependency resolution | Loose ranges or mutable package repositories changed the dependency graph |
| App crashes only under load | CPU/memory/connection limits | Resource assumptions were never tested |
| Deployment breaks after manual hotfixes | Configuration drift | The server no longer matches its recorded setup |

## Conflicting projects

Project A needs one database version and Project B needs another. Installing both is possible, but you must manage separate directories, ports, services, credentials, and upgrades. Every new dependency increases the combinations a developer must coordinate. The issue is not that local installations are inherently bad; it is that their state is usually shared and changes over time.

## Snowflake servers and configuration drift

A server becomes a snowflake when its essential setup lives in someone's memory. An engineer logs in, installs a library, adjusts a config file, and restarts a process. The service works, but the next server does not receive the same steps. Recovery then depends on reverse engineering a live machine.

Configuration management improves this by expressing the intended machine state in code. Immutable delivery goes further: construct a new versioned artifact, test it, and replace the old runtime with the new one. That does not eliminate configuration management; hosts, networking, and credentials still require it.

## What Docker improves—and what remains

An image captures more environmental inputs than source code alone. It reduces dependence on manually installed host libraries and makes artifact promotion practical. It does **not** freeze an external API, production data, the kernel, CPU features, DNS, time, or cloud permissions. A reproducible image can still fail because its runtime environment differs.

Before adding Docker, write down one failure you want to prevent. For example: “Every developer and CI job must use the same PostgreSQL major version and initialize the same schema.” This gives you a success criterion you can actually test.

# 04 | Foundations | The approaches before and beside containers

There is no single ladder on which every newer tool replaces every older one. Several approaches address different dimensions of the environment problem, and teams often combine them.

## Nine approaches, nine detailed subchapters

Each approach below opens a separate HTML page with its own technical explanation, worked example, detailed advantages and disadvantages, failure analysis, and decision guidance. Read them in order to follow the progression, or choose the boundary you want to understand. Every page links back here and forward to the next approach.

{{APPROACHES}}

## Compare the boundaries

| Approach | What it controls well | What it does not automatically control | Good fit |
| --- | --- | --- | --- |
| README and setup scripts | Documented installation steps | Existing machine state, isolation, reproducibility of remote packages | Small projects, initial onboarding |
| Runtime version managers | Per-project language version | Database services, OS libraries, kernel | Developers working across language versions |
| Python venv / similar package environments | Language package scope | OS-level dependencies or process/network isolation | Host-based application development |
| Lockfiles | Dependency resolution | OS/kernel compatibility, availability of artifacts | Nearly every packaged application |
| Configuration management | Desired server configuration | Strong workload isolation; perfect immutability | Managing hosts and long-lived infrastructure |
| Functional package/build systems | Explicit dependency graphs and isolated build inputs | Every runtime or network-side effect | Strongly controlled development/build environments |
| Virtual machines | Guest operating system and kernel | Cheap sharing of every guest's resources; automatic app delivery | OS testing, stronger boundaries, legacy systems |
| Containers | Packaged userspace and process isolation | A private kernel or complete operational platform | Consistent application delivery and service isolation |
| Managed platforms/serverless | Much of deployment and infrastructure operation | Provider constraints, cold starts, external state | Teams that want to delegate infrastructure work |

## Why a virtual environment is not a container

Activating `.venv` primarily adjusts how Python and its packages are found. The Python process still sees the host's network, filesystem permissions, and kernel. It can collide with another process on port 8080. A container adds resource views and runtime isolation, while still benefiting from dependency locks inside its image.

## Why a setup script is not a reproducible build by itself

A script that installs “the latest package” may produce different results tomorrow. A script that assumes a preexisting directory or package can succeed on the author's machine and fail on a clean one. Reproducibility requires controlling inputs, checking assumptions, and testing from clean environments. Containers make this workflow convenient; they do not make every Dockerfile deterministic.

## A practical migration path

Start with a versioned application and dependency manifest. Containerize only the database if installation friction is the immediate problem. Containerize the application when shared runtime behavior or delivery consistency is valuable. Introduce orchestration when you need capabilities such as multi-host scheduling or automated rollouts. Each step should buy a concrete operational benefit.

# 05 | Foundations | Virtual machines: architecture and isolation

[Open Chapter 5 in its dedicated reading page](foundations/05-virtual-machines-deep-dive.html) for section-by-section navigation. The complete chapter is also included below.

{{VM_CHAPTER}}

# 06 | Foundations | Containers: architecture, components, and isolation

[Open Chapter 6 in its dedicated reading page](foundations/06-containers-deep-dive.html) for section-by-section navigation, ten architecture diagrams, and six inspection labs. The complete chapter is also included below.

{{CT_CHAPTER}}

# 07 | Core Docker | Docker architecture: components, requests, and isolation

[Open Chapter 7 in its dedicated reading page](core/07-docker-architecture.html) for section-by-section navigation, twelve architecture diagrams, and seven inspection labs. The complete chapter is also included below.

{{DK_CHAPTER}}

# 08 | Core Docker | Installation and your first lifecycle lab

Install Docker Desktop for a supported desktop environment, or Docker Engine with Compose and Buildx on a supported Linux distribution. Follow the vendor's [installation matrix](https://docs.docker.com/engine/install/) rather than copying an old repository setup script. Desktop and Engine are related but different installations; do not assume installing a CLI alone creates a running server.

On Linux, access to a rootful Docker daemon is highly privileged. Adding a user to the Docker group is not a harmless convenience permission. Consider rootless mode when it fits your environment. Check organizational requirements for Desktop usage separately from open-source Engine use.

## Preflight

```sh
docker version
docker info
docker compose version
docker buildx version
docker run --rm hello-world
```

Expect a reachable server and the hello-world success message. The first pull needs internet access. If it fails, distinguish daemon connectivity from registry connectivity: a stopped Engine, proxy failure, and registry authentication error need different fixes.

## Start a process, then observe its lifecycle

```sh
docker run --name journey-shell alpine:3.22 sh -c 'echo hello; sleep 30'
docker ps -a --filter name=journey-shell
docker logs journey-shell
docker start journey-shell
docker stop journey-shell
docker rm journey-shell
```

The first command stays attached until the process exits after about 30 seconds. Its container then remains in an exited state. `start` reuses that container and reruns its configured command. `stop` requests termination; `rm` removes the container. If you want another terminal while the process runs, add `-d` to the initial `run`.

{{LIFECYCLE}}

## Flags worth understanding

| Flag | Meaning | Frequent confusion |
| --- | --- | --- |
| `--rm` | Remove the container automatically after exit | Does not mean “remove every named volume” |
| `-d` | Run detached from this terminal | Does not make a short-lived command stay running |
| `-i` | Keep stdin open | Distinct from allocating a terminal |
| `-t` | Allocate a pseudo-terminal | Usually omit in automated pipelines |
| `--name` | Give this container a stable local name | Names must be unique on this daemon |
| `-e KEY=value` | Set a runtime environment variable | Does not rebuild the image |
| `--entrypoint` | Override the image's entrypoint | Remaining arguments may need adjustment |

**A container lives as long as its main process lives.** Running a service that backgrounds itself can make the container exit immediately. Keep the service in the foreground and let the runtime manage its lifecycle.

When following a tutorial, inspect before cleaning up. Avoid broad prune commands while learning; remove only the containers and volumes you created and understand.

# 09 | Core Docker | Images: architecture, layers, tags, and digests

[Open Chapter 9 in its dedicated reading page](core/09-images-layers-digests.html) for section navigation, twelve diagrams, seven labs, and the downloadable offline OCI experiment. The complete chapter is also included below.

{{IM_CHAPTER}}

# 10 | Core Docker | Write a Dockerfile you can explain

A Dockerfile is a build recipe, not a script that runs at every container startup. `RUN` executes during the build. `CMD` and `ENTRYPOINT` describe the process to start later. Confusing these phases is the source of many failed images.

## The first application image

Use `Dockerfile.basic` from the downloaded lab:

{{FILE:Dockerfile.basic}}

This copies dependencies before application code so a source-only edit can reuse the dependency-install step. `WORKDIR` creates a predictable directory. The JSON-array command starts Gunicorn without adding an intermediate shell. `EXPOSE` records intent; it does not publish port 8080 to your computer.

The teaching image runs as the base image's default user. Chapter 16 replaces it with a non-root runtime image. Do not treat the first Dockerfile as the final production design.

```sh
docker build -f Dockerfile.basic -t journey-web:basic .
docker run -d --name journey-web -p 127.0.0.1:8080:8080 journey-web:basic
curl -fsS http://127.0.0.1:8080/
docker logs journey-web
docker stop journey-web
docker rm journey-web
```

Stop the host-run Flask app first, because it already owns port 8080. Expect a new hostname in the JSON response. It identifies the runtime container hostname, not proof of a different physical machine.

## Core instruction reference

| Instruction | Phase and role |
| --- | --- |
| `FROM` | Select a base and begin a build stage |
| `RUN` | Execute a build-time command |
| `COPY` | Add selected context files or files from another stage |
| `ADD` | Has additional transfer/archive behavior; use intentionally |
| `WORKDIR` | Set the working directory for subsequent instructions and runtime defaults |
| `ENV` | Set persisted image environment defaults |
| `ARG` | Declare a build-time input; not a secret mechanism |
| `USER` | Set the user for later build commands and the runtime default |
| `CMD` | Supply the default command or entrypoint arguments |
| `ENTRYPOINT` | Set the executable-oriented startup configuration |
| `HEALTHCHECK` | Define a runtime health probe for Docker |
| `EXPOSE` | Document intended container ports |

The exact syntax and command-combination rules are specified in the [Dockerfile reference](https://docs.docker.com/reference/dockerfile/).

## CMD and ENTRYPOINT with a concrete example

```dockerfile
ENTRYPOINT ["python", "tool.py"]
CMD ["--help"]
```

With no runtime arguments, the process is `python tool.py --help`. With `docker run tool-image --version`, the supplied arguments replace CMD, yielding `python tool.py --version`. With only CMD and no ENTRYPOINT, runtime arguments replace the default command itself. Shell-form startup introduces a shell and can complicate argument and signal handling.

## The context is an input boundary

The final `.` in `docker build ... .` chooses the build context. COPY sources ordinarily come from that context, not arbitrary locations on your disk. Keep it narrow and use `.dockerignore` to exclude credentials, local virtual environments, caches, and build outputs. The lab includes:

{{FILE:.dockerignore}}

Excluding secrets from the context is stronger than hoping every future Dockerfile author remembers not to copy them.

# 11 | Core Docker | Networking: follow the packet

[Open Chapter 11 as a dedicated reading page](core/11-networking-deep-dive.html) for a section sidebar, 12 architecture diagrams, and seven guided networking labs. The complete chapter is also included below.

{{NET_CHAPTER}}

# 12 | Core Docker | Storage: decide what must survive

[Open Chapter 12 as a dedicated reading page](core/12-storage-deep-dive.html) for a section sidebar, 12 architecture diagrams, and seven guided storage labs. The complete chapter is also included below.

{{ST_CHAPTER}}

# 13 | Applied lab | Compose: define the whole application

Compose turns a collection of imperative commands into a versioned application definition. A service describes how to create one kind of workload; a running service can have one or more containers. Top-level volumes, networks, configs, and secrets describe shared resources. The current command is `docker compose`; old tutorials using the standalone `docker-compose` binary may describe a different generation of tooling.

The modern Compose Specification does not require the old top-level `version: "3"` declaration. Validate the file with the installed plugin and inspect its resolved configuration. A Compose file is not automatically a Kubernetes manifest or a Swarm deployment specification.

## The application's source

The complete app below provides a greeting, liveness, readiness, and an atomic database-backed counter. `POST /visits` increments the counter because incrementing changes state; using GET for the mutation would confuse caching and HTTP semantics.

{{FILE:app.py}}

The SQL update performs the increment inside the database, avoiding an application-side read-modify-write race. The connection context commits on success and rolls back on error. This intentionally small app opens a connection per request; a production system should use a bounded connection pool sized against the database's capacity.

## Dependencies and initialization

{{FILE:requirements.txt}}

These are explicit teaching versions, not a claim that they are the newest or free of known issues. They pin top-level dependencies; transitive dependencies still need a complete reviewed lock with hashes for stricter builds. The base image tags in this tutorial also remain mutable.

{{FILE:init.sql}}

The database image runs initialization scripts when creating an empty data directory. Editing this SQL after a volume exists does not automatically migrate the existing database. Use a migration tool for ongoing schema evolution. We deliberately use PostgreSQL 17 and its `/var/lib/postgresql/data` layout; do not change major versions without checking the [official image's path and upgrade requirements](https://hub.docker.com/_/postgres).

## The full Compose definition

{{FILE:compose.yaml}}

The web service alone publishes a port. The database is reachable by services on the Compose network without publishing 5432 to the host. The named volume stores database state. The password file is granted only to services that declare that secret. The web container's root filesystem is read-only, with a writable temporary directory for Gunicorn.

**Local-lab boundary:** `POSTGRES_USER=journey` creates a database superuser in this image. Reusing it for the application keeps the exercise short but is inappropriate for deployment. A deployed system needs a separate least-privileged application role, an owner/migration role, authentication, TLS termination, and managed secret delivery.

## Startup order is not ongoing availability

`depends_on` with `service_healthy` delays dependent startup until a configured probe passes. It does not guarantee that the dependency remains available later. The application still needs sensible timeouts and recovery behavior. Docker explains these conditions in [Compose startup ordering](https://docs.docker.com/compose/how-tos/startup-order/).

Here the database probe uses TCP so it does not accept the image's temporary initialization server as the final service. The web readiness probe checks the schema it actually needs. This is stronger than merely detecting an open port, but does not prove every future transaction will succeed.

## Environment interpolation has two stages

Compose may expand `${NAME}` on the host while processing YAML. `$$` escapes a dollar sign so it can reach a container-side shell. In the database healthcheck, `$${POSTGRES_USER}` is expanded inside the container. A `.env` file can supply Compose interpolation values; it is not automatically equivalent to setting every container environment variable. Use `environment` or `env_file` deliberately.

# 14 | Applied lab | Run, break, recover, and verify

This chapter is the main hands-on exercise. Extract the embedded lab download, enter `docker-lab`, and ensure port 8080 is free. The runtime Dockerfile used by Compose is explained in chapter 16; it is already included in the download.

## Start from a known state

```sh
mkdir -p secrets
printf '%s\n' 'local-demo-only-change-me' > secrets/db_password.txt
docker compose config --quiet
docker compose up --build --wait --wait-timeout 180
docker compose ps
curl -fsS http://127.0.0.1:8080/
curl -fsS http://127.0.0.1:8080/readyz
curl -fsS -X POST http://127.0.0.1:8080/visits
curl -fsS -X POST http://127.0.0.1:8080/visits
```

Expect healthy services, a greeting, a database-mode ready status, and visit counts 1 then 2 on a fresh volume. Existing volumes keep their previous count. The first build can take longer on slow networks; increase the wait timeout after inspecting progress, rather than repeatedly recreating resources without understanding the failure.

The password is explicitly disposable lab data. It is excluded from Git and the build context. Local Compose secrets are mounted files; they do not turn a plaintext host file into a complete secret-management service. See [Compose secret delivery](https://docs.docker.com/compose/how-tos/use-secrets/).

## Prove persistence

```sh
docker compose down
docker compose up -d --wait --wait-timeout 180
curl -fsS -X POST http://127.0.0.1:8080/visits
```

The count increases from its previous value. `down` removed the containers and application network, but retained the named volume. **Destructive reset:** `docker compose down -v` also deletes the project's declared named volume and its data. Use it only when you intentionally want to reset this disposable exercise.

## Simulate a dependency outage

```sh
docker compose stop db
curl -i http://127.0.0.1:8080/healthz
curl -i http://127.0.0.1:8080/readyz
curl -i -X POST http://127.0.0.1:8080/visits
docker compose logs --tail=50 web
docker compose start db
```

Expect `/healthz` to remain 200 while readiness and counter writes return 503. After PostgreSQL finishes starting, retry readiness and the counter. Counts should resume. This shows why process health and dependency readiness are separate signals. It also shows that the app can recover on a later request without a manually coded reconnect loop because it opens a fresh connection each time.

## Inspect the network from the caller

```sh
docker compose exec web python -c \
  "import socket; print(socket.getaddrinfo('db', 5432))"
docker compose exec web python -c \
  "import socket; s=socket.create_connection(('db',5432),3); print('TCP reachable'); s.close()"
docker compose exec db psql -U journey -d journey -c 'TABLE counters;'
```

The first checks DNS, the second checks TCP, and the third checks actual database state. None alone proves the complete application works. Layer observations together.

## A development override

{{FILE:compose.dev.yaml}}

```sh
docker compose -f compose.yaml -f compose.dev.yaml up --build --wait
```

Edit the greeting in `app.py` and request `/` again after Gunicorn reloads. The bind mount exposes only the source file; dependencies remain in the image. Use the same `-f` flags for subsequent commands operating on this configuration. Remove the override from production so deployed code comes from the tested image.

## What the lab intentionally leaves out

There is no public ingress, user authentication, distributed tracing, production backup automation, or HA database. These are separate design responsibilities. A local system that starts successfully is evidence of integration, not evidence of production readiness.

# 15 | Applied lab | Processes, signals, health, and shutdown

The most important process is the initial process in the container's PID namespace. It normally appears as PID 1 inside that namespace. Its exit determines the container's primary lifecycle, and its signal and child-process behavior matter.

## PID 1 is a responsibility

Applications that spawn children may need to reap exited processes. Shell wrappers can also interfere with signal forwarding. Use exec-form startup, or end a necessary shell entrypoint with `exec "$@"` so the application replaces the shell. Docker's `--init` option, or Compose `init: true`, inserts a small init process that helps forward signals and reap children. It does not fix every application shutdown bug.

## Graceful shutdown is a timed protocol

1. Stop sending new requests to the instance.
2. Notify the process with its configured stop signal, typically SIGTERM.
3. Stop accepting new work and let active work finish within a deadline.
4. Flush essential state and close connections.
5. Exit before the runtime's grace period expires, or face forced termination.

The lab sets Gunicorn's graceful timeout to 20 seconds and Compose's stop grace period to 30 seconds. This is an example budget, not a universal value. A reverse proxy or orchestrator must coordinate traffic draining; Docker alone does not remove an instance from every external load balancer.

## Liveness, readiness, and startup

**Liveness** asks whether the process can make progress. **Readiness** asks whether it should receive useful traffic. **Startup** accommodates initialization before normal probes apply. If every database outage triggers a liveness failure, restarting every application replica can create a restart storm without repairing the database.

A Docker HEALTHCHECK records health state. An unhealthy status does not by itself make standalone Docker restart the container. An Engine restart policy reacts primarily to process exit and daemon lifecycle, with policy-specific behavior. See [restart policies](https://docs.docker.com/engine/containers/start-containers-automatically/).

## Restart is not repair

| Policy | Intended behavior | Caution |
| --- | --- | --- |
| `no` | No automatic restart | Useful for learning and many one-shot jobs |
| `on-failure` | Retry nonzero exits, optionally with a limit | Does not repair deterministic bad configuration |
| `always` | Keep the container running with documented manual-stop semantics | A loop can hide a repeated crash |
| `unless-stopped` | Restart except when deliberately left stopped | Still depends on a healthy host |

Our lab deliberately omits a restart policy so failures remain easy to observe. A restart count is a symptom, not a successful availability strategy.

## Exit codes are clues

An exit code of 137 often indicates SIGKILL, which can be caused by an OOM kill or another forced kill. It is not proof of OOM. Inspect `.State.OOMKilled`, timestamps, host memory pressure, and events. Exit 143 often corresponds to SIGTERM, but applications may handle or translate signals differently. Use process evidence rather than memorized code-to-cause mappings.

# 16 | Advanced | Build efficiently and reproducibly

A useful build separates dependencies that rarely change from application files that change often. It also separates tools needed to produce the application from files needed to run it. Optimization starts with understanding the dependency graph, not deleting random files until the image looks small.

## The lab's multi-stage Dockerfile

{{FILE:Dockerfile}}

The builder resolves and produces wheels. The runtime installs those wheels without contacting the package index. The BuildKit bind mount makes the wheel directory available only for that instruction, so the wheel archive itself is not copied into a retained runtime layer. Both stages use the same Python/OS family to reduce binary compatibility surprises.

The final stage creates UID/GID 10001 and runs as that user. Read-only filesystem enforcement and capability restrictions are runtime choices in Compose. This division is deliberate: image defaults and deployment controls solve different parts of the problem.

Docker's [multi-stage build guide](https://docs.docker.com/build/building/multi-stage/) describes selecting artifacts across stages. Our specific wheel layout is one design, not a requirement for every Python app; for compiled languages the final stage may need only the compiled binary and its runtime assets.

## Cache invalidation is a dependency question

{{CACHE}}

If only `app.py` changes, the dependency steps can be reused. If `requirements.txt` changes, wheel production and installation must be reconsidered. A new base image changes the foundation. A cache hit only means the builder considers an earlier result reusable; it does not prove the dependencies are still secure or fresh.

Package cache mounts retain downloaded package data across builds. They improve speed but are not part of the final image's correctness contract. A build should still work with an empty cache. Remote cache exports can help ephemeral CI workers, but restrict who can publish trusted cache artifacts. See [cache optimization](https://docs.docker.com/build/cache/optimize/).

```sh
docker build --progress=plain -t journey-web:runtime .
docker build --progress=plain -t journey-web:runtime .
docker build --pull --no-cache -t journey-web:refresh .
```

The second build should show reuse where inputs match. `--no-cache` bypasses instruction-cache reuse; `--pull` checks base-image updates. Neither turns loose package versions into pinned dependencies.

## Reproducibility has levels

| Level | Controlled inputs | Remaining variation |
| --- | --- | --- |
| Recipe repeatability | Dockerfile and app source | Mutable bases, package resolution, network inputs |
| Dependency reproducibility | Base digests, complete locks, hashes | Toolchain behavior, timestamps, nondeterministic output |
| Hermetic build | Explicit inputs; restricted external access | Determinism of the actual tools and build logic |
| Bit-for-bit reproducibility | Normalized metadata and deterministic toolchain | Must be verified by independent rebuild comparison |

A multi-stage Dockerfile does not automatically achieve the final row. Record what your build actually guarantees.

## Secret access during builds

Never pass a package token through a persistent ENV or a copied credentials file. A conceptual private-package step is:

```dockerfile
RUN --mount=type=secret,id=pip_config,target=/etc/pip.conf,required=true \
    python -m pip wheel --wheel-dir=/wheels -r requirements.txt
```

Supply it with `docker build --secret id=pip_config,src=/path/to/private-pip.conf .`. Secret mounts avoid automatic persistence of the mounted file, but a build command can still leak secrets by copying them or printing them. Secret-value changes do not necessarily invalidate caches. See [BuildKit secrets](https://docs.docker.com/build/building/secrets/).

## Smaller is not automatically safer

Alpine uses musl rather than glibc, which can affect binary wheels and native extensions. Distroless images remove many interactive tools but require a deliberate debugging approach. `scratch` provides no normal userspace; certificates, timezone data, and dynamic-linker requirements still matter. Choose a base for compatibility, maintenance, and threat reduction, then measure size and startup behavior.

# 17 | Advanced | Linux internals: the mechanisms beneath Docker

There is no single Linux “container” system call that implements the whole product. Container behavior emerges from several mechanisms combined with a filesystem and runtime configuration. Distinguish **what a process can see**, **what it can consume**, and **what operations it may perform**.

## Namespaces control views

| Namespace | Separates a view of | Example consequence |
| --- | --- | --- |
| PID | Process IDs | An application can be PID 1 inside but have a different host PID |
| Network | Interfaces, routes, ports | Two containers can each listen on their own port 8080 |
| Mount | Mount tree | The container sees its own root filesystem layout |
| UTS | Hostname/domain-name identifiers | Container hostname can differ from the host |
| IPC | Certain interprocess communication resources | IPC objects can be isolated between workloads |
| User | UID/GID mappings | Container root can map to an unprivileged host identity |
| Cgroup | Cgroup namespace view | A process may see a relative cgroup hierarchy |
| Time | Selected clock offsets | Specialized time isolation; not a claim that every container uses it |

Linux documents these views in [namespaces(7)](https://man7.org/linux/man-pages/man7/namespaces.7.html). Not every container configuration creates every namespace, and some settings intentionally share them. A namespace does not itself reserve CPU or cap memory.

## Cgroups control resource accounting and distribution

Cgroups organize processes into a resource hierarchy. In cgroup v2, controllers expose settings and counters for resources such as CPU, memory, I/O, and process counts. Namespace isolation answers “which processes can I see?”; cgroups answer a different question, such as “how much CPU time can this group receive?”

CPU quota is a time budget over a scheduling period, not a promise of a dedicated core. Memory limits constrain charged memory; reclaim and OOM behavior affect what happens near the limit. Process limits constrain task creation and can stop a fork explosion from consuming the entire host. The authoritative details live in the [cgroup v2 documentation](https://docs.kernel.org/admin-guide/cgroup-v2.html).

## Capabilities, seccomp, and mandatory access control

Capabilities divide some privileged operations into smaller permission units. Seccomp filters system calls. AppArmor and SELinux can constrain access based on policy beyond ordinary file permissions. These mechanisms complement namespaces; none is a substitute for maintaining the host kernel and runtime.

The same image can be run with a restrictive or highly permissive runtime configuration. `--privileged`, device access, host namespace sharing, and sensitive host mounts can radically change its authority. Docker's [security architecture](https://docs.docker.com/engine/security/) discusses the daemon boundary and kernel protections.

## A safe observation lab

```sh
docker run --rm --pids-limit 64 --memory 128m --cpus 0.5 alpine:3.22 \
  sh -c 'id; ps; cat /proc/self/cgroup; cat /proc/1/status | head -n 12'
```

This prints process and cgroup observations without requiring a privileged container. Exact output varies by kernel, cgroup version, and namespace setup. Compare the container's `uname -r` with the actual Linux host kernel only when you are on native Linux. On Docker Desktop, compare against its Linux backend rather than the macOS kernel.

## Root, non-root, and rootless are different

`USER 10001` runs the application as a non-root UID within its container. User-namespace remapping maps container IDs to different host IDs while a rootful daemon remains privileged. Rootless Docker runs the daemon and containers without host root, subject to host prerequisites and feature limitations. See [rootless mode](https://docs.docker.com/engine/security/rootless/).

These are distinct controls. A non-root application connected to a powerful Docker socket can still gain extensive daemon authority. Rootless does not make arbitrary mounted personal files safe from a compromised application running as their owner.

# 18 | Advanced | Performance, limits, and capacity planning

Containers make resource allocation explicit, but do not abolish contention. An application can be CPU-bound, memory-bound, disk-bound, network-bound, or limited by a shared external service. Tune the bottleneck that measurements identify.

## Read limits accurately

`--cpus=1.5` gives an aggregate CPU-time budget roughly equivalent to one and a half cores under the relevant quota mechanism. It does not necessarily bind execution to particular CPUs; CPU affinity is a separate control. Memory limits can trigger termination when the process cannot stay within its budget. Without explicit limits, containers may use resources up to what the host permits. See [resource constraints](https://docs.docker.com/engine/containers/resource_constraints/).

## A capacity example

Suppose an application replica uses 220 MiB at its representative peak, and you give it a 320 MiB limit. Ten replicas imply 3,200 MiB of potential container memory limits, but this is not a complete host budget. You also need memory for the OS, runtime, filesystem cache, sidecars, monitoring, and failure headroom. Actual memory accounting and workload spikes determine whether the margin is adequate.

For the database, multiply replicas by maximum connections per replica. Twenty replicas with a pool of 20 connections can demand 400 connections before administrative sessions and background jobs. Scaling the application can therefore overload a database that was healthy with two replicas.

## Throughput, latency, and queues

Under a stable workload, Little's Law relates average concurrency, throughput, and time in the system: **L = λW**. At 100 requests/second and 0.2 seconds average time, roughly 20 requests are in the system on average. This is an analytical estimate, not a Docker benchmark. If workers handle fewer concurrent requests, queues grow or requests must be rejected.

Do not size from averages alone. Tail latency, dependency stalls, retries, and burstiness determine operational headroom. Add admission control and bounded queues rather than allowing every service to accumulate unlimited work.

## Common performance traps

- **CPU throttling:** more workers can increase contention and tail latency under a small quota.
- **Copy-on-write amplification:** repeatedly modifying large lower-layer files can be costly; keep mutable data in suitable mounts.
- **Desktop file sharing:** many tiny host/container file operations can cross a VM boundary. Benchmark on your actual backend.
- **Emulation:** foreign-architecture builds may be substantially slower than native builds.
- **Log volume:** excessive synchronous logging or unbounded log files can consume I/O and disk.
- **Memory policy:** runtime heap defaults may not fit the container's budget. Leave room for native allocations, stacks, and buffers.

## A measurement workflow

```sh
docker compose stats --no-stream
docker stats --no-stream
docker system df -v
```

Correlate those observations with request throughput, percentiles, errors, and database metrics. Compare one change at a time using the same workload and warm-up policy. A smaller image mainly helps storage and transfer; it does not guarantee a faster request handler. For cold start analysis, measure image acquisition, unpacking, process startup, and readiness separately.

# 19 | Advanced | Debugging and observability without guesswork

Start with the symptom and identify the failing boundary. Preserve evidence before restarting or recreating the workload. A restart can remove useful state while leaving the underlying cause untouched.

## A diagnostic sequence

```sh
docker compose ps -a
docker compose logs --tail=100 --timestamps web db
docker compose top
docker compose config --quiet
docker stats --no-stream
```

To inspect a single service container from the lab:

```sh
WEB_ID=$(docker compose ps -q web)
docker inspect --format '{{json .State}}' "$WEB_ID"
docker inspect --format '{{json .NetworkSettings.Networks}}' "$WEB_ID"
docker inspect --format '{{json .Mounts}}' "$WEB_ID"
```

Run these while the web container exists. Full `docker inspect` output can include configuration and environment values; treat it as potentially sensitive when sharing diagnostics.

| Observation | Likely area to investigate | Next evidence |
| --- | --- | --- |
| Cannot connect to Docker daemon | Backend/context/permissions | `docker context ls`, client versus server version |
| Container exits immediately | Startup command or configuration | Exit state and early logs |
| Port is already allocated | Host listener conflict | Existing containers and host listening processes |
| Host request fails but internal request works | Publish mapping or firewall | Listening address, port mapping, routing |
| Name `db` does not resolve | Network membership or DNS | Resolve the name inside the caller container |
| Connection refused | Target not listening or wrong port | Target process and service readiness |
| Permission denied on a mounted file | UID/GID, mount options, security labels | Effective identity and file ownership |
| Exec format error | Architecture or executable format | Image platform, binary format, script interpreter |
| Missing shared library | Runtime-stage contents | Linked-library requirements and base compatibility |
| Restart loop with exit 137 | Forced kill, possibly OOM | OOMKilled flag, memory metrics, event timeline |
| Disk full | Logs, volumes, caches, image data | Storage accounting before any cleanup |
| Updated image but old behavior | Old container or a masking bind mount | Running image ID, mount list, recreation history |

## Logs, metrics, and traces answer different questions

Logs describe events, metrics quantify trends, and traces connect work across services. Emit structured logs to stdout/stderr with timestamps, severity, and request IDs. Avoid credentials, full tokens, and unnecessary personal data. A trace or request ID should connect ingress, application work, and database calls without requiring guesswork from timestamps alone.

Docker captures output through a logging driver. The default `json-file` configuration can grow without rotation; the lab uses the rotating `local` driver. Changing daemon defaults does not automatically change already-created containers. See [logging configuration](https://docs.docker.com/engine/logging/configure/).

## Debug minimal images intentionally

`docker exec` starts an additional process in an existing running container; it is not SSH. A shell is available only if the image contains one. Use existing runtime tools, or a controlled diagnostic container with only the necessary namespace/network access. Installing a package manually into a production container creates drift and may disappear on replacement.

Capture the finding, fix the source or configuration, rebuild if needed, and redeploy. A manual mutation is useful as a bounded experiment, not as the permanent release record.

# 20 | Advanced | Security and software supply chains

Begin with a threat model: who can submit code, build images, push to the registry, modify deployment config, access the daemon, and reach the application? Security controls are strongest when each has a specific attacker capability to limit.

## Separate the four trust boundaries

| Boundary | Example risk | Practical control |
| --- | --- | --- |
| Source to build | Untrusted dependency or build script | Review, locked dependencies, constrained build credentials |
| Build to registry | Tampered or substituted artifact | Digest tracking, provenance, signature verification policy |
| Registry to deployment | Running an unintended tag or platform | Deploy approved digest and verify architecture |
| Runtime to host/data | Escaping isolation or stealing credentials | Least privilege, patched host, limited mounts, minimal secret scope |

## Make compromise less powerful

Run the web app as non-root, drop unneeded capabilities, keep the root filesystem read-only, limit writable mounts, and apply resource limits. Do not mount the Docker socket into an ordinary application. Even a read-only filesystem mount of the socket does not make API calls through that socket read-only.

Use maintained bases, scan OS and language packages, review findings in context, and rebuild when upstream patches are available. An image scanned at release time can acquire new known vulnerabilities later. A rebuild from an unchanged old digest also does not magically include a patched base.

## Secrets belong to a delivery mechanism

Runtime secrets and build secrets are different. BuildKit mounts provide temporary build access. Compose file secrets deliver selected host files to selected containers. Production systems may use a dedicated secret manager, workload identities, or orchestration-native mechanisms. Rotate credentials, scope them to necessary operations, and verify applications can reload or restart safely.

Do not rely on `.env` as encryption. It is a configuration convenience. Do not print a resolved Compose file containing production passwords into a shared CI log. Also note that changing the initial PostgreSQL password file does not rotate the password inside an already-initialized database.

## SBOM, provenance, digest, and signature

A **software bill of materials** inventories components. **Provenance** describes how an artifact was built. A **digest** identifies content. A **signature** ties an artifact to a verifiable signing identity under a trust policy. They answer different questions; none proves that the application is bug-free.

BuildKit can emit SBOM and provenance attestations. Preservation depends on the output path and image store; pushing to a compatible registry is a useful publication path. See [build attestations](https://docs.docker.com/build/metadata/attestations/).

```sh
# Requires authentication and permission to push to YOUR_NAMESPACE.
docker buildx build --platform linux/amd64,linux/arm64 \
  --sbom=true --provenance=mode=max \
  -t docker.io/YOUR_NAMESPACE/journey-web:release-1 --push .
```

Inspect provenance before publishing sensitive build metadata. Do not include secrets in build arguments; detailed provenance can expose argument values. This command produces metadata but does not implement an organization's signing or admission policy. Choose a signing system and explicitly verify the expected issuer/identity and artifact digest at deployment.

## Know when ordinary containers are insufficient

For hostile multi-tenant code execution, evaluate additional boundaries such as sandboxed runtimes or microVMs, plus network and credential isolation. For an internal trusted application, a maintained host with restrained runtime privileges may be a reasonable design. Match controls to the actual threat model rather than treating “inside Docker” as a security conclusion.

# 21 | Expert | Registries, architectures, and artifact promotion

An image registry distributes manifests and content-addressed blobs. It is not a running application environment. Publishing a tag does not update an already-running container, and pulling a newer tag does not recreate that container automatically.

## A release should have an identity

Build a candidate once, test it, store its digest, and promote that same artifact through environments. Supply environment-specific configuration and secrets at runtime. Rebuilding separately for staging and production can produce different artifacts even from the same source commit if any build input is mutable.

Use a commit or release identifier for a human-readable tag, record the resolved digest, and retain previous known-good artifacts for rollback. Registry retention policies must preserve what deployments and recovery procedures still reference.

## Platform is part of the artifact contract

An image index can point to both `linux/amd64` and `linux/arm64` manifests. The runtime selects a compatible variant. A build tested only on an ARM laptop does not prove AMD64 behavior, especially when native extensions or architecture-specific toolchains are involved.

Three build strategies are common: emulation, native builders for each architecture, and cross-compilation. Emulation is convenient but can be slow. Native builders offer more representative execution. Cross-compilation can be efficient when the language/toolchain supports it, but native libraries complicate the process.

```sh
docker buildx create --name journey-builder --driver docker-container --use
docker buildx inspect --bootstrap
docker buildx build --platform linux/amd64,linux/arm64 \
  -t docker.io/YOUR_NAMESPACE/journey-web:release-1 --push .
docker buildx imagetools inspect docker.io/YOUR_NAMESPACE/journey-web:release-1
```

Run `docker login` first and substitute an owned namespace. The builder needs supported execution for the selected platforms; Docker Desktop commonly supplies emulation support. The container-backed builder does not automatically place every output in the local daemon store. `--push` exports to the registry; `--load` is useful for appropriate local builds, with multi-platform support depending on the store/exporter. See [multi-platform builds](https://docs.docker.com/build/building/multi-platform/).

## Authentication and network policy

Use short-lived or scoped CI credentials where available. Feed automation passwords through supported stdin or secret-store integration rather than command-line arguments that may leak into history. Separate pull credentials from push authority. Registry mirrors and private artifact proxies can reduce external dependence, but become infrastructure that also needs trust, retention, and availability policies.

## Save/load versus export/import

`docker image save` and `docker image load` transfer image artifacts for uses such as offline delivery. `docker container export` exports a container filesystem view and does not preserve the complete image metadata/history or attached volume contents as a deployable release. Neither substitutes for a database backup.

For an air-gapped environment, transfer the correct architecture artifacts, checksums, signatures, and necessary dependency metadata through an approved route. Test the entire deployment without network access; a hidden runtime package download can break an otherwise complete image.

# 22 | Expert | CI/CD and production deployment design

The desired pipeline is not “build an image and hope.” It is an evidence chain from reviewed source to the exact artifact serving users, with a recovery path when assumptions fail.

{{PIPELINE}}

## A practical pipeline contract

1. Check out an immutable source revision and restore only appropriately trusted caches.
2. Run fast checks and dependency review before expensive publication.
3. Build the image with recorded inputs; emit provenance and an SBOM when supported.
4. Run integration tests against the built image and disposable dependencies.
5. Scan and apply risk-based policy; publish an immutable artifact identity.
6. Deploy that digest to staging and exercise migrations, readiness, and rollback assumptions.
7. Promote to production with traffic controls and measurable acceptance criteria.
8. Retain logs, metadata, and previous artifacts long enough to investigate and recover.

Separate trusted release jobs from untrusted pull-request jobs. A Docker build can run arbitrary build commands; exposing powerful credentials or a host socket to untrusted builds defeats isolation.

## Disposable integration environments

Give each CI run a unique Compose project name, an isolated database volume, and nonconflicting published ports—or run tests on the internal network without host publishing. The downloaded lab has a fixed loopback port for simplicity, so do not run it concurrently without adjusting that mapping.

Use a cleanup trap appropriate to the CI shell and only delete that run's resources. Ensure cleanup does not run against the wrong Docker context. Preserve failure logs before removing containers. Avoid shared mutable databases that make tests depend on execution order.

## Single-host Compose can be a deliberate choice

For a small service with acceptable host-level downtime, Compose on a maintained server can be operationally reasonable. You still need TLS ingress, backups, restart policy, monitoring, updates, credential rotation, and recovery instructions. A single host is a single failure domain; multiple containers on it do not provide host-level high availability.

Use explicit remote context selection. A remote daemon's bind mounts refer to its own filesystem, so copying the laptop's Compose file is not always sufficient. For production, prefer immutable image references and deliberate deployment config over development source mounts.

## Rollouts and rollback

**Rolling deployment** gradually replaces instances while maintaining capacity. **Blue/green** runs old and new versions side by side and switches routing. **Canary** sends a subset of traffic to the candidate and evaluates outcome metrics. These strategies require routing and coordination beyond a bare `docker run` command.

Readiness gates should validate the traffic path, not only that a process exists. Monitor errors, latency, saturation, and business correctness. A deploy that keeps returning HTTP 200 while charging the wrong amount is still broken.

## Database migrations are a compatibility problem

Use an expand–migrate–contract sequence: add a backward-compatible schema, deploy code that can use both shapes, migrate data, and only later remove the old shape. Run migrations once under appropriate ownership and locking, rather than racing every replica at startup. Rolling back an application image does not reverse a destructive schema change.

For recovery planning, distinguish **application rollback**, **database restore**, and **forward repair**. Restoring yesterday's database can lose valid transactions even if it resolves a schema issue. Exercise these choices before an incident.

# 23 | Expert | Orchestration and the broader ecosystem

A container runtime starts containers. An orchestrator coordinates desired workloads across machines and over time. It must consider scheduling, health, service discovery, rollout, resource allocation, storage attachment, and failure recovery. The extra machinery is valuable when those capabilities solve an actual problem.

| Tool or layer | Main scope | Typical reason to use it |
| --- | --- | --- |
| Docker Engine | Container operations on a daemon | Direct runtime control |
| Compose | A multi-service application definition and lifecycle | Local development and manageable single-host deployments |
| Swarm mode | Cluster services integrated with Engine | Docker-native multi-host service management |
| Kubernetes | Declarative cluster workloads and extensible controllers | Broader orchestration requirements and platform ecosystems |
| Managed container platform | Provider-operated deployment infrastructure | Reduce the operational burden on an application team |
| Podman and OCI tooling | Alternative container workflows | Daemonless/rootless-oriented operation or ecosystem requirements |

Docker's [Swarm documentation](https://docs.docker.com/engine/swarm/) describes desired-state services and multi-host features. Swarm and Compose share some concepts but are not interchangeable; a Compose build definition is not automatically a cluster build system.

## Kubernetes concepts through the Docker lens

A **Pod** is a scheduling unit containing one or more closely related containers with shared aspects of networking and storage. A **Deployment** manages replica rollout. A **Service** provides stable discovery/routing toward changing Pods. A **PersistentVolumeClaim** requests storage through the cluster's storage model. Secrets and ConfigMaps supply configuration with platform-specific semantics and security requirements.

Do not mechanically replace every Compose service with an arbitrary manifest and assume the result is production-ready. Probe behavior, resource requests/limits, identity, storage classes, disruption budgets, ingress, and cluster security require design.

## Docker images do not require dockerd everywhere

Kubernetes talks to a runtime through the Container Runtime Interface. containerd and CRI-O are common implementations. Docker-built OCI-compatible images remain usable even when Docker Engine is not the node runtime. The removal of the historical dockershim integration did not make Docker images incompatible. See [Kubernetes container runtimes](https://kubernetes.io/docs/setup/production-environment/container-runtimes/).

## When orchestration helps

If a host fails, a scheduler can place replacement workloads elsewhere, provided sufficient capacity and compatible storage exist. It can reconcile desired replica counts and coordinate updates. It cannot make a host-local database volume appear on another machine without a storage design. It cannot fix a bad image, a broken migration, or an overloaded shared dependency by wishing for more replicas.

## When the simpler system wins

If a team operates one modest service, has limited platform experience, and can tolerate a short restore window, a managed platform or carefully maintained single-host system may have less total failure risk than an under-operated cluster. Compare operational workload and recovery ability, not just feature counts.

# 24 | Expert | Use cases, tradeoffs, and architecture decisions

Containerization is a delivery choice. Microservices are an application architecture choice. A well-structured monolith can be an excellent container workload, and a poorly designed microservice fleet remains poorly designed after packaging.

## Use-case decision matrix

| Use case | Why containers help | What still needs design |
| --- | --- | --- |
| Developer onboarding | Repeatable runtime and dependency services | Source editing, IDE/debugger integration, laptop resources |
| Host app + container database | Removes database installation conflicts | Host-to-container ports and credentials |
| CI integration tests | Disposable services and versioned application artifact | Test isolation, data cleanup, trusted builders |
| Monolith deployment | Versioned release and predictable startup | Persistent state, capacity, rollout, migrations |
| Microservices | Independent packaging and deployment units | API contracts, network failures, observability, ownership |
| Batch/data pipelines | Versioned toolchain per job | Input/output durability, idempotency, scheduling |
| Legacy applications | Capture a known userspace environment | Unsupported OS/kernel assumptions and maintenance risk |
| ML inference/GPU work | Package models' serving dependencies | Host drivers, device plugins/toolkits, model storage, GPU isolation |
| Edge devices | Repeatable releases across a fleet | CPU variants, intermittent networks, storage wear, remote recovery |
| Untrusted code execution | Convenient workload packaging | Additional sandbox boundary and strict access controls |
| Databases | Consistent local/test version and deployment unit | Durability, replication, upgrades, backup and restore |

GPU support is not created by copying a GPU library into an image. The host needs compatible devices, drivers, runtime integration, and scheduling policy. Similarly, a containerized database is still a database with transactional and durability requirements.

## Case study: a small internal dashboard

The team has one application, a managed database, and a few dozen users. Containerize the app, publish a reviewed image, and deploy behind TLS on a managed container service or a maintained host. Keep database state outside the disposable container. Introduce more orchestration only when availability or fleet requirements justify it.

The important success metrics are time to onboard, repeatability of deployment, and tested restore time. The number of infrastructure components is not a success metric.

## Case study: a bursty job processor

The web tier accepts jobs into a durable queue. Workers use the same image with a different command and scale based on queue age and arrival rate. Jobs must be idempotent because a worker can die after performing an effect but before acknowledging completion. Set per-job deadlines, bound retries, and isolate poison jobs. Docker standardizes the worker environment; the queue protocol supplies delivery semantics.

## Case study: modernizing a legacy application

First inventory filesystem writes, scheduled tasks, local sessions, external dependencies, and process assumptions. Move durable writes to explicit storage and logs to a deliberate collection path. Preserve behavior with regression tests before changing architecture. Packaging a legacy app can make deployment repeatable, but retaining an unsupported userspace indefinitely creates a maintenance problem.

## Questions that reveal a weak design

- If this container disappears, where is the authoritative data?
- If the host disappears, where can the replacement read that data?
- Can we identify the exact source and build inputs behind the running digest?
- Can the old and new application versions coexist during migration?
- What prevents one workload from exhausting host resources?
- Which credentials become accessible if this process is compromised?
- What evidence proves rollback and restore actually work?

If those answers are unclear, adding another orchestration layer will not resolve the missing design decisions.

# 25 | Practice | Recovery drills and a production capstone

Expertise shows up when something fails. Use these exercises to turn concepts into observations. Perform them only on the disposable Journey lab, and restore it to a healthy state between experiments.

## Drill 1: prove you can restore data

Start the lab, increment the counter a few times, and record its current value. Create a logical dump with the database's own tool:

```sh
mkdir -p backups
docker compose exec -T db pg_dump -U journey -d journey -Fc > backups/journey.dump
test -s backups/journey.dump
docker compose exec -T db pg_restore --list < backups/journey.dump
```

The host shell writes the dump; `-T` avoids allocating a terminal for binary output. Check the exit status of `pg_dump` as well as file size: a nonempty file alone is not proof of success. Logical dumps provide a consistent database view, but roles and other cluster-wide objects need separate treatment. PostgreSQL explains these boundaries in its [SQL dump guide](https://www.postgresql.org/docs/17/backup-dump.html).

Restore into a different database so the exercise does not overwrite the working one:

```sh
docker compose exec -T db createdb -U journey journey_restore
docker compose exec -T db pg_restore --exit-on-error --no-owner \
  -U journey -d journey_restore < backups/journey.dump
docker compose exec -T db psql -U journey -d journey_restore -c 'TABLE counters;'
```

Use a fresh restore database name if one already exists. Compare the restored count to the value at backup time. Inspect schema and representative application queries too. A production drill must also test credential provisioning, application reconnection, backup retrieval from independent storage, and measured recovery time. A dump kept only beside the original database is vulnerable to the same host loss.

## Drill 2: distinguish health from restart

Stop the database as in chapter 14 and wait for the web healthcheck to become unhealthy. Inspect the web container's running state and restart count. It should remain running because unhealthy status alone does not trigger standalone Engine restart. Restart the database, wait for readiness to recover, and verify a counter write succeeds.

**Explain the result:** the web process was alive, but could not provide database-dependent service. A health signal describes state; a controller must decide what action follows.

## Drill 3: observe cache boundaries

Build twice with plain progress output. Change only the greeting and rebuild. Compare which steps rerun. Then deliberately change a dependency version to another reviewed available version and rebuild. Restore the original file afterward. Distinguish an instruction-cache hit from a package download satisfied by the pip cache mount.

**Success:** you can predict the invalidation boundary before reading the output and explain any difference.

## Drill 4: diagnose a bad destination

In a temporary copy of the Compose file, set `PGHOST` to `localhost`, recreate the web service, and observe readiness and logs. Verify that `db` still resolves inside the container. Restore `PGHOST: db` and recreate the service again. This is an exercise in proving which network namespace a connection targets.

Do not use deletion of the volume as a networking fix. It destroys evidence and unrelated data without correcting the destination.

## The capstone: turn the lab into a release candidate

| Deliverable | Acceptance evidence |
| --- | --- |
| Reviewed build inputs | Base digests, complete dependency lock, source revision |
| Least-privileged database access | App role cannot create roles or modify unrelated schemas |
| Migration procedure | Old and new app versions work during the transition |
| CI integration test | Greeting, readiness, concurrent increments, outage recovery all pass |
| Resource plan | Load-test data supports CPU, memory, pool, and replica settings |
| Supply-chain record | Digest, SBOM/provenance, scan decisions, signature policy |
| Deployment route | TLS ingress, selected runtime/orchestrator, secret delivery |
| Recovery runbook | Successful restore drill and measured recovery time |
| Observability | Logs, error/latency metrics, actionable alerts |
| Rollout/rollback plan | Traffic strategy and data-compatibility assumptions tested |

The goal is not to claim this small tutorial app is production-ready by adding a few flags. It is to produce evidence for the promises your service must make.

# 26 | Practice | Test your understanding

Use the interactive questions below before revealing the explanations. Answers and scores stay in this page; no data is sent anywhere. The scenario questions afterward are useful for interviews or design reviews because they require reasoning across multiple layers.

{{QUIZ}}

## Scenario: the counter reset after deployment

Ask whether the database used a writable container layer, a different named volume, a changed Compose project name, or a different Docker context. Inspect actual mounts and volume identity before concluding Docker lost data. A deployment that changes project naming can create a new empty volume while the old data remains elsewhere.

## Scenario: a secret was copied then deleted

The secret can remain in an earlier retained image layer, cache, or log. Rotate the credential, restrict affected artifacts, and rebuild through a secret-aware workflow. Deleting the visible file in the final filesystem is not sufficient remediation.

## Scenario: ten healthy replicas still fail requests

The healthcheck may test too little, the database may be saturated, the ingress may route incorrectly, or all replicas may share one failing host. Correlate end-to-end probes with request errors, connection pool metrics, routing state, and failure domains. A green process probe is one observation.

## Scenario: the old image cannot roll back safely

A migration may have removed a column the old app expects. Reverting the container image then restores code but not compatibility. Use backward-compatible migrations and keep the contract period long enough for rollback and mixed-version operation.

## A suggested learning sequence

| Session | Focus | Observable outcome |
| --- | --- | --- |
| 1 | Chapters 1–6 | Explain local, VM, and container boundaries without commands |
| 2 | Chapters 7–10 | Build, run, inspect, stop, and recreate an image-based app |
| 3 | Chapters 11–14 | Connect two services and demonstrate data persistence |
| 4 | Chapters 15–18 | Explain shutdown, cache invalidation, and resource constraints |
| 5 | Chapters 19–21 | Diagnose failures and identify a release by digest |
| 6 | Chapters 22–25 | Design delivery, recovery, and operational evidence |

Repeat the labs from a clean project folder. If your success depends on an unexplained file or command left over from last time, document or remove that hidden dependency.

# 27 | Reference | Commands, glossary, and misconceptions

Use this chapter as a quick lookup after completing the conceptual sections. The right command depends on which daemon and project you are addressing.

## Command reference

| Intent | Command | What to remember |
| --- | --- | --- |
| Identify destination | `docker context show` | Remote contexts change where operations happen |
| Check client/server | `docker version` | Client availability is not server availability |
| Build image | `docker build -t journey-web:dev .` | Dot selects context |
| List all containers | `docker ps -a` | Includes exited containers |
| Read recent logs | `docker logs --tail 100 CONTAINER` | Driver configuration affects availability |
| Inspect runtime | `docker inspect CONTAINER` | May expose sensitive config |
| Run an extra process | `docker exec -it CONTAINER sh` | Requires a running container and a shell in the image |
| Stop gracefully | `docker stop CONTAINER` | Uses a stop signal and deadline |
| Remove container | `docker rm CONTAINER` | Writable container state is removed |
| List volumes | `docker volume ls` | Persistence is separate from containers |
| Inspect network | `docker network inspect NETWORK` | Check membership and assigned addresses |
| Inspect space use | `docker system df -v` | Investigate before deleting anything |
| Validate Compose | `docker compose config --quiet` | Syntax/config validation is not a runtime test |
| Start Compose app | `docker compose up -d --wait` | Reconciles service configuration |
| View Compose logs | `docker compose logs --tail 100` | Use service names to narrow scope |
| Stop project | `docker compose down` | Declared named volumes normally remain |
| Delete project data | `docker compose down -v` | Destructive: removes project volumes |
| Examine registry index | `docker buildx imagetools inspect IMAGE` | Distinguish platform manifests |

`docker compose restart` restarts existing containers; it does not apply every changed image or configuration setting. Use `up` with appropriate rebuild/pull behavior when you intend to recreate from changed definitions. Inspect the resulting image identity and runtime configuration.

## Glossary

| Term | Meaning |
| --- | --- |
| ABI | Binary-level contract between compiled code and its execution environment |
| Artifact | A produced, versioned output such as an image |
| Build context | Input files made available to a build |
| Container | Runtime instance with processes, isolation, and configured resources |
| Digest | Content-derived identifier for an artifact |
| Ephemeral | Expected to be replaceable; not an assertion that all state disappears on stop |
| Image index | Object referring to multiple manifests, often for multiple platforms |
| Immutable infrastructure | Replace instances from versioned definitions instead of accumulating manual edits |
| Namespace | An isolated view of selected kernel resources |
| OCI | Open Container Initiative standards for container-related formats and interfaces |
| Orchestrator | Controller coordinating workloads toward desired state |
| Registry | Service for distributing manifests and blobs |
| Root filesystem | Filesystem tree seen as `/` by a process |
| SBOM | Inventory of software components |
| Snapshotter | Mechanism managing filesystem snapshots for container/image data |
| Volume | Managed persistent storage mounted into a container |

## Misconceptions to retire

- “An image is a small VM.” An ordinary Linux image packages userspace, not a private kernel.
- “EXPOSE makes a service reachable from my browser.” Host publishing and listening configuration are separate.
- “A stopped container has lost its files.” Its writable layer normally remains until removal.
- “A named volume is a backup.” It is storage with a different lifecycle, still requiring recovery planning.
- “A healthcheck automatically restarts my app.” Standalone health status and restart policy are different mechanisms.
- “Pinning a tag makes a build reproducible.” Tags can move; dependencies and tool behavior also matter.
- “Docker requires microservices.” A monolith is a valid container workload.
- “Kubernetes means Docker images no longer work.” Image compatibility and node runtime integration are separate.
- “Root inside every container is harmless.” Effective authority depends on mappings, capabilities, mounts, and daemon access.
- “The smallest image is always best.” Compatibility, maintenance, diagnostics, and workload behavior also count.

# 28 | Reference | Sources, scope, and verification notes

This is an original teaching narrative with a purpose-built example application. Primary documentation was consulted on **15 November 2026**. Product behavior evolves: follow the linked reference for your installed Engine, Compose, Buildx, operating system, and runtime version. Examples intentionally use conservative named versions rather than unqualified `latest` tags.

## Docker foundations and runtime

- [Docker platform and architecture](https://docs.docker.com/get-started/docker-overview/)
- [Engine installation](https://docs.docker.com/engine/install/)
- [Docker Desktop for Mac](https://docs.docker.com/desktop/setup/install/mac-install/)
- [Docker Desktop WSL 2 backend](https://docs.docker.com/desktop/features/wsl/)
- [Dockerfile reference](https://docs.docker.com/reference/dockerfile/)
- [Network overview](https://docs.docker.com/engine/network/)
- [Port publishing](https://docs.docker.com/engine/network/port-publishing/)
- [Volumes](https://docs.docker.com/engine/storage/volumes/) and [bind mounts](https://docs.docker.com/engine/storage/bind-mounts/)
- [OverlayFS driver](https://docs.docker.com/engine/storage/drivers/overlayfs-driver/) and [containerd image store](https://docs.docker.com/engine/storage/containerd/)
- [Resource constraints](https://docs.docker.com/engine/containers/resource_constraints/)
- [Logging drivers](https://docs.docker.com/engine/logging/configure/)
- [Restart policies](https://docs.docker.com/engine/containers/start-containers-automatically/)

## Builds, Compose, and security

- [Buildx and BuildKit architecture](https://docs.docker.com/build/concepts/overview/)
- [Multi-stage builds](https://docs.docker.com/build/building/multi-stage/)
- [Cache optimization](https://docs.docker.com/build/cache/optimize/)
- [Build secrets](https://docs.docker.com/build/building/secrets/)
- [Multi-platform builds](https://docs.docker.com/build/building/multi-platform/)
- [Build attestations](https://docs.docker.com/build/metadata/attestations/)
- [Compose Specification](https://docs.docker.com/reference/compose-file/)
- [Compose startup ordering](https://docs.docker.com/compose/how-tos/startup-order/)
- [Compose secrets](https://docs.docker.com/compose/how-tos/use-secrets/)
- [Engine security](https://docs.docker.com/engine/security/), [seccomp](https://docs.docker.com/engine/security/seccomp/), and [rootless mode](https://docs.docker.com/engine/security/rootless/)

## Underlying systems and lab dependencies

- [Linux namespaces manual](https://man7.org/linux/man-pages/man7/namespaces.7.html)
- [Linux cgroup v2 documentation](https://docs.kernel.org/admin-guide/cgroup-v2.html)
- [OCI runtime specification](https://github.com/opencontainers/runtime-spec/blob/main/spec.md)
- [containerd documentation](https://containerd.io/docs/)
- [Kubernetes runtime integration](https://kubernetes.io/docs/setup/production-environment/container-runtimes/)
- [Docker Swarm mode](https://docs.docker.com/engine/swarm/)
- [Podman documentation](https://docs.podman.io/en/latest/)
- [Official PostgreSQL image: initialization, roles, paths, and version behavior](https://hub.docker.com/_/postgres)
- [PostgreSQL logical backup and restore](https://www.postgresql.org/docs/17/backup-dump.html)
- [Flask 3.1.2](https://pypi.org/project/Flask/3.1.2/), [Psycopg 3.2.10](https://pypi.org/project/psycopg/3.2.10/), and [Gunicorn 23.0.0](https://pypi.org/project/gunicorn/23.0.0/)

## Example scope and verification

{{VERIFICATION}}

The lab is an educational local application. Image tags are mutable, top-level Python pins are not a complete transitive lock, and the sample database role is deliberately simplified. The production chapters explain how to strengthen those choices. Numerical capacity examples are illustrative calculations, not measured Docker performance claims.

Commands that publish images require your own registry namespace and credentials. No registry publication, remote deployment, system installation, or destructive database reset is performed by opening this HTML. All interactive controls are local browser features; the terminal examples run only when you choose to execute them.
