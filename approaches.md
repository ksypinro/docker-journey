# 01 | setup-scripts | README and setup scripts

A README and a setup script are the first way most teams make development repeatable. They turn a developer's private sequence of actions into shared instructions. The README explains the contract; the script performs the mechanical steps. This approach is valuable even when the project later adopts Docker, because someone still needs to know prerequisites, configuration, and how to tell that the application works.

## The problem this approach solves

Imagine Journey's first developer installs Python, creates a virtual environment, installs dependencies, and starts the app. A second developer needs the same outcome. Without documentation, they must reconstruct the process from imports, errors, and messages. The immediate failure is missing knowledge rather than a lack of virtualization.

A good setup guide answers: which operating systems are supported, which interpreter is required, where to run commands, which services must exist, which configuration values are needed, and which response proves success. A script removes repetitive typing and catches common prerequisites early.

## How it works technically

The shell executes commands against the current machine. Each command reads some existing state and may change it. The interpreter is whichever executable the shell resolves; package installers use their configured indexes; paths are interpreted relative to the working directory unless made explicit. A script does not automatically create a fresh operating system or sandbox.

```text
Repository instructions + existing host state + remote package sources
                               ↓
                         setup script
                               ↓
                  changed local development environment
```

The existing host state is a hidden input unless the script checks it. This explains why the same script can succeed twice on one machine yet fail on a clean machine. For example, a native dependency may compile only because a developer previously installed a compiler for another project.

## Worked example: a small bootstrap script

Save this as `setup.sh` in the downloaded `docker-lab` directory. It assumes a POSIX shell and Python 3.13 on PATH. Run it with `sh setup.sh`; it creates or reuses a local `.venv` and installs the lab's requirements. It does not install Python or PostgreSQL.

```sh
#!/bin/sh
set -eu
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
    printf '%s\n' 'Install the project-supported Python first.' >&2
    exit 1
fi

python3 -c 'import sys; assert sys.version_info[:2] == (3, 13), "Python 3.13 required"'

if [ ! -x .venv/bin/python ]; then
    python3 -m venv .venv
fi

.venv/bin/python -c 'import sys; assert sys.version_info[:2] == (3, 13), "Recreate the old virtual environment"'
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
printf '%s\n' 'Ready. Start the app with: .venv/bin/python app.py'
```

The explicit executable path avoids relying on activation in the user's current terminal. Changing directory relative to the script makes execution independent of where it was launched. The version check catches an old virtual environment instead of silently accepting it. Nevertheless, these top-level requirements are not a complete hash-locked graph, and the script does not uninstall every undeclared package left in an existing environment.

Python documents how environment creation and direct interpreter invocation work in its [venv reference](https://docs.python.org/3/library/venv.html). The reasoning about preconditions and partial failure applies to bootstrap scripts in any language.

## Advantages and why they matter

**Low adoption cost.** A team can introduce a clear README and a short script without installing a new infrastructure platform. This is particularly useful for prototypes, small tools, and contributors making occasional changes.

**Transparent execution.** Developers can read the exact commands and run individual steps while diagnosing a failure. There is little hidden orchestration. This makes the approach an effective teaching tool and a useful first inventory of environmental assumptions.

**Fast local feedback.** The application uses ordinary host processes and files. Debuggers, editors, profilers, and file watchers generally work without a container filesystem or VM networking boundary.

**Incremental automation.** Begin with a guide, automate the repeated steps, then move complex concerns into specialized tools. You do not have to solve deployment, secrets, and runtime isolation at the same time.

## Disadvantages and their consequences

**Host contamination and conflicts.** Commands that install globally or change system services can affect unrelated projects. A script that fixes Project A by upgrading a shared database may break Project B. Prefer project-local writes and make system-level prerequisites explicit.

**Partial failure leaves partial state.** If package installation succeeds but schema initialization fails, the environment is neither clean nor complete. Stopping on errors helps, but does not reverse earlier steps. Design recovery and rerun behavior rather than assuming the script is a transaction.

**Repeated execution is not necessarily idempotent.** Appending a config line each time creates duplicates. Running a seed script can insert the same records repeatedly. Idempotence means an already-correct state remains correct after another run; it is a property you must design.

**Mutable inputs reduce reproducibility.** An installer that fetches “current” packages can produce new results tomorrow. Shell behavior, package repositories, architecture, and environment variables can change the outcome even when the script itself is unchanged.

**No isolation boundary.** The app still uses the host kernel, network, filesystem permissions, and process resources. Documentation cannot prevent two processes competing for the same port or a dependency installer executing with the caller's authority.

## Failures to recognize and how to investigate

| Symptom | Likely cause | Useful investigation |
| --- | --- | --- |
| Script works only from one directory | Relative-path assumption | Print the working directory; resolve paths from the script |
| Second run duplicates configuration | Append-only logic | Compare state before and after a rerun |
| Clean machine fails to compile a package | Undocumented system dependency | Compare compiler, headers, and linker errors |
| Wrong package version is imported | Existing environment drift | Inspect the executable and installed distribution paths |
| Setup reports success but app fails | Missing end-to-end acceptance check | Start the app and exercise a representative HTTP request |

## When to use it and how it evolves

Use this as a baseline for almost every repository, and as the main environment strategy when the dependency surface is small and host variation is acceptable. It is insufficient by itself when you need strong isolation, many incompatible services, or a portable release artifact.

For Journey, the next useful improvements are selecting an explicit Python version, isolating packages in a venv, and recording the full dependency graph. Later the setup script can become a thin wrapper around Compose rather than reimplementing Compose's job.

## Practice and a decision checkpoint

Run the script in a fresh copy of the lab, then run it again. Compare the installed packages and behavior. Deliberately invoke it from another directory. Identify every prerequisite that still lives outside the script. The approach is working when a new developer can explain those prerequisites and recover from a failed step without guessing.

# 02 | runtime-version-managers | Runtime version managers

A runtime version manager selects which language implementation a project uses. For example, two applications may require different Python interpreters or Node.js releases. Installing only one global runtime forces every project to share an upgrade schedule. A version manager lets the developer keep several runtimes installed and select one for a directory or shell.

## The problem this approach solves

Journey uses Python 3.13, while another repository still depends on an older supported Python line. Upgrading the machine's only Python installation can break the second project. Leaving everything on the older runtime prevents Journey from testing its actual deployment target. The conflict concerns the interpreter, before we even discuss third-party packages.

A project-level version file makes the intended runtime visible in source control. It is an input contract, not an installer for the rest of the application. Package dependencies, databases, and OS libraries need their own controls.

## How selection works technically

Many managers work by adjusting PATH or inserting small forwarding programs called shims. When the shell resolves `python`, it encounters a shim that determines the applicable version, then invokes that installation's executable. Other tools manage symlinks, shell functions, or explicit run commands. The exact precedence depends on the manager.

```text
Terminal invokes python
        ↓ PATH lookup
Version-manager shim / dispatcher
        ↓ project or shell selection
Selected interpreter installation
        ↓
Application + its chosen package environment
```

For pyenv, a shell-specific override can take precedence over a directory's `.python-version`; parent-directory settings and the global selection also participate. Its [official documentation](https://github.com/pyenv/pyenv) describes both the selection order and the build prerequisites for installing interpreters.

An IDE launched outside the configured shell might use a different executable. A system service generally does not read the same interactive shell initialization files. “It works in my terminal” therefore does not prove the editor, scheduler, and CI job use the same runtime.

## Worked example: choosing Python deliberately

This workflow assumes pyenv has already been installed and initialized for your shell. Replace `YOUR_PYTHON_VERSION` with a full reviewed version supported by your project and shown by the installed tool. This is a placeholder, not a literal version to install.

```sh
pyenv install --list
pyenv install YOUR_PYTHON_VERSION

# Run inside the project directory:
pyenv local YOUR_PYTHON_VERSION
pyenv version
pyenv which python
python --version
python -c 'import sys; print(sys.executable)'

# Create package isolation using the selected interpreter:
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Commit the project's version declaration when the team uses that convention. Do not commit the installed interpreter directory. Configure the IDE to use the project's `.venv` executable, and have CI independently install/select the same runtime version. Selecting a new pyenv version does not upgrade an already-created venv; recreate that disposable environment under the new interpreter.

## Advantages and why they matter

**Projects can evolve independently.** A legacy repository can retain its tested runtime while another validates an upgrade. This reduces the risk that a machine-wide change breaks unrelated work.

**Upgrade experiments become cheap.** Create a fresh environment under another runtime, run the suite, and compare behavior. The old installation remains available while incompatibilities are investigated. This is useful for checking deprecations, syntax changes, and native-extension compatibility.

**Runtime intent is reviewable.** A version-file change appears in the same code review as the feature or compatibility changes that require it. Reviewers can ask whether CI and deployment configurations were updated too.

**Host tooling remains convenient.** Applications still run as normal local processes, preserving direct debugging and profiling. You can obtain much of the benefit of runtime consistency without introducing a VM or container into the edit loop.

## Disadvantages and their consequences

**Runtime consistency is only one layer.** Matching Python versions does not match OpenSSL builds, database servers, native libraries, locale, or filesystem behavior. If a bug depends on those inputs, the version manager alone cannot reproduce it.

**PATH can become ambiguous.** Multiple managers, shell initialization files, package managers, and an activated venv can all influence executable resolution. Diagnosing the actual executable is more reliable than assuming the prompt reflects reality.

**Installation may require a native toolchain.** Some versions are built from source. Compiler availability, headers, and build flags can affect installation success and the features compiled into the runtime. Two installations with the same language version string need not be identical binaries.

**No process isolation.** Projects still share host resources and ports. A malicious dependency installed under a managed interpreter still executes with the developer's permissions.

**Version pinning creates maintenance work.** A precise version stabilizes selection, but it also stays old until someone reviews and tests an update. Keeping many unused runtimes consumes disk and enlarges the maintenance inventory.

## Failures to recognize and how to investigate

| Symptom | Likely cause | Useful evidence |
| --- | --- | --- |
| Terminal and IDE behave differently | Different interpreter selection | Compare `sys.executable` in both |
| New runtime selected, old behavior persists | Existing venv still references the old base | Inspect `.venv/bin/python` and its reported version |
| Version exists but command ignores it | Shim order or shell initialization | Inspect PATH and `pyenv which python` |
| Interpreter install fails | Missing build dependencies | Read the configure/compiler error before retrying |
| CI uses another runtime | Version declaration is not consumed there | Inspect CI's actual version output |

## When to use it and how it combines with Docker

Use a version manager when you work across projects, test interpreter upgrades, or want a host-based development loop. Combine it with a package environment and a dependency lock. These three controls answer different questions: which runtime, where packages are installed, and which packages are selected.

With Docker, the image's base establishes the container's runtime; your host's pyenv selection does not alter it. You can still use pyenv for host tooling while the app runs in a container. Keep the project runtime declaration and Docker base aligned through a deliberate update process.

## Practice and a decision checkpoint

Record the executable path and version in your terminal, IDE, and CI. Change the project runtime in a temporary branch and recreate the venv. Explain why the interpreter selection and package environment must both be checked. If failures still vary by operating system, move the investigation beyond runtime version selection.

# 03 | package-environments | Python venv and package environments

A package environment gives one project its own installation location for language libraries and related command-line tools. In Python, `venv` is part of the standard library. It prevents Project A's package upgrades from automatically replacing Project B's packages, provided each project uses its own environment correctly.

## The problem this approach solves

Suppose Journey requires one Flask release and another application relies on a different dependency combination. Installing both into a single shared Python environment can create incompatible requirements. Even when installation succeeds, the last upgrade can silently change the packages imported by an older project.

The environment separates package sets. It does not by itself decide which versions belong in each set; that is the role of manifests, resolution, and locks. Nor does it provide a separate database, network, or kernel.

## What a Python environment contains

Conceptually, a venv has an interpreter entry point associated with a base Python installation, a configuration file, a project-specific package directory, and executable scripts installed by packages. The layout differs between POSIX systems and Windows. Python normally excludes the base environment's installed packages unless you explicitly enable access to them.

Activation adjusts the current shell's environment so commands resolve to the venv first. It is a convenience, not a requirement. Calling `.venv/bin/python` directly selects it without activation. Environments should be recreated at their target location rather than copied between computers. These behaviors are documented in [Python's venv reference](https://docs.python.org/3/library/venv.html).

```text
Base Python installation
      ├── Project A/.venv → Flask and dependencies for A
      └── Project B/.venv → Flask and dependencies for B

Both applications still use the same host OS, network, and permissions.
```

## Worked example: observe the isolation

From the downloaded `docker-lab` directory, select the project's supported Python and create the environment. These POSIX commands install the lab requirements; they do not provision the database.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -c 'import sys; print(sys.executable); print(sys.prefix); print(sys.base_prefix)'
.venv/bin/python -c 'import flask; print(flask.__file__)'
.venv/bin/python app.py
```

The executable and Flask package paths should identify the project environment. In a venv, the environment prefix differs from the base prefix. The app starts on host loopback port 8080. A second unrelated app attempting to listen on that same host address and port will still conflict: package isolation has not created network isolation.

Prefer `python -m pip` using the intended interpreter over an unqualified `pip` command when diagnosing installation problems. An unrelated `pip` executable can install into an environment different from the one running the application.

## Advantages and why they matter

**Independent dependency sets.** Each project can upgrade packages and run its own tests without replacing another project's libraries. This makes exploratory changes safer and dependency conflicts easier to localize.

**Low resource overhead.** A venv is primarily files and path selection. It does not boot a guest OS or reserve a pool of virtual CPUs. It is a practical default for ordinary host-based Python development.

**Easy inspection.** Package locations, import paths, and executable paths are visible to the language runtime. Developers can use ordinary debuggers, package tools, and filesystem operations to understand behavior.

**Disposable recovery.** If the environment is polluted, a new environment can be constructed from recorded dependencies. Treating it as generated state encourages you to keep source code and important data outside it.

## Disadvantages and their consequences

**No full-system dependency capture.** A Python wrapper may depend on shared libraries or external commands installed on the host. A venv can contain the Python package yet fail when an OS library is absent or incompatible.

**No security sandbox.** A package's code generally runs with the user's authority. It can access permitted host files and networks. Keeping packages in separate directories does not protect credentials from an untrusted install script or application.

**No automatic reproducibility.** Installing a loose dependency range into an empty venv today may select different packages next month. An environment is the destination for installation, not a complete record of the intended inputs.

**Activation can mislead.** A terminal prompt may indicate one environment while an editor or background task uses another interpreter. Scripts installed with absolute interpreter paths can also break when a venv is moved.

**Native artifacts are platform-dependent.** Compiled wheels can depend on the OS, CPU architecture, interpreter ABI, and available libraries. Copying `.venv` from macOS to Linux is not a deployment strategy, even if the source code is portable.

## Common failures and their explanation

| Symptom | Reason to investigate | Corrective direction |
| --- | --- | --- |
| Import fails immediately after installation | Installer and runtime point to different environments | Compare executable paths; install with the target interpreter |
| Native module loads on one laptop only | Binary/platform dependency differs | Inspect wheel compatibility and required OS libraries |
| Unexpected package remains after updates | Incremental installation retained undeclared packages | Verify in a newly created environment |
| Project breaks after moving its directory | Embedded paths reference the old environment | Recreate the environment at the new location |
| App still conflicts on port 8080 | Venv does not isolate networking | Change the port or use a separate network namespace |

## Beyond Python: similar ideas, different guarantees

Other ecosystems scope dependencies differently. A project's `node_modules`, a language-specific package environment, and a tool such as Conda can all reduce dependency conflicts, but they do not implement identical boundaries. Some systems manage native libraries and runtimes as well as language packages. Evaluate the actual scope rather than assuming every “environment” is equivalent to Python venv or to a VM.

## When to use it and how it combines with Docker

Use a venv for host-run Python applications and Python development tools. Pair it with runtime selection and a dependency lock. In a container, a dedicated image can itself isolate the app's package installation from other images; a venv is still an optional packaging choice, not a Docker requirement.

A useful intermediate Journey setup runs Python in a host venv while PostgreSQL runs in a container. The application connects through a deliberately published local database port. This preserves direct debugging while removing database installation conflicts.

## Practice and a decision checkpoint

Create two temporary project environments and inspect their import paths. Then start two simple HTTP servers on the same host port and observe the conflict. Explain precisely why the package conflict is solved but the port conflict is not. That explanation is the boundary you should understand before adding containers.

# 04 | lockfiles | Lockfiles and dependency locking

A dependency lock records a selected dependency graph so subsequent installations do not make every version decision again. A manifest usually describes what the application requires; the lock describes a concrete resolution of those requirements. Exact behavior varies by ecosystem, but the central purpose is to make dependency changes deliberate and reviewable.

## The problem this approach solves

Journey directly depends on Flask, Gunicorn, and Psycopg. Flask also depends on other packages. Pinning only Flask's version does not necessarily pin every transitive dependency. Two fresh environments created at different times can therefore contain different package combinations even when the direct requirements file has not changed.

A dependency resolver chooses versions satisfying the applicable constraints. If newly released packages also satisfy them, a later resolution may legitimately choose those newer versions. A lock separates the decision to update dependencies from the routine act of installing the current project.

## The dependency graph and artifact identity

```text
Application manifest
   ├── direct dependency A
   │      └── transitive dependency C
   └── direct dependency B
          └── transitive dependency D

Resolver + package metadata + platform constraints → selected graph
Selected graph + artifact references/integrity data → lock representation
```

Different locks record different information: versions, resolved locations, integrity hashes, markers, platform variants, or package relationships. npm's [package-lock.json reference](https://docs.npmjs.com/cli/v11/configuring-npm/package-lock-json/) describes its dependency-tree recording. Do not assume that a file named `requirements.txt` or a list of exact direct versions has all the same properties.

An artifact hash checks that downloaded bytes match the expected bytes. It does not establish that the expected package is trustworthy or vulnerability-free. An intentionally malicious release can have a perfectly valid hash.

## Worked example: installation versus dependency updates

For a Node.js project with `package.json`, a reviewed npm configuration, and a compatible Node/npm toolchain:

```sh
# Initial resolution or an intentional dependency change:
npm install

# Review and commit package.json and package-lock.json together.
# On a clean checkout / in CI:
npm ci
```

`npm ci` requires an existing lock, fails when the manifest and lock disagree, and replaces an existing `node_modules` tree. It does not rewrite the lock to accommodate a new resolution. Options affecting dependency-tree shape must match the project configuration. See the [npm ci contract](https://docs.npmjs.com/cli/v11/commands/npm-ci/).

For Python, a production workflow may generate a fully resolved requirements file with hashes using an appropriate locking tool, then install it with pip's hash enforcement:

```sh
# Prerequisite: a generated, reviewed, complete requirements.lock file.
# This file is NOT supplied by the basic Journey lab.
python -m pip install --require-hashes -r requirements.lock
python -m pip check
```

Do not point this command at the lab's simple requirements file and expect hashes to appear automatically. In hash-checking mode, requirements must satisfy pip's pinning and hash rules, including dependencies. See [pip secure installs](https://pip.pypa.io/en/stable/topics/secure-installs/).

## Advantages and why they matter

**Reduced time-dependent variation.** A clean install consumes the selected graph instead of rediscovering it from open ranges. This makes a failure easier to associate with an explicit code or dependency change.

**Reviewable dependency updates.** A pull request can show which direct and transitive components changed. Teams can run compatibility tests, examine release notes, and assess security implications before promoting the update.

**More useful CI evidence.** If developers and CI install the same locked graph using compatible tooling and platforms, a passing test is more representative. The lock closes one major gap between an author's laptop and a clean runner.

**Artifact-integrity checking.** Where the format and installer support hashes, unexpected bytes can be rejected. Retaining or mirroring approved artifacts also improves resilience when upstream distribution changes.

## Disadvantages and their consequences

**A lock can faithfully preserve old vulnerabilities.** Reproducibility and security updates pull in different directions unless there is an update process. Pinning should come with scheduled review, tests, and a way to rebuild approved artifacts.

**Platform-specific resolution is complex.** Optional native packages, interpreter markers, and architecture-specific artifacts may differ between macOS, Linux, AMD64, and ARM64. Understand whether your tool locks one platform or several and test the actual deployment targets.

**Not all build inputs are dependencies in the lock.** Compiler versions, OS packages, runtime binaries, environment variables, post-install downloads, and package-index availability can remain uncontrolled. A locked language graph is not a complete machine image.

**Large diffs require judgment.** A small manifest change can alter many transitive packages. Blindly accepting a regenerated lock because “the tool produced it” misses consequential changes. Conversely, hand-editing complex lock internals can produce inconsistent metadata.

**Availability is separate from identity.** Knowing the exact artifact does not guarantee you can download it years later. Release retention, mirrors, and tested offline restoration matter for long-lived products.

## Failures to recognize and how to investigate

| Symptom | Likely cause | Better response |
| --- | --- | --- |
| Frozen install rejects the project | Manifest and lock differ | Resolve intentionally, review, and commit the matching pair |
| Linux CI fails but a laptop passes | Platform or toolchain differences | Inspect target artifacts, markers, and native build steps |
| Hash mismatch | Artifact differs or wrong hash entry | Investigate provenance; do not disable checks reflexively |
| Same lock, different behavior | Inputs outside the lock changed | Compare runtime, OS libraries, configuration, and data |
| Old package cannot be fetched | Upstream artifact is unavailable | Restore from an approved retained artifact source |

## When to use it and how it combines with Docker

For a deployable application, a committed lock is usually an important part of the release contract. Libraries have a different concern: the lock may stabilize their development tooling, while published dependency constraints still need testing across supported consumer combinations.

Inside a Docker build, copy the manifest and lock before application source, then use the ecosystem's frozen installation mode. This improves both repeatability and cache behavior. Also pin or record the base image and build platform; the lock cannot control them on its own.

## Practice and a decision checkpoint

Draw Journey's direct dependencies and inspect their transitive dependencies. Compare the basic requirements file with the properties of a full lock. Explain what evidence you would need before claiming that two fresh builds are equivalent. A mature answer names the runtime, platform, base image, complete graph, artifact bytes, and remaining nondeterministic build behavior.

# 05 | configuration-management | Configuration management

Configuration management describes and applies the intended state of machines: installed packages, service configuration, users, directories, permissions, and running services. Tools such as Ansible help turn a collection of manually configured servers into infrastructure whose setup can be reviewed and reapplied.

## The problem this approach solves

Journey is deployed on several servers. One receives a manual package upgrade, another has a different service configuration, and a third lacks a required directory permission. Each server started from a similar image, but their states diverged. Reproducing an incident now requires knowing which machine handled the request.

Configuration management makes the intended state explicit and provides a repeatable way to apply it. Depending on the system, changes are pushed from a controller, pulled by an agent, or applied on a schedule. A one-time run does not continuously prevent later manual drift unless another mechanism reconciles it.

## How it works technically

The tool identifies target hosts, evaluates variables and desired resources, observes existing state where supported, and applies changes through modules or providers. Ordered actions still matter: validate a config before restarting a service, create an owner before assigning files, and deploy compatible code before changing routing.

```text
Inventory + configuration definitions + variables
                     ↓
                control tool
                     ↓
        inspect / change selected hosts
                     ↓
         reported state + verification
```

Ansible playbooks combine ordered tasks with modules that can describe desired state. Repeating a well-designed playbook should leave already-correct resources unchanged. Arbitrary shell commands inside a playbook are not automatically idempotent. See [Ansible's playbook model](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_intro.html).

## Worked example: establish prerequisites on a disposable VM

This illustrative playbook targets a `web` inventory group on Debian/Ubuntu machines and requires authorized administrative access. It changes packages and directories on those hosts. It is not a complete Journey deployment and should be tried on a disposable test VM first.

```yaml
# prerequisites.yaml
- name: Prepare a Journey application directory
  hosts: web
  become: true
  tasks:
    - name: Ensure Python prerequisites are installed
      ansible.builtin.apt:
        name:
          - python3
          - python3-venv
        state: present
        update_cache: true

    - name: Create the application group
      ansible.builtin.group:
        name: journey
        system: true

    - name: Create the application account
      ansible.builtin.user:
        name: journey
        group: journey
        system: true
        create_home: false
        shell: /usr/sbin/nologin

    - name: Create the application directory
      ansible.builtin.file:
        path: /opt/journey
        state: directory
        owner: journey
        group: journey
        mode: "0750"
```

With Ansible and a reviewed inventory already available, inspect before applying:

```sh
ansible-playbook -i inventory.ini prerequisites.yaml --syntax-check
ansible-playbook -i inventory.ini prerequisites.yaml --check --diff

# Apply only to your intended disposable test hosts:
ansible-playbook -i inventory.ini prerequisites.yaml
```

Check mode simulates supported changes; it is not proof that every task will succeed in a real run. Diff output can expose sensitive configuration, and not all modules support the same preview behavior. See [Ansible check and diff modes](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_checkmode.html).

The example installs the distribution's Python package, not necessarily Journey's chosen Python version. A real deployment must address that compatibility explicitly. This is a useful example of why “the playbook succeeded” and “the application is ready” are different claims.

## Advantages and why they matter

**Reduced configuration drift.** Desired state is stored in version control rather than remembered by an administrator. Reapplying it can correct differences and make fleet-wide inspection more systematic.

**Fleet-scale changes.** The same reviewed change can target a selected group of machines. Staged application to one host, then a small batch, then the fleet can reduce rollout risk.

**Auditability and knowledge transfer.** A playbook explains service users, permissions, package choices, and config paths. Another engineer can recreate a machine without relying on the original operator's shell history.

**Complementary host control.** Containers still need hosts, storage, firewall policy, monitoring, and runtime installation. Configuration management can maintain those layers even when application delivery uses immutable images.

## Disadvantages and their consequences

**Large authority and blast radius.** A controller capable of changing many hosts is powerful. An incorrect inventory selector or variable can propagate a mistake quickly. Limit access, review target scope, and stage consequential changes.

**Convergence is not a transaction.** Several tasks may succeed before another fails. The tool generally cannot automatically reverse every earlier package upgrade, file write, and external side effect. Recovery must account for intermediate states.

**Idempotence is not reproducibility.** “Ensure a package is present” can converge on different versions from different repositories or at different dates. Idempotence concerns rerunning against state; reproducibility concerns obtaining equivalent outputs from controlled inputs.

**Ordering and variable complexity grow.** Roles, inventory inheritance, conditionals, templates, and handlers can become hard to reason about. A small change can resolve differently on different host groups unless the effective configuration is inspected.

**Workloads still share a machine.** Installing two applications through one playbook does not give them separate kernels, ports, or system-library namespaces. Conflicting dependencies may remain unless another isolation strategy is used.

## When to use it and how it combines with Docker

Use configuration management for fleets, long-lived infrastructure, compliance-oriented host settings, or repeatable VM provisioning. It is often excessive as the only tool for a tiny local Python script, but useful when “which machines are configured correctly?” becomes a recurring operational question.

For Journey, configure the host's runtime and baseline with a playbook; deploy the application by approved image digest; keep persistent data and secrets under explicit management. Assign ownership clearly so a playbook and another controller do not fight over the same service configuration.

## Practice and a decision checkpoint

On a disposable VM, apply the example twice and inspect the reported changes. Deliberately change only the application directory's permissions, then reapply. Explain why the package-repository refresh may still do work while the directory converges. Finally, verify the application separately: machine state is a prerequisite, not the end-to-end acceptance test.

# 06 | functional-build-systems | Functional package and build systems

Functional package/build systems make dependencies explicit and build outputs from declared inputs. Nix is a representative example; the broader ideas include precise dependency graphs, controlled build environments, and coexistence of different package versions without repeatedly overwriting one shared installation.

## The problem this approach solves

A language venv isolates Python packages, but Journey's toolchain may also need a particular compiler, database client, and native library. A conventional setup often installs these into a shared host environment. Their versions and interactions can be difficult to reproduce across machines.

A functional build approach tries to represent those tools and their dependencies together. Instead of asking only “is package X installed?”, it asks “which exact dependency inputs define this package or environment?” This extends dependency reasoning beyond a single language's package manager.

## How the model works technically

A build description specifies inputs, a builder, its arguments, and expected outputs. Those inputs can form a graph of other package builds. Store paths distinguish package instances, allowing versions with different dependency graphs to coexist. Available binary caches can supply outputs instead of rebuilding everything locally, subject to trust and platform support.

```text
Pinned package definitions + source + toolchain + build description
                              ↓
                       dependency graph
                              ↓
                  cached outputs or controlled builds
                              ↓
                 explicit package/runtime dependencies
```

Be careful with the word “hash.” Nix supports different store/build modes; a store-path hash should not casually be described as the raw checksum of the final executable in every case. Also distinguish the recipe's declared identity from proving that independent rebuilds produce byte-for-byte identical results.

## A development shell is not a runtime sandbox

A declared shell makes selected tools available in a development session. It helps coordinate compilers, runtimes, and command-line utilities. It does not automatically hide the user's files, give a service a separate network, or start every required background dependency.

Nix's build isolation and its interactive development shells are related but different mechanisms. A shell command can still read host files, use credentials, or download undeclared data unless additional controls are applied. See the [Nix declarative-shell guide](https://nix.dev/tutorials/first-steps/declarative-shell.html).

## Worked example: declare Journey's tooling

With Nix already installed, this introductory `shell.nix` describes tools to make available. It uses the local Nixpkgs lookup and therefore is **not yet a pinned reproducible definition**.

```nix
# shell.nix — introductory environment definition
{ pkgs ? import <nixpkgs> {} }:
pkgs.mkShell {
  packages = [
    pkgs.python313
    pkgs.postgresql_17
    pkgs.git
  ];
}
```

```sh
nix-shell
python3 --version
psql --version

# Inside the lab folder, if using pip-managed app dependencies:
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

This provides PostgreSQL tools but does not initialize or launch a database service. The pip install also introduces dependency resolution outside the Nix tool declaration. To strengthen the result, pin the package collection and explicitly decide whether application dependencies are locked through the language ecosystem or integrated into the Nix build graph.

Nix offers a progression from unpinned package selection to fixed source revisions; see [pinning Nixpkgs](https://nix.dev/tutorials/first-steps/towards-reproducibility-pinning-nixpkgs). Teams should choose and document one supported project workflow rather than mixing evolving command interfaces without understanding them.

## Advantages and why they matter

**Control beyond language packages.** Compilers, interpreters, libraries, and command-line tools can be represented in one dependency model. This is useful when failures originate in native tooling rather than just Python package versions.

**Coexisting dependency graphs.** Different versions can exist without repeatedly replacing global files. A developer can work on projects with incompatible tool requirements while keeping their tool selection explicit.

**Useful reuse.** Identified package outputs can be shared through caches when available for the target platform. CI workers can spend less time rebuilding identical toolchains and more time checking the changed application.

**Reviewable environment definitions.** A toolchain change can be reviewed as a source change. The same definitions can help development and build workers agree about their inputs.

**A route toward stronger reproducibility.** Explicit inputs and controlled builds make hidden assumptions easier to expose. They provide a foundation for rigorous rebuild checks, even though that evidence still has to be collected.

## Disadvantages and their consequences

**Substantial learning cost.** Developers must learn a new dependency model, language or configuration style, store semantics, and debugging workflow. The benefit needs to justify the team-wide maintenance commitment.

**Packaging work for unusual software.** Programs that assume conventional filesystem paths or discover arbitrary host libraries may need adaptation. Proprietary binaries, native SDKs, and specialized hardware stacks can complicate adoption.

**Cache misses can be expensive.** An available package name does not guarantee a prebuilt artifact for every platform and configuration. Local compilation may consume significant CPU, disk, and time.

**Declared tooling is not the whole environment.** External databases, mutable APIs, host kernels, and runtime data still sit outside a simple tool declaration. A dev shell does not eliminate the need for database lifecycle management or runtime isolation.

**Reproducibility can be weakened accidentally.** Unpinned package collections, network calls in shell hooks, and ad hoc pip/npm installs reintroduce mutable inputs. A project can use Nix while still having an incompletely controlled build.

## When to use it and how it combines with Docker

Consider this approach when native toolchains are complex, many repositories need coordinated tools, or build input control has high value. A small app with few dependencies may obtain sufficient consistency from simpler runtime/lock/container controls with less adoption cost.

Nix and Docker address overlapping but distinct concerns. Nix can construct application artifacts or container images; Docker can distribute and run the resulting image. A Nix dev shell can also provide local tooling while Compose manages services. Choose where the authoritative dependency definition lives so two systems do not drift apart.

## Practice and a decision checkpoint

List every input in the introductory shell example that remains mutable. Check whether the environment starts a database or only provides its binaries. Then design the missing controls: a pinned package source, application dependency lock, database lifecycle, and runtime configuration. That exercise separates “declared tools” from a fully controlled running system.

# 07 | virtual-machines | Virtual machines

A virtual machine gives an application a guest operating system running on virtualized hardware. The guest has its own kernel, system packages, service manager, filesystems, and network configuration. This creates a broader environment boundary than selecting a runtime or isolating language packages.

## The problem this approach solves

Journey is developed on macOS but deployed on Linux. A package environment can match Python libraries, yet cannot make macOS behave like a Linux kernel or supply Linux system services. Another project may require an older supported Linux distribution with a different system-library stack. A VM can host that complete guest system without replacing the developer's primary OS.

VMs are also useful when testing OS upgrades, system-service behavior, installer scripts, firewall rules, and crash recovery. These are machine-level concerns rather than simply application dependency concerns.

## How it works technically

The hypervisor or virtualization layer presents virtual CPUs, memory, storage devices, and network interfaces. The guest kernel manages its own processes and makes I/O requests through those virtual devices. Hardware-assisted virtualization enables efficient execution on supported combinations; emulation of a different CPU architecture is a separate concern and can have different costs.

```text
Application → guest libraries → guest kernel
                                   ↓
                 virtual CPU / memory / disk / network
                                   ↓
                      hypervisor and host hardware
```

A virtual disk stores the guest's filesystems. A virtual NIC may use NAT, bridging, or an isolated network. These choices determine whether the app is reachable only through forwarding, directly on a network, or solely from other test machines. Shared folders connect selected host files to the guest, weakening the separation for those files by design.

## A repeatable VM workflow

Manually installing software inside a VM can recreate the same drift problem at a new layer. A stronger workflow records a base guest image, resource configuration, provisioning steps, and verification checks. Tools such as Vagrant manage this lifecycle; the actual virtualization is supplied by a compatible provider. See the [Vagrant documentation](https://developer.hashicorp.com/vagrant/docs).

This illustrative `Vagrantfile` requires a box published for your chosen provider and CPU architecture. Replace both placeholders with a reviewed box and exact version; they are not executable defaults. The box must have a usable Python 3 installation for the simple HTTP-server exercise below.

```ruby
Vagrant.configure("2") do |config|
  config.vm.box = "YOUR_COMPATIBLE_BOX"
  config.vm.box_version = "YOUR_EXACT_BOX_VERSION"
  config.vm.hostname = "journey-dev"
  config.vm.network "forwarded_port",
    guest: 8080,
    host: 8080,
    host_ip: "127.0.0.1"
end
```

```sh
vagrant up
vagrant status
vagrant ssh

# Inside the guest, for a temporary HTTP connectivity experiment:
python3 -m http.server 8080 --bind 0.0.0.0
```

From a second host terminal, request `http://127.0.0.1:8080`. Stop the guest server with Ctrl+C before exiting the SSH session. `vagrant halt` stops the guest; `vagrant destroy` deletes its managed VM, so first preserve any data you intend to keep. Box identity and version settings are documented in [Vagrant machine configuration](https://developer.hashicorp.com/vagrant/docs/vagrantfile/machine_settings).

The same principle applies to manually managed desktop VMs: record the guest image and settings, provision through reviewed definitions, and verify behavior. The commands differ, but the environmental contract should remain explicit.

## Advantages and why they matter

**A complete guest OS boundary.** You can test a Linux service manager, filesystem permissions, and kernel-facing behavior in a real Linux environment. A Python venv cannot provide this boundary.

**Stronger separation between guest kernels.** Ordinary guest processes do not share one application kernel in the way ordinary Linux containers do. This can be valuable for tenant separation and risky system-level testing, while still requiring a patched hypervisor and careful device/sharing configuration.

**Compatibility for machine-oriented software.** Applications expecting multiple system services, particular OS packages, or a conventional boot sequence may fit a VM more naturally than a minimal application container.

**Controlled destructive experiments.** A disposable guest can host installer tests and OS configuration changes without directly changing the main host. Recorded images and provisioning make rebuilding the test environment practical.

## Disadvantages and their consequences

**An additional OS lifecycle.** The guest needs updates, disk management, accounts, logs, and maintenance. Ten application VMs can mean ten guest operating systems to patch and monitor.

**Resource and storage overhead.** Guest kernels and services consume memory; disk images and snapshots consume space. Actual performance depends on workload, caching, device configuration, and host capacity. Avoid inventing a universal “VMs are ten times slower” rule.

**Longer setup and artifact distribution can occur.** Downloading and bootstrapping a full guest image often involves more data and steps than starting an already-cached application image. But warm VMs and long-initializing containers complicate simple comparisons.

**Networking and filesystem integration add layers.** A listener can be correct inside the guest yet unreachable through a missing host forward. Shared-folder semantics and performance may differ from native guest storage. Diagnose each boundary explicitly.

**Snapshots are not complete backups.** Snapshots can depend on the original host storage and may capture an application-inconsistent moment. They do not replace independent backup retention and restore tests for valuable data.

## Failure analysis

| Symptom | Boundary to inspect | Example explanation |
| --- | --- | --- |
| Guest runs but browser cannot connect | Guest listener and forwarding | Service listens on guest loopback only |
| VM will not boot on another laptop | Provider/image/architecture compatibility | An image was prepared for a different virtual hardware target |
| Files are slow or behave differently | Shared-folder implementation | Metadata-heavy work crosses the host/guest boundary |
| Recreated VM behaves differently | Base/provisioning drift | Mutable package repositories changed installed versions |
| VM is lost and snapshots are also gone | Storage failure domain | Both were stored on the same failed disk |

## When to use it and how it combines with Docker

Use a VM when guest OS fidelity, kernel-level differences, machine-oriented software, or a separate guest boundary is central to the task. For a simple web app whose main challenge is packaging userspace dependencies, an application container can be a more direct unit of delivery.

The two approaches frequently combine. A cloud VM hosts Docker Engine; application containers share that VM's Linux kernel. Docker Desktop supplies a Linux execution environment for Linux containers on desktop systems that do not natively provide one. Understand which kernel your workload actually uses before diagnosing kernel-specific behavior.

## Practice and a decision checkpoint

Map the entire request path from host browser to forwarded port, guest interface, and application listener. Stop only the application, then only the VM, and observe the different failures. Describe which data survives each action and which operation destroys the virtual disk. Those lifecycle distinctions matter more than memorizing a VM tool's commands.

# 08 | containers | Container-based environments

Containers package an application's userspace and run its processes under a configured isolation boundary. They provide an application-oriented unit that can be built, tested, stored in a registry, and recreated across compatible execution environments. Docker makes that workflow accessible through image builds, runtime management, networks, volumes, and Compose.

## The problem this approach solves

Journey's interpreter and package versions now match locally, but deployment still depends on system libraries, filesystem paths, and a manually assembled server. Another developer also needs a particular PostgreSQL version. The team wants one artifact for the application and a repeatable way to connect the required services.

A container image captures a userspace filesystem and startup defaults. A runtime configuration supplies the remaining deployment choices: ports, mounts, environment, identity, limits, and credentials. These must be considered together rather than treating the image as the entire system.

## How it works technically

On Linux, namespaces provide isolated views of selected resources, cgroups account for and constrain resources, and permissions/security controls limit operations. A runtime configures these mechanisms and starts the application. An ordinary Linux container uses the execution host's kernel rather than booting its own private kernel.

```text
Source + dependencies + Dockerfile → image
Image + runtime configuration      → container process
Container process                  → shared host kernel
Durable data                       → explicit mounted/external storage
```

The image is not a running process. Multiple containers can use the same read-only image while having separate writable layers and lifecycles. A registry distributes artifacts; it does not run them. Docker's [platform overview](https://docs.docker.com/get-started/docker-overview/) describes these core object relationships.

On macOS or a Windows setup running Linux containers, the Linux host kernel is typically supplied by a VM or Linux backend. The container still requires CPU and kernel compatibility. Packaging a binary does not translate it to another instruction set.

## Worked example: move Journey into an image

Use the downloaded `docker-lab` directory and a working Docker Engine. Stop any host app already using port 8080. This uses the introductory Dockerfile from Chapter 10, which is intentionally simpler than the hardened runtime example later in the tutorial.

```sh
docker build -f Dockerfile.basic -t journey-web:basic .
docker run -d --name journey-approach \
  -p 127.0.0.1:8080:8080 journey-web:basic

curl -fsS http://127.0.0.1:8080/
docker logs --tail 20 journey-approach
docker inspect --format '{{.Config.Image}}' journey-approach

docker stop journey-approach
docker rm journey-approach
```

The app runs with dependencies from the image rather than the host's venv. The container's own listener must accept traffic on its network interface; the host mapping forwards only the selected host port. Removing this application container does not delete its image. Because this standalone exercise has no configured database, use the main Compose lab for the counter.

The Dockerfile makes the runtime easier to reproduce, but its mutable base tag and incomplete transitive locking still matter. Later chapters strengthen the build and deployment contract instead of pretending the first image solves every consistency problem.

## Advantages and why they matter

**A useful release artifact.** The tested image can be identified by digest and promoted between environments. This reduces the risk of independently reconstructing staging and production from changing package sources.

**Project-level service separation.** Different database versions can run in separate containers with deliberate networks and storage. Developers avoid modifying a single shared host database installation for every project.

**Efficient sharing.** Containers can share the host kernel and read-only image data. This often makes them a convenient unit for disposable test services and application instances, although workload resource requirements still exist.

**Explicit integration topology.** Compose describes service names, ports, dependencies, and volumes in version control. The integration environment becomes easier to inspect than a series of undocumented background services.

**Replacement-oriented operations.** A failed or outdated application instance can be recreated from a known artifact. This encourages separating durable state from disposable application processes and reduces reliance on manual server edits.

## Disadvantages and their consequences

**Shared-kernel security considerations.** A container is not equivalent to a separate physical machine. Privileged modes, sensitive mounts, daemon access, and kernel vulnerabilities can undermine isolation. Runtime authority matters as much as the image contents.

**More networking and storage concepts.** A container's localhost differs from the host's localhost. Writable-layer data disappears on removal; durable volumes need backups. These are manageable rules, but misunderstanding them can cause outages or data loss.

**Build and runtime are separate environments.** A build can succeed while the final image lacks a runtime library or has the wrong startup command. Multi-stage builds require deliberate artifact selection and end-to-end testing.

**Desktop overhead and development integration.** Linux backends, bind mounts, file watchers, native debuggers, and foreign-architecture emulation can introduce friction. Measure your actual edit/build/run cycle instead of assuming containers always accelerate local development.

**Operational responsibilities remain.** Someone still manages hosts or a platform, patching, TLS, identities, database migrations, observability, and recovery. An image that starts is not automatically a production-ready service.

## Failure analysis

| Symptom | Common incorrect assumption | Better model |
| --- | --- | --- |
| App cannot reach the database | Every localhost means the same machine | Use the destination appropriate to the caller's network namespace |
| New container lacks previous files | Writable layer is durable storage | Place important data in explicitly managed storage |
| Image runs on one CPU family only | Images are architecture-neutral | Build/test the intended platform variants |
| Image rebuild changes packages | Dockerfile alone guarantees identical inputs | Control bases, locks, artifacts, and build behavior |
| Unhealthy service keeps running | A probe automatically repairs a process | Health reporting and recovery controllers are distinct |

## When to use it and how it combines with other approaches

Use containers when reproducible userspace, service separation, integration testing, or artifact-based delivery provides concrete value. They may be unnecessary for a simple script with few dependencies. They may need a stronger isolation layer for hostile multi-tenant code or OS-specific system testing.

A robust workflow still uses documentation, dependency locks, and configuration management at the appropriate layers. VMs can provide the host boundary, while managed platforms can operate the container fleet. Containers fit into this design; they do not invalidate the other approaches.

## Practice and a decision checkpoint

Run the standalone image, change the host's Python environment, and verify that the container still uses its image dependencies. Then edit the source without rebuilding and explain why a container without a source bind mount still runs the old packaged code. Continue with Chapters 10–14 for builds, networking, storage, and the complete two-service lab.

# 09 | managed-platforms-serverless | Managed platforms and serverless

Managed platforms move part of infrastructure operation from the application team to a provider. They can accept source code, prebuilt artifacts, container images, or event-handler functions. “Serverless” describes a responsibility and execution model; servers still exist, but the application team does not manage them in the same way as its own VM fleet.

## The problem this approach solves

Journey's team wants to deliver an application, but maintaining hosts, load balancers, capacity, runtime patching, and deployment machinery is consuming its time. The immediate bottleneck is operational responsibility rather than dependency installation alone.

A platform can supply standardized deployment, routing, monitoring integration, and scaling behavior. In return, the application must satisfy the platform's contract. This is a transfer of work with constraints, not the disappearance of architecture and operations.

## Distinguish three useful service models

| Model | Typical input | Typical execution contract | Work retained by the team |
| --- | --- | --- | --- |
| Application PaaS | Source or application artifact | Platform-defined build/start process | Dependencies, app config, data, permissions, correctness |
| Managed container service | Container image | Service or job satisfying runtime requirements | Image maintenance, identity, resources, data, networking choices |
| Event-driven functions | Handler code or supported package/image | Invocation driven by an event source | Event semantics, retries, idempotency, credentials, business logic |

Individual products can support more than one model. A managed container service can be described as serverless; a platform can add job and worker execution modes alongside HTTP services. Evaluate the workload contract you actually select rather than relying on a product category alone.

## How the execution path works

```text
Source / image / function package
                 ↓ deploy
Platform control plane + configuration + workload identity
                 ↓
Managed execution instances ← request or event source
                 ↓
Durable database / object store / external services
```

The provider may create and replace execution instances, route traffic, and adjust capacity. Instance-local state should not be the only copy of important data. Multiple instances can process work concurrently, so sessions and counters need an appropriate shared data design.

## Worked example A: a managed HTTP container

For an HTTP container, verify the expected port, listening address, startup/shutdown behavior, request deadlines, authentication, and resource settings. For example, Cloud Run's service contract requires the ingress container to listen on `0.0.0.0` on its configured port and supplies a `PORT` environment variable. Its job contract instead requires useful work followed by a meaningful exit status. See the [Cloud Run container contract](https://cloud.google.com/run/docs/container-contract).

Journey's existing Gunicorn command binds to 8080. It can match a platform configured for that port. If adapting it to a variable supplied by the platform, a small Python Gunicorn config avoids pretending a JSON-array command automatically expands shell variables:

```python
# gunicorn.conf.py — illustrative adaptation
import os

bind = f"0.0.0.0:{int(os.environ.get('PORT', '8080'))}"
accesslog = "-"
errorlog = "-"
```

```dockerfile
# Include the config in the image before switching to the app user.
COPY gunicorn.conf.py /app/gunicorn.conf.py
CMD ["gunicorn", "--config", "/app/gunicorn.conf.py", "app:app"]
```

This is a configuration fragment, not a complete cloud deployment. Resource limits, concurrency, database connectivity, secrets, service identity, and ingress policy must still be chosen. The Compose hostname `db` will not automatically refer to a managed cloud database; supply the real endpoint and required connection-security configuration.

## Worked example B: an event-driven worker

Suppose an uploaded document triggers a processing job. A function receives the event, validates it, reads the object, performs work, and records the result. The event source may retry a failed invocation, and failure can occur after an external effect but before acknowledgment.

```text
Event with stable job ID
       ↓
Atomically claim or recognize previously completed work
       ↓
Perform processing with explicit time/resource bounds
       ↓
Commit result / durable completion record
       ↓
Return success to the event source
```

Design for idempotency using durable records or idempotency keys. A simple “check whether done, then do it” sequence can race if two workers run concurrently; use an atomic operation or transaction. AWS documents that retry behavior depends on the invocation path, so a single blanket statement about automatic retries is insufficient. See [Lambda retry behavior](https://docs.aws.amazon.com/lambda/latest/dg/invocation-retries.html).

## Advantages and why they matter

**Reduced infrastructure operation.** Teams can delegate substantial host, scheduling, and ingress work, concentrating on application behavior. This is especially useful when a small team lacks the capacity to operate a platform reliably itself.

**Standardized deployment paths.** Revisions, logs, routing, and identity integration can come through one supported workflow. Fewer custom deployment scripts can reduce accidental differences between environments.

**Elastic capacity for suitable workloads.** On-demand creation of instances can fit bursty requests or event-driven jobs. Some configurations can reduce idle compute use. Exact scaling and billing behavior depend on the chosen product and settings.

**Faster infrastructure adoption.** A team can obtain a managed execution model without first designing its own cluster. The benefit is operational focus, not a claim that every platform has fewer failure modes.

## Disadvantages and their consequences

**Runtime constraints shape the application.** Request deadlines, supported architectures, startup expectations, filesystem behavior, background execution, and connection handling can limit what a workload can do. Validate the selected service mode before choosing it.

**Cold starts and scaling dynamics.** Creating a fresh instance can add latency. Minimum warm capacity or provisioned capacity can mitigate this in some products, but changes cost and configuration. Measure end-to-end latency under realistic traffic patterns.

**Scaling can move the bottleneck.** More app instances can create more database connections or API calls than dependencies tolerate. Bound concurrency and connection pools; do not assume provider scaling protects downstream services.

**Provider coupling.** Container images improve packaging portability, but event formats, identities, network integration, secret APIs, routing, and deployment definitions can remain platform-specific. Migration effort extends beyond rebuilding the image.

**Costs require workload modeling.** Compare requests, execution duration, memory/CPU allocation, warm capacity, database charges, storage, logs, and network transfer. Serverless is not automatically cheaper for continuous heavy workloads, and a VM's compute bill is not its total operational cost.

**Responsibility remains shared.** Application vulnerabilities, access policies, dependency updates, data retention, backup, migrations, and recovery objectives remain important. A provider-operated server does not guarantee that your application's permissions or business logic are correct.

## When to use it and how it combines with Docker

Consider managed platforms when their workload contracts match your app and reducing infrastructure work has high value. Consider self-managed or alternative execution when you require incompatible system access, specialized devices, particular long-running behavior, or operational control the platform does not expose.

For Journey, keep Docker as the packaging/build unit and deploy the image to a managed container service with a separate durable database. For a document-processing extension, an event-driven worker may be suitable alongside the web app. Select each execution mode based on workload requirements rather than forcing the whole system into one category.

## Practice and a decision checkpoint

Write a deployment contract before selecting a provider: maximum request/job duration, expected bursts, acceptable startup delay, concurrency, database capacity, network access, identity, data durability, and recovery objectives. Then compare the provider's current documentation against it. A good choice has explicit tradeoffs you can explain, not simply fewer servers visible in a dashboard.
