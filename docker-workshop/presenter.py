"""Slide-specific teaching procedures. Commands are displayed, never auto-executed."""

DEMOS = {}


def demo(n, aim, state, steps, explain, recover):
    DEMOS[n] = dict(aim=aim, state=state, steps=steps, explain=explain, recover=recover)


def step(title, action, command='', expect=''):
    return dict(title=title, action=action, command=command.strip(), expect=expect)


demo(1, 'Orient the audience to the product, the presentation, and the evidence we will collect.',
     'Before class. Prerequisites installed; no pilot needs to be running yet.', [
    step('Prepare the screens', 'Open index.html in the audience window and presenter-notes.html on your own screen. Open a separate browser tab for http://127.0.0.1:3000, but explain that it will become available at slide 17.'),
    step('Name the terminals', 'Label four terminal tabs A: Catalog, B: Orders, C: Client, D: Control. Enter the workshop-store directory in each. D runs checks and Docker commands; A–C later hold foreground web servers.', 'pwd\nls scripts compose.yaml services client sql', 'The working directory ends in workshop-store. All five listed paths exist.')],
     'Say: “We will keep the same API and data while changing where the processes run. At every handoff we will check both new requests and an order saved earlier.” Ask beginners to follow the request arrows and experienced engineers to track what each isolation boundary actually guarantees.',
     'If you opened the repository root, run cd workshop-store. If you extracted the pilot ZIP, enter its workshop-store folder directly. Do not start a second prebuilt stack on the same ports for the opening preview.')

demo(2, 'Define the acceptance test before changing infrastructure.', 'Source walkthrough only. Execute the test at slide 18 after startup.', [
    step('Show the test', 'In D, display the test and point to the assertions for 201, 200 with the same ID, and 409.', 'cat scripts/smoke.py', 'The final assertion calls Catalog activity, so both directions of service communication are exercised.'),
    step('State the evidence to keep', 'Tell the room that each run creates one order. At slide 18 we will save one separate known order in .state/presenter-order.json for migration and recovery comparisons.')],
     'Say: “A green homepage cannot tell us whether a write reached PostgreSQL. This check goes through the browser-facing proxy, verifies a write, and verifies a safe replay. We will also retain a specific old record so that creating a fresh order cannot hide data loss.”',
     'Do not run the smoke script against a nonexistent app. Use the source to preview the expected output, then perform the live check at slide 18.')

demo(3, 'Make phase entry and exit conditions explicit.', 'Planning slide. The execution map at the top of the companion is the checklist.', [
    step('Identify the handoffs', 'Walk through slides 14–18 for native setup, 29–33 for one container, 38–39 for database transfer, 45 for full Compose, and 47–60 for inspection and recovery.'),
    step('Set the teaching pace', 'Plan 145 minutes for a rehearsed demonstration. Allow roughly 3–4 hours plus breaks when participants type the commands, inspect output, and troubleshoot. Treat this as a planning estimate rather than a guarantee.')],
     'Say: “Do not jump to the next phase because a command returned. Each checkpoint has a behavior to verify. We stop writers before copying state, retain the data volumes during the final switch, and restore healthy dependencies between failure drills.”',
     'If time is short, demonstrate the main sequence yourself. Leave cache experiments, Linux internals, and development reload as follow-along extensions with their notes intact.')

demo(4, 'Explain the UI actions that correspond to real backend work.', 'Opening preview uses the slide screenshot. Repeat live at slide 17.', [
    step('Point to the product list', 'Explain that Refresh products reads Catalog and its PostgreSQL instance. Point to Buy one and explain that Orders will request the current price before writing its own row.'),
    step('Preview the activity action', 'Point to Activity. Explain the separate Catalog → Orders summary request. Keep the live clicks for slide 17 so the first phase still begins entirely native.')],
     'Say: “A purchase is deliberately small: product ID, quantity, and a captured price. There is no payment or stock reservation. The page lets us observe the consequences of moving one dependency without adding a frontend build system.”',
     'If you use a prerecorded screenshot during a failed rehearsal, label it as a capture. Do not describe it as proof that the current system is healthy.')

demo(5, 'Locate the data ownership boundary in SQL.', 'Source only; no database is required.', [
    step('Compare the schemas', 'In D, display each file separately. Point to price_cents in products and unit_price_cents in orders.', 'cat sql/catalog.sql\ncat sql/orders.sql', 'Orders has a product_id value, but no cross-database foreign key. Its idempotency_key is UNIQUE.'),
    step('Ask about a changed price', 'Ask whether changing today’s Catalog price should rewrite an old order. Explain that the stored snapshot preserves the accepted unit price.')],
     'Say: “The database boundary matches ownership. A service can evolve its data through its own API and migration policy. Separate instances do not themselves enforce good domain design or make a multi-service transaction atomic.”',
     'If a participant expects a SQL JOIN across the two instances, trace the HTTP price lookup on slide 7. Keep production replication and event propagation as discussion, not an unimplemented pilot feature.')

demo(6, 'Trace a read from the browser to its owner.', 'Architecture walkthrough. Live requests start at slide 17.', [
    step('Read the proxy', 'Show that the proxy accepts only catalog or orders and selects a fixed upstream.', 'cat client/app.py', 'The browser calls /api/catalog/products; the proxy forwards /products to Catalog.'),
    step('Follow the SQL', 'Show the products handler and its local database connection.', 'cat services/catalog/app.py', 'Only Catalog executes SELECT on products. The browser never connects to PostgreSQL.')],
     'Say: “Distinguish the browser, the client server, and the backend. The same machine can host all three, but they have different responsibilities. Later the client server will resolve Docker service names while the browser continues to use its localhost origin.”',
     'If someone points to the browser arrow and assumes it reaches catalog:8000 directly, show the proxy route again and defer the actual Network panel proof to slide 46.')

demo(7, 'Explain the exact write sequence and where it can fail.', 'Source walkthrough. The command-level trace is performed at slide 47.', [
    step('Read the order handler', 'In D, locate input validation, lookup by idempotency key, the upstream price call, and the INSERT.', 'cat services/orders/app.py', 'The first database context ends before the HTTP price request. A second context performs the insert.'),
    step('Explain the duplicate race', 'Point to ON CONFLICT DO NOTHING, the subsequent SELECT, and same_payload. Ask why an application-level lookup alone would not prevent two simultaneous inserts.')],
     'Say: “An accepted order stores a price snapshot. The unique constraint arbitrates duplicate keys even if concurrent requests both miss the initial lookup. The HTTP call occurs outside the write transaction, so waiting for Catalog does not keep that transaction open. This still provides no atomic stock reservation or payment.”',
     'If the demonstration drifts into distributed transactions, record that as a production extension. The current code makes a read-only price call and one local write.')

demo(8, 'Show reverse communication without creating a recursive health dependency.', 'Source walkthrough now; live Activity at slides 17 and 18.', [
    step('Locate both endpoints', 'Read Catalog activity and Orders summary side by side.', 'cat services/catalog/app.py\ncat services/orders/app.py', 'Catalog activity calls /summary/<product_id>; Orders summary runs SQL and does not call Catalog.'),
    step('Walk the termination point', 'Trace Catalog → Orders → Orders DB. Ask the audience where the request ends and distinguish it from the Orders → Catalog path for a new purchase.')],
     'Say: “Two services can call each other for different operations without each request looping forever. The endpoints define the call graph. Readiness later checks only a service’s own database, so readiness does not recursively ask its peer whether it is ready.”',
     'If Activity fails later while products still load, inspect Orders and Orders DB. Product-list success alone does not exercise the reverse conversation.')

demo(9, 'Connect external URLs to internal routes and response codes.', 'Static contract now; live curls at slides 17–18 and 47.', [
    step('List the route mapping', 'Read the decorators and map /api/orders/orders to the Orders /orders handler. Map /api/catalog/products/1/activity to Catalog /products/1/activity.', 'cat client/app.py\ncat scripts/smoke.py', 'The repeated orders segment is intentional: the first selects the service; the second is its resource path.'),
    step('Name the failure contract', 'Explain 201 for a new row, 200 for replay, 409 for a changed payload under the same key, and 503 for an unavailable dependency.')],
     'Say: “Containerization should preserve this contract. We will change addresses used between processes, but consumers should still receive the same business behavior. Our pilot deliberately maps some invalid-product responses to dependency unavailable; that is a known API limitation.”',
     'When a curl returns 404, check the two-part proxy path before debugging Docker networking. A response with an HTTP status means some server was reached.')

demo(10, 'Check the host tools and Docker target before the workshop.', 'D at workshop-store. Prerequisites must be installed before class; this is a verification, not a package installation script.', [
    step('Verify native binaries', 'Run on the host as your normal user. PostgreSQL must be major version 17 for this lab.', 'python3 --version\nfor tool in initdb pg_ctl psql createdb pg_dump pg_restore; do command -v "$tool"; done\ninitdb --version\npg_dump --version', 'python3 reports 3.12.x and PostgreSQL tools report 17.x. Every command -v prints a path.'),
    step('Check the Docker endpoint', 'This prerequisite check does not launch a container. Read the context endpoint and confirm it is your local Desktop or local Engine.', 'docker context show\ndocker context inspect --format \'{{.Endpoints.docker.Host}}\'\ndocker version\ndocker compose version', 'Client and Server sections are available; Compose is v2. A remote ssh:// or remote tcp:// endpoint requires choosing the intended local context before continuing.'),
    step('Inspect occupied ports', 'On macOS use the command below. On Linux/WSL use ss -ltnp and inspect 3000, 8001, 8002, 5433, and 5434.', 'lsof -nP -iTCP:3000 -iTCP:8001 -iTCP:8002 -iTCP:5433 -iTCP:5434 -sTCP:LISTEN', 'No pilot listeners before the first native run. lsof can return exit status 1 when no listeners match.')],
     'Say: “The Docker CLI may point to a different machine. Bind mounts, ports, and host PIDs refer to that engine’s host. We need local execution because the hybrid phase connects to native services on this workstation.”',
     'For Homebrew with PostgreSQL 17 already installed, use export PATH="$(brew --prefix postgresql@17)/bin:$PATH" and recheck versions. Put the same PATH in A–D. Start Docker Desktop or the local Engine if Server is unavailable. Inspect unfamiliar port owners rather than killing them.')

demo(11, 'Start the native phase with a known directory and configuration.', 'No workshop web servers or database containers occupy the reserved ports.', [
    step('Clear shell overrides', 'In each of A–D, remove only these pilot-specific overrides so the launch scripts use their documented defaults.', 'unset DATABASE_URL CATALOG_URL ORDERS_URL PILOT_URL PILOT_PORT PILOT_IMAGE COMPOSE_FILE COMPOSE_PROJECT_NAME\npwd', 'All four terminals are in the same workshop-store directory.'),
    step('Open the baseline checklist', 'Explain that slides 14, 15, 16, 17, and 18 start databases, install environments, initialize schemas, launch servers, then verify behavior. Slides 12–13 preview the topology.')],
     'Say: “We are about to run host processes. The earlier Docker version command was only a prerequisite check. No Docker runtime participates in phase zero. A project-specific virtual environment and a native database directory will become visible on this machine.”',
     'If an earlier workshop Compose stack is still running, inspect docker compose ps first and deliberately stop that project before beginning. Preserve its data; a fresh migration exercise requires empty destination volumes or a separate dedicated project.')

demo(12, 'Distinguish logical servers from actual operating-system process counts.', 'Explain the topology now. Execute this inspection after slide 17 has started the servers.', [
    step('Inspect processes after startup', 'Return here or run these commands from the slide 17 note once the app is live.', "ps -ax -o pid,ppid,command | grep -E '[g]unicorn|[p]ostgres'", 'There are three logical web services and two database instances. Gunicorn workers and PostgreSQL child processes make the OS process count greater than five.'),
    step('Match listeners to services', 'On macOS run lsof; on Linux use ss -ltnp. Read the five addresses against slide 13.', 'lsof -nP -iTCP:3000 -iTCP:8001 -iTCP:8002 -iTCP:5433 -iTCP:5434 -sTCP:LISTEN', 'The listeners bind 127.0.0.1 on the reserved ports.')],
     'Say: “Five means five logical servers in our architecture, not five PIDs. Multiple workers can serve one endpoint. All these native listeners still share the host network namespace, which is why the two PostgreSQL instances need distinct ports.”',
     'If you run the command before startup, an empty result is expected. Do not fabricate process output. If a listener is missing after slide 17, inspect that service’s terminal or .state database log.')

demo(13, 'Make addresses relative to the caller explicit.', 'Port map preview; run the connection checks after slides 14–17.', [
    step('Inspect native configuration', 'Show the default DATABASE_URL and peer URLs used by each launcher.', 'cat scripts/local-service.sh', 'Catalog uses host port 5433, Orders uses 5434; both web services call host API ports 8001 and 8002.'),
    step('Ask for a prediction', 'Ask why both final database containers can listen on 5432. Explain that their private network namespaces separate the listeners, while host publication still needs distinct host ports.')],
     'Say: “An address is incomplete without naming the caller. For a native Catalog process, 127.0.0.1 reaches this workstation. In a bridge-networked container it reaches that container’s network namespace. We will test this explicitly at slide 31.”',
     'If a participant changes database ports prematurely, restore the native defaults before the smoke test. Keep the port map fixed until the phase transition explains the change.')

demo(14, 'Create and verify both native PostgreSQL clusters.', 'D. PostgreSQL 17 on PATH; 5433/5434 free; normal OS user.', [
    step('Read and start', 'Explain initdb, pg_ctl, CREATE ROLE, and createdb before executing the helper.', 'cat scripts/native-db.sh\nsh scripts/native-db.sh start', 'Two cluster directories appear under .state. Startup completes without resetting existing data.'),
    step('Verify TCP authentication and instance ports', 'These are intentionally public teaching passwords. Each query uses the application role over loopback TCP.', 'PGPASSWORD=catalog_dev psql -h 127.0.0.1 -p 5433 -U catalog_app -d catalog -c "SELECT current_database(), current_user, inet_server_port();"\nPGPASSWORD=orders_dev psql -h 127.0.0.1 -p 5434 -U orders_app -d orders -c "SELECT current_database(), current_user, inet_server_port();"', 'catalog/catalog_app/5433 and orders/orders_app/5434. The application tables do not exist until slide 16.')],
     'Say: “initdb creates a PostgreSQL cluster, which can hold multiple databases. We deliberately use two clusters to make lifecycle independence visible. The script’s private local sockets support administration; the application uses SCRAM-authenticated TCP.”',
     'Read tail -n 40 .state/catalog.log and tail -n 40 .state/orders.log. Check PATH, major version, directory permissions, and port owners. Do not delete a data directory or stale-looking PID file while its server might still be running.')

demo(15, 'Create independent Python dependency environments.', 'D. Native databases may stay up. Python 3.12 and internet/package cache available.', [
    step('Install the three environments', 'Explain that this installs dependencies but starts no web server.', 'cat requirements.txt\nsh scripts/setup-python.sh', 'The script completes for Catalog, Orders, and Client.'),
    step('Prove the interpreter selection', 'Show the interpreter path and one installed package in each environment.', 'for role in catalog orders client; do ".venv-$role/bin/python" -c "import sys, flask; print(sys.executable); print(flask.__file__)"; done', 'Three distinct .venv paths appear even though the dependency list is identical.')],
     'Say: “A virtual environment changes interpreter and package resolution. It does not create a network namespace, a separate kernel, or a database server. These remain host concerns. We retain all three environments for the native application stages.”',
     'If pip fails, resolve connectivity or the Python version before proceeding. Do not run pip with sudo. Direct pins are not a complete hash-locked dependency tree; this is a workshop dependency set.')

demo(16, 'Initialize schemas explicitly and verify the constraints.', 'D. Both native DBs running and all three virtual environments installed.', [
    step('Apply the initial schema', 'Read the migration module, then run it against both local endpoints.', 'cat services/migrate.py\nsh scripts/migrate-local.sh', 'Both schema operations complete successfully.'),
    step('Inspect the result', 'Query products and describe orders.', "PGPASSWORD=catalog_dev psql -h 127.0.0.1 -p 5433 -U catalog_app -d catalog -c 'TABLE products;'\nPGPASSWORD=orders_dev psql -h 127.0.0.1 -p 5434 -U orders_app -d orders -c '\\d orders'", 'Three seeded products and a UNIQUE constraint on idempotency_key.'),
    step('Demonstrate safe bootstrap repetition', 'Run the bootstrap again and explain what it does and does not update.', 'sh scripts/migrate-local.sh', 'No duplicate seeds. Existing rows remain. CREATE TABLE IF NOT EXISTS does not evolve an existing table definition.')],
     'Say: “Schema setup is a separate lifecycle step. We can observe its failure before serving requests. This initial bootstrap is repeatable, but a real schema change needs a versioned migration and compatibility with old and new application releases.”',
     'If connections fail, repeat slide 14’s queries. If SQL fails, read the exact error before editing schemas. Do not drop tables to silence a migration failure when preserving a known dataset.')

demo(17, 'Launch the native app and perform the first visible purchase.', 'A–D at workshop-store. Schema checks from slide 16 passed.', [
    step('Start Catalog in A', 'Run this alone and leave it in the foreground.', 'sh scripts/local-service.sh catalog', 'Gunicorn listens on 127.0.0.1:8001.'),
    step('Start Orders in B', 'Run this in B, not below the still-running command in A.', 'sh scripts/local-service.sh orders', 'Gunicorn listens on 127.0.0.1:8002.'),
    step('Start Client in C', 'Leave C in the foreground too.', 'sh scripts/local-service.sh client', 'Gunicorn listens on 127.0.0.1:3000.'),
    step('Exercise the browser and inspect in D', 'Open http://127.0.0.1:3000. Choose Refresh products, Buy one for Studio notebook, then Activity. Point to the returned order and activity fields.', 'curl -sS http://127.0.0.1:3000/api/catalog/products\ncurl -sS http://127.0.0.1:3000/api/orders/orders\nps -ax -o pid,ppid,command | grep -E \'[g]unicorn|[p]ostgres\'', 'Product JSON and an order list arrive. The process view now provides the live evidence previewed on slide 12.')],
     'Say: “The page and all APIs run as native processes. The browser uses the client proxy, so these requests already match the URLs we will retain through the Docker migration. Keep A–C visible to show that each terminal controls one server lifecycle.”',
     'If the page fails, check C first. If only an API fails, inspect its terminal and database connection. Do not advance until all three UI actions work. Keep the page open, but remember pending retry keys live only in its memory.')

SAVE_ORDER = '''mkdir -p .state
PRESENTER_KEY="presenter-$(python3 -c 'import uuid; print(uuid.uuid4().hex)')"
printf '%s\\n' "$PRESENTER_KEY" > .state/presenter-key.txt
curl --fail-with-body -sS http://127.0.0.1:3000/api/orders/orders \\
  -H 'Content-Type: application/json' \\
  -H "Idempotency-Key: $PRESENTER_KEY" \\
  -d '{"product_id":1,"quantity":1}' > .state/presenter-order.json
python3 -m json.tool .state/presenter-order.json'''
REPLAY = '''PRESENTER_KEY=$(cat .state/presenter-key.txt)
curl --fail-with-body -sS http://127.0.0.1:3000/api/orders/orders \\
  -H 'Content-Type: application/json' \\
  -H "Idempotency-Key: $PRESENTER_KEY" \\
  -d '{"product_id":1,"quantity":1}' > .state/presenter-replay.json
python3 - <<'PY'
import json
from pathlib import Path
original = json.loads(Path('.state/presenter-order.json').read_text())
replayed = json.loads(Path('.state/presenter-replay.json').read_text())
fields = ('id', 'idempotency_key', 'product_id', 'quantity', 'unit_price_cents', 'created_at')
assert all(original[k] == replayed[k] for k in fields), (original, replayed)
print('Original order preserved:', original['id'])
PY'''

demo(18, 'Capture a native behavioral baseline and a durable record to compare later.', 'D. All native services running; browser actions passed.', [
    step('Run the contract test', 'Read each output field aloud. Explain that this test creates an additional order on every run.', 'python3 scripts/smoke.py', 'PASS, idempotent_replay true, conflicting_replay_rejected true, reverse_service_call true.'),
    step('Save a known order', 'Run this block in D. It writes only presenter evidence under the already ignored .state directory. Keep these files for all later phases.', SAVE_ORDER, 'JSON with id, idempotency_key, product_id 1, quantity 1, price, and created_at.'),
    step('Prove a replay', 'Load the key from disk so a new shell can repeat the check. Compare every persisted field, not merely the numeric ID.', REPLAY, 'Original order preserved: followed by the saved ID.')],
     'Say: “This saved row is our continuity evidence. A restarted database could allocate the same numeric ID, so we compare the key, product, quantity, price, and timestamp too. A replay returns the stored row and should not insert another one.”',
     'If curl fails, do not accept an empty JSON file as evidence. Fix the failing path and rerun the save block with a fresh key. Once the baseline succeeds, preserve the files instead of replacing them after a migration failure.')

demo(19, 'Reproduce a host port conflict without disrupting the working baseline.', 'A’s original Catalog remains running. D is free.', [
    step('Attempt a duplicate Catalog', 'Run in D. Let Gunicorn report the bind error, then use Ctrl-C only in D if it is still retrying.', 'sh scripts/local-service.sh catalog', 'Address already in use / connection in use for 127.0.0.1:8001.'),
    step('Prove the original survived', 'After the duplicate exits, request the original service through the client.', 'curl --fail-with-body -sS http://127.0.0.1:3000/api/catalog/products', 'The original Catalog still serves products.')],
     'Say: “Another virtual environment would not change this result. The host endpoint is already occupied. Later separate bridge containers can listen on the same internal port, but publishing both onto one host endpoint would still conflict.”',
     'If the duplicate starts successfully, the original was not listening. Stop the accidental replacement, restore A with the native launcher, and verify slide 18 before continuing. Do not use killall.')

demo(20, 'Identify which inputs native setup captures and which still belong to the workstation.', 'Native baseline remains live.', [
    step('Inspect captured dependencies', 'In D, compare pinned requirements with the host executable versions.', 'cat requirements.txt\npython3 --version\npsql --version\nuname -s\nuname -m', 'Python packages are captured in a file; OS, interpreter build, PostgreSQL installation, and architecture remain external inputs.'),
    step('Collect one real example', 'Ask an engineer for an environment mismatch they have diagnosed. Place it in the captured or host-owned category. Avoid manufacturing a broken dependency just for this slide.')],
     'Say: “We already have useful automation. The next improvement is to make more of the userspace environment an explicit build input. Kernel behavior, credentials, state, and external networking will still require separate decisions.”',
     'If versions differ among participants, record the difference. Do not upgrade a working database in the middle of the workshop. Reestablish the documented prerequisites before using that machine for the live path.')

demo(21, 'Explain where the execution kernel lives.', 'Conceptual comparison; do not install a hypervisor during the presentation.', [
    step('Identify the host', 'Show the workstation kernel identity. At slide 30 we will compare it with the running container.', 'uname -srm', 'macOS reports Darwin. Native Linux reports Linux.'),
    step('Trace the two boundaries', 'Point to virtual hardware and guest kernel for a VM. For a Linux container point to packaged userspace and the execution host’s shared Linux kernel. On Desktop include the Linux VM beneath the containers.')],
     'Say: “VMs and containers can be nested. Docker Desktop’s Linux containers share the VM’s Linux kernel. A native Linux Engine uses the host kernel. Choosing the boundary depends on compatibility, operations, and trust requirements.”',
     'uname output alone does not prove the strength of isolation. Do not imply that the container has a dedicated kernel because it contains a Linux distribution’s files.')

demo(22, 'Begin the hybrid stage by releasing only the Catalog endpoint.', 'Native baseline and saved order from slide 18 exist.', [
    step('Stop Catalog only', 'In A press Ctrl-C and wait for Gunicorn to exit. Leave B, C, and both native databases running. A will later run the foreground Catalog container.'),
    step('Verify what still works', 'In D, query Orders and then Catalog through the client.', 'curl -sS -w "\\nHTTP %{http_code}\\n" http://127.0.0.1:3000/api/orders/orders\ncurl -sS -w "\\nHTTP %{http_code}\\n" http://127.0.0.1:3000/api/catalog/products', 'Orders list is 200; Catalog proxy returns 503 until replacement starts.')],
     'Say: “We have changed one lifecycle. The order database and Orders process still work. During the next few explanatory slides, Catalog is intentionally unavailable. We will restore the same endpoint with a container at slide 30.”',
     'If everything stops, you interrupted more than A. Restart native Orders and Client, verify both native databases, and leave Catalog stopped. Do not run the smoke test until the replacement is live.')

demo(23, 'Connect each isolation mechanism to an observation we will make.', 'Conceptual bridge while Catalog is stopped; no inspection target exists yet.', [
    step('Name the concrete experiments', 'Point to network isolation tested at slide 31, mount and process views at slide 48, and cgroup settings at slide 49. Explain which are observations and which are policy configuration.'),
    step('Predict the exceptions', 'Ask what --network host removes from the native Linux hybrid path. Ask whether a read-only bind mount makes all of a container’s other paths read-only.')],
     'Say: “Namespaces change views, cgroups account for and constrain resources, and credentials and security policy restrict operations. They cooperate. None is a synonym for the whole container, and an image file itself is not a running isolation boundary.”',
     'Do not run docker exec before slide 30. If someone is using the Linux host-network helper, state clearly that its network namespace is shared for this temporary stage; the final Compose network experiment uses bridge networks.')

demo(24, 'Identify the client, server, and selected engine.', 'D. Local Engine reachable; native Orders/Client/DBs still running.', [
    step('Read the client/server versions', 'Run the commands separately and point to the server components without assuming one exact version.', 'docker context show\ndocker version\ndocker info --format \'OS={{.OperatingSystem}} Kernel={{.KernelVersion}} Driver={{.Driver}}\'', 'Docker reports the selected server’s OS and kernel. On Desktop these are inside its Linux environment.'),
    step('Trace a future run request', 'Explain CLI → Engine API → lifecycle/runtime setup → kernel process. Point out that application HTTP and SQL traffic does not pass through the CLI.')],
     'Say: “A creation failure at the Engine API is different from a database timeout inside a running process. The first asks us to inspect daemon access or configuration; the second asks us to inspect the application’s caller, address, and dependency.”',
     'If Server is unavailable, fix the local Docker service or context before building. Do not silently switch to a remote context just because it responds.')

demo(25, 'Separate image identity from running container identity.', 'Preview only. Run the comparison after slide 29 builds and slide 30 starts Catalog.', [
    step('Describe the inspection pair', 'Explain the two commands now. Run them after the referenced build/start steps.', 'docker image ls workshop-store\ndocker ps --filter name=workshop-catalog', 'After slide 30 the image list contains workshop-store:basic and the container list contains workshop-catalog.'),
    step('Ask about a rebuild', 'Ask whether rebuilding the same tag changes an already-running process. Explain that replacement is explicit; we demonstrate that later with Compose.')],
     'Say: “An image supplies files and defaults. A container adds runtime settings, mounts, network membership, and a lifecycle. Record both if you need to reproduce behavior. One image can serve several commands, which is how this pilot keeps builds small.”',
     'Empty lists before the build are expected. Do not use docker run simply to make the preview output look populated; follow slide 29 then slide 30.')

demo(26, 'Explain the first build recipe line by line.', 'D. Source inspection; Catalog remains stopped.', [
    step('Read the recipe', 'Point to base image, working directory, requirements copy, installation, source copy, and default command.', 'cat Dockerfile.basic\ncat requirements.txt', 'The default Gunicorn process imports services.catalog.app:app and binds container port 8000.'),
    step('Predict cache invalidation', 'Ask which instructions depend on requirements.txt and which depend on application source. Explain why copying dependency metadata before source helps reuse.')],
     'Say: “FROM contributes the Python userspace, not a new running kernel. COPY brings selected build-context files into the image. RUN executes a build step. CMD supplies the default process at runtime, and the helper can override it.”',
     'Do not compare the basic image’s root defaults with the hardened final runtime as if they were identical. The final Dockerfile adds a non-root user and a separate dependency stage at slide 58.')

demo(27, 'Plan an observable cache experiment.', 'Cache execution is grouped at slide 29 after the context review on slide 28.', [
    step('Mark the expected cache boundaries', 'Read Dockerfile.basic and identify the requirements COPY/RUN pair, then the services COPY. Tell the audience the slide 29 experiment changes only a comment in a disposable copy of the source.'),
    step('Predict the output', 'Explain that an unchanged second build should reuse eligible cached steps. A source-only edit should leave the dependency installation cached if those inputs and the builder cache remain available.')],
     'Say: “Cache reuse depends on inputs and the selected builder. It is an optimization we can inspect, not a correctness requirement. We will avoid editing the live native source for this experiment so a presentation detour cannot change its behavior.”',
     'If the builder reports no cache, check whether it is a fresh builder or the base image/input changed. Do not equate an uncached build with a failed build. The precise live commands are in slide 29.')

demo(28, 'Review the build context before sending it to the builder.', 'D. No build command has been run in this sequence yet.', [
    step('Read the context exclusions', 'Show that native databases, virtual environments, backups, and environment files are excluded.', 'cat .dockerignore\ncat Dockerfile.basic', 'COPY instructions use requirements.txt, services, and sql. .state and native-export.* are excluded from the context.'),
    step('Explain the final dot', 'Point ahead to docker build ... . and explain that the dot selects the current directory as context. A broad COPY would only see files not excluded by .dockerignore.')],
     'Say: “The build context is an input boundary. We should not send local database files or secrets to the builder. A later layer deleting a copied secret would not remove it from earlier image layers. Secret delivery needs its own mechanism.”',
     'If the context path is wrong, return to workshop-store before building. Do not place real credentials in these teaching files. The visible passwords are deliberately local dummy values.')

demo(29, 'Build the basic image and demonstrate cache reuse with a controlled source change.', 'D. Docker ready; Dockerfile.basic reviewed. Native Catalog stopped, other native components remain running.', [
    step('Build and inspect', 'Allow the first build to finish. Initial pulls and dependency installation need internet or an existing cache.', 'docker build --progress=plain -f Dockerfile.basic -t workshop-store:basic .\ndocker image inspect workshop-store:basic --format \'ID={{.Id}} OS={{.Os}} Arch={{.Architecture}} Cmd={{json .Config.Cmd}}\'', 'A local Linux image exists; its architecture matches the selected build platform.'),
    step('Repeat unchanged', 'Run the identical build and point to cached instructions.', 'docker build --progress=plain -f Dockerfile.basic -t workshop-store:basic .', 'Eligible steps display CACHED. Exact log wording depends on the builder.'),
    step('Optional: change only a disposable context', 'Use D. The temporary directory contains only known build inputs. The real application source is never edited. Remove exactly this temporary directory after inspecting the output.', 'CACHE_DEMO_DIR=$(mktemp -d)\ncp Dockerfile.basic requirements.txt .dockerignore "$CACHE_DEMO_DIR/"\ncp -R services sql "$CACHE_DEMO_DIR/"\nprintf \'\\n# Presenter cache experiment\\n\' >> "$CACHE_DEMO_DIR/services/catalog/app.py"\ndocker build --progress=plain -f "$CACHE_DEMO_DIR/Dockerfile.basic" -t workshop-store:cache-demo "$CACHE_DEMO_DIR"\nrm -r "$CACHE_DEMO_DIR"\nunset CACHE_DEMO_DIR', 'Dependency installation remains cacheable; the services COPY and later dependent steps are rebuilt.')],
     'Say: “We have built an artifact but have not started a service. Notice which inputs invalidate which work. Cache output is evidence of build reuse; it does not prove the application is ready or that the image is secure.”',
     'On failure, read the first failed instruction. Check network access for pull/install failures and context paths for COPY failures. Keep workshop-store:basic as the runtime image; the cache-demo tag is only an optional artifact.')

demo(30, 'Replace native Catalog with the basic container and prove unchanged behavior.', 'A is stopped. B and C plus both native DBs remain running. workshop-store:basic exists.', [
    step('Choose exactly one platform command', 'In A on a local Docker Desktop context run the command below. On native rootful Linux use sh scripts/one-container.sh linux instead. Keep the command in the foreground.', 'sh scripts/one-container.sh desktop', 'Desktop publishes 127.0.0.1:8001 → container 8000. The Linux variant uses host networking and binds host 8001.'),
    step('Verify the hybrid system in D', 'Run the same behavior check, then inspect the image/container pair introduced on slide 25.', 'python3 scripts/smoke.py\ndocker image ls workshop-store\ndocker ps --filter name=workshop-catalog\ndocker exec workshop-catalog uname -srm', 'PASS. Catalog runs as a Linux container while the other services and databases remain native.'),
    step('Verify the original row', 'Use the saved key and complete field comparison.', REPLAY, 'Original order preserved.')],
     'Say: “The browser still sees the client’s origin. The boundary change is inside Catalog’s execution and its outbound configuration. On Desktop, host.docker.internal reaches host services. On native Linux, this helper deliberately shares host networking to keep native databases bound to loopback.”',
     'Read docker logs workshop-catalog and native database logs if smoke fails. Check whether A’s old native process still owns 8001. Rootless Linux is not covered by this host-network helper; use a rehearsed Desktop/native-rootful environment for the hybrid demo or clearly skip it and continue with database containers.')

demo(31, 'Prove why localhost has a different meaning inside a bridge container.', 'Catalog container is running. The failure demonstration below applies to the Desktop helper; native Linux host mode intentionally behaves differently.', [
    step('Probe the wrong loopback endpoint', 'In D run this bounded Python probe. It prints the failure instead of modifying the real application configuration.', '''docker exec workshop-catalog python -c 'import socket; s=socket.socket(); s.settimeout(2); print("127.0.0.1:5433 connect_ex =", s.connect_ex(("127.0.0.1",5433))); s.close()' ''', 'On Desktop, nonzero errno: no PostgreSQL server listens on 5433 inside Catalog’s network namespace. On Linux host mode, zero can be correct.'),
    step('Test the actual configured database', 'This uses DATABASE_URL already supplied by the helper.', '''docker exec workshop-catalog python -c 'from services.common import database; c=database(); print(c.execute("SELECT current_database()").fetchone()); c.close()' ''', 'The configured connection returns catalog.'),
    step('Inspect the mode', 'Read the mode rather than guessing from the platform.', "docker inspect workshop-catalog --format '{{.HostConfig.NetworkMode}}'", 'Desktop helper uses the default bridge; Linux helper uses host.')],
     'Say: “The same string can refer to a different machine context. Our successful connection uses a host route on Desktop. The Linux helper is an explicit exception: sharing host networking removes that network namespace boundary for this stage.”',
     'No URL was changed, so no restoration is needed. If the configured connection fails, inspect host reachability and the native DB first. Do not expose PostgreSQL on all interfaces merely to force the example to work.')

demo(32, 'Locate the Desktop VM and explain the alternative Linux path.', 'Hybrid container still running.', [
    step('Compare execution kernels', 'In D compare host and container identities, then inspect publication.', 'uname -srm\ndocker exec workshop-catalog uname -srm\ndocker port workshop-catalog', 'macOS host reports Darwin while the container reports Linux. Desktop shows a host 8001 mapping; Linux host mode has no published-port mapping.'),
    step('Trace both directions', 'Point from Client to the published Catalog port, then from Catalog to host.docker.internal for native dependencies. On native Linux replace that story with the temporary shared host namespace.')],
     'Say: “The diagram represents Desktop. The native Linux helper has a different topology during this one phase. Our final Compose configuration converges on service names and bridge networks, so we must not accidentally carry the host-network exception into the final explanation.”',
     'If kernel versions happen to match on Linux, that is expected and is not evidence of a private kernel. If the Docker endpoint is remote, stop this hybrid exercise and select the rehearsed local environment.')

demo(33, 'Close the hybrid checkpoint and quiesce all web writers for migration.', 'Hybrid application healthy and baseline evidence files retained.', [
    step('Run the exit check in D', 'Confirm the application works before changing data placement.', 'python3 scripts/smoke.py', 'PASS in the hybrid configuration.'),
    step('Stop the web tier', 'Press Ctrl-C in A to stop the foreground --rm Catalog container. Then Ctrl-C in B and C to stop native Orders and Client. Leave both native databases running.'),
    step('Verify the container stopped', 'In D inspect the named container. Also confirm A–C returned to shell prompts.', 'docker ps --filter name=workshop-catalog', 'No running workshop-catalog. Native DBs are still available for export.')],
     'Say: “We stop every web writer before two sequential database exports so the pilot dataset remains stable between dumps. This is a coordinated workshop cutover, not a zero-downtime migration technique.”',
     'If the container did not stop with the terminal, use docker stop workshop-catalog after verifying its identity. Do not stop native databases until slide 38 has produced successful, nonempty exports.')

demo(34, 'Explain why state migration is a separate operation from packaging.', 'All web processes stopped; native PostgreSQL still running.', [
    step('Read the export procedure', 'In D inspect the two custom-format pg_dump commands. Do not execute them until slide 38 groups the cutover steps.', 'cat scripts/export-native.sh', 'Each dump authenticates to the corresponding native instance; output goes to a newly created native-export directory.'),
    step('Name the rollback point', 'Explain that the original .state clusters are retained after shutdown. We will not copy their live filesystem into a volume or delete them after import.')],
     'Say: “The image carries application files. PostgreSQL business state needs an explicit migration path. For this small quiesced pilot, logical export and restore makes that path visible and preserves the original native dataset for a deliberate rollback.”',
     'If any client or background writer is still active, stop it now. A successful dump command cannot by itself prove cross-database business consistency while writes continue.')

demo(35, 'Inspect the database-only Compose configuration before launching it.', 'D. Native DBs still own host ports 5433/5434. Do not start the containers yet.', [
    step('Read the temporary override', 'Show the host publications and merge it with the base config without creating containers.', 'cat compose.db.yaml\ndocker compose -f compose.yaml -f compose.db.yaml config --quiet\ndocker compose -f compose.yaml -f compose.db.yaml config', 'Only the database-only launch command on slide 38 selects catalog-db and orders-db; this rendered model still contains all declared services.'),
    step('Point to the separate identities', 'Identify separate data volumes, initial roles, database names, and health checks. Explain that both containers use internal PostgreSQL port 5432.')],
     'Say: “A configuration render does not start anything. We must first export and stop the native servers that currently own these host ports. The override gives native apps the same loopback endpoints after the database move.”',
     'If config validation fails, fix YAML or missing Compose support before the cutover. Do not run an unqualified up here: that would start more than the two database services.')

demo(36, 'Distinguish data volume identity from database container identity.', 'Concept preview now; run inspection after slide 38 creates the volumes.', [
    step('Inspect after startup', 'Return to these commands after the database launch at slide 38.', "docker volume ls --filter label=com.docker.compose.project=workshop-store\ndocker inspect \"$(docker compose ps -q orders-db)\" --format '{{range .Mounts}}{{println .Type .Name .Destination}}{{end}}'", 'The orders-data volume mounts at /var/lib/postgresql/data. The SQL bootstrap file is a separate read-only bind mount.'),
    step('Explain retained state', 'Point out that down without -v retains named volumes. A recreated database container reuses that state; an empty new volume triggers initialization.')],
     'Say: “A Docker volume is still storage on the engine’s host or its configured backend. It survives container replacement but does not guarantee survival of host loss. A backup and an independently tested recovery procedure remain necessary.”',
     'Do not browse or edit live PostgreSQL storage files from the host. If there is no container ID yet, defer inspection until startup rather than passing an empty value to docker inspect.')

demo(37, 'Separate database initialization, schema bootstrap, and data restore.', 'Source walkthrough; destination containers not started until slide 38.', [
    step('Read the three mechanisms', 'Show the role initializer, schema SQL, and Python bootstrap runner.', 'cat sql/init-orders.sql\ncat sql/orders.sql\ncat services/migrate.py', 'The image entrypoint initializes the application role on empty storage; the schema job later creates tables; the restore transfers existing table data and definitions.'),
    step('Choose the migration path', 'For this journey we restore the native dumps into empty destinations. Do not run migrate-local first on those destinations. A fresh-start exercise with no imported data can use schema bootstrap instead.')],
     'Say: “Initialization scripts run when PostgreSQL initializes empty storage. Editing an init file will not update an already initialized volume. CREATE TABLE IF NOT EXISTS also does not evolve existing tables. These are different lifecycle mechanisms.”',
     'If the destination already contains tables, the restore helper intentionally refuses. Inspect its data and choose a separate fresh workshop environment rather than deleting it to make the demonstration proceed.')

demo(38, 'Transfer the stopped application’s native dataset into PostgreSQL containers.', 'All web writers stopped at slide 33. Native DBs running. Destination database volumes must contain no public tables.', [
    step('Export before stopping native DBs', 'Run in D and record the exact absolute directory printed. Inspect that both archive files are nonempty before proceeding.', 'sh scripts/export-native.sh', 'Native exports: /…/workshop-store/native-export.<suffix>. If the command fails, leave native DBs running.'),
    step('Set and verify the actual path', 'Replace the sample path with the one just printed. This is the only native-export path to use in the next commands.', 'NATIVE_EXPORT_DIR="/absolute/path/printed/by/export-native.sh"\ntest -s "$NATIVE_EXPORT_DIR/catalog.dump"\ntest -s "$NATIVE_EXPORT_DIR/orders.dump"\npg_restore --list "$NATIVE_EXPORT_DIR/catalog.dump"\npg_restore --list "$NATIVE_EXPORT_DIR/orders.dump"', 'Both tests succeed and both archive tables of contents are readable.'),
    step('Release ports and start only the two databases', 'The native stop retains .state data. Wait for both container health checks.', 'sh scripts/native-db.sh stop\ndocker compose -f compose.yaml -f compose.db.yaml up -d --wait catalog-db orders-db', 'Two healthy database containers occupy host loopback ports 5433/5434.'),
    step('Import the archives', 'The helper checks both destinations for existing public tables before restoring either.', 'sh scripts/restore-to-containers.sh "$NATIVE_EXPORT_DIR"', 'Restore completes with no SQL errors. Do not run migrate-local on the imported databases as a substitute for this step.'),
    step('Inspect records and storage', 'Check product data, order count, and volume identity before restarting the web tier.', "docker compose exec -T catalog-db psql -U catalog_app -d catalog -c 'TABLE products;'\ndocker compose exec -T orders-db psql -U orders_app -d orders -c 'SELECT count(*) FROM orders;'\ndocker volume ls --filter label=com.docker.compose.project=workshop-store", 'Seeded products and native order rows are present in the imported databases.')],
     'Say: “This is the data cutover. We preserve role ownership through the restore helper and keep the native clusters untouched on disk. At the next checkpoint we will verify the exact old row through the same API contract, which is stronger than looking only at a row count.”',
     'If restore refuses nonempty tables, stop and inspect. If one database restores and the other fails, do not blindly rerun against the partial result. For rollback before new writes, run docker compose -f compose.yaml -f compose.db.yaml down without -v, start the retained native clusters with sh scripts/native-db.sh start, then restart A–C. Retain dumps and diagnose the destination separately.')

demo(39, 'Verify the database-only container phase, then stop native writers again.', 'Both archives restored. Native DB servers stopped; container DBs healthy with loopback publications.', [
    step('Restart native web services', 'In A run sh scripts/local-service.sh catalog, in B run sh scripts/local-service.sh orders, and in C run sh scripts/local-service.sh client. Each remains in the foreground. Their default DB endpoints now reach the containers.'),
    step('Compare the original record in D', 'Run the saved-key comparison before generating more traffic.', REPLAY, 'Original order preserved with identical fields.'),
    step('Verify the full contract', 'Run smoke and refresh products and Activity in the browser.', 'python3 scripts/smoke.py', 'PASS while all web processes remain native and both databases run in containers.'),
    step('Prepare the next handoff', 'Press Ctrl-C in A, B, and C. Leave both database containers and their imported volumes intact.')],
     'Say: “The old loopback addresses now terminate in different execution environments, but the API contract and stored data survived. The next phase replaces native web processes with containers and removes the temporary host database publications.”',
     'If replay fails, compare the saved key with the imported Orders rows before creating a replacement baseline. Verify the actual export path and that no empty destination was accidentally bootstrapped instead of restored.')

demo(40, 'Define the final Compose topology and preserve imported state during the switch.', 'All native web servers stopped at slide 39. Database-only containers remain running.', [
    step('Review the upcoming switch', 'Explain that slide 45 will bring down the database-only containers and networks without deleting volumes, then launch the base model. Do not run those commands twice.'),
    step('Check that native web ports are released', 'On macOS inspect 3000, 8001, 8002. On Linux use ss -ltnp.', 'lsof -nP -iTCP:3000 -iTCP:8001 -iTCP:8002 -sTCP:LISTEN', 'No native web listeners. The DB host ports remain until the slide 45 switch.')],
     'Say: “The final service addresses belong to Docker networks. Only the client should publish a host port. We will remove the temporary database publications explicitly rather than assuming an existing container silently loses them.”',
     'If a native server remains, stop it in its own terminal. Do not delete volumes to resolve a port conflict. The saved order and imported data are part of the final acceptance test.')

demo(41, 'Connect network membership to allowed communication paths.', 'Read the model now; live membership inspection follows slide 45.', [
    step('Read each service’s networks', 'In D display the Compose file. Point to app, catalog-data, and orders-data.', 'cat compose.yaml', 'Catalog joins app and catalog-data; Orders joins app and orders-data; each DB joins only its data network; Client joins app.'),
    step('Ask which route is absent', 'Ask whether Catalog should resolve orders-db as a service peer. Explain that lack of common network membership limits the default service path. Runtime policy and database authorization are additional layers.')],
     'Say: “Network attachments express reachability, not domain authorization. Both APIs intentionally share the app network and can call each other. Their database networks remain separate and internal. The Docker host or anyone controlling the daemon still has powerful access.”',
     'Do not describe the data networks as protection against a privileged host administrator. The bounded DNS/TCP experiments at slide 48 demonstrate actual default reachability without claiming a complete security proof.')

demo(42, 'Read the effective Compose model before applying it.', 'D. Base file will be the final deployment input.', [
    step('Validate and render', 'Run the validation, then read the model. These dummy lab credentials appear in rendered output; do not use this technique on real secrets in a public talk.', 'docker compose config --quiet\ndocker compose config --services\ndocker compose config', 'Seven declared services: five long-running services and two one-shot migration jobs.'),
    step('Locate shared runtime settings', 'Point to the x-app anchor and explain that Compose expands YAML reuse into each application service. Identify image/build, command overrides, environment, and dependency conditions.')],
     'Say: “Compose declares relationships and launch settings. The rendered model helps catch an unexpected override before changing running resources. Seven service definitions does not mean seven continuously running servers.”',
     'If the model contains unexpected files or project names, clear COMPOSE_FILE/COMPOSE_PROJECT_NAME as in slide 11 and recheck the intended directory. Do not print real environment secrets to the audience.')

demo(43, 'Translate host addresses into service names while preserving browser URLs.', 'Configuration preview; DNS probes run after launch at slide 48.', [
    step('Compare launch inputs', 'Show the native defaults followed by Compose.', 'cat scripts/local-service.sh\ncat compose.yaml', 'Native peer URLs use 127.0.0.1:8001/8002; container peer URLs use catalog:8000 and orders:8000; DBs use their service names at 5432.'),
    step('Ask three callers', 'Ask what address the browser uses for products, what address Client uses for Catalog, and what address Catalog uses for its DB. Answers: /api/catalog/products on localhost:3000, catalog:8000, catalog-db:5432.')],
     'Say: “Docker service discovery belongs to attached containers. The browser is outside that network and should not be given catalog:8000 as its API URL. Publication and the client proxy bridge those caller contexts.”',
     'If someone cannot resolve catalog from their host shell, that is expected. Test service DNS from a container on the app network after launch rather than modifying host DNS.')

demo(44, 'Distinguish process liveness, own-database readiness, and business success.', 'Source/model inspection. Live health probes follow at slide 45 and the database failure drill at slide 53.', [
    step('Read health and dependencies', 'Show /health/live, /health/ready, service_healthy, and service_completed_successfully.', 'cat services/common.py\ncat compose.yaml', 'API readiness queries its own database. Migration completion gates API startup. Neither health endpoint recursively calls the peer API.'),
    step('Predict a later outage', 'Ask whether a container restarts automatically when its health status becomes unhealthy. Explain that restart policy acts on process exit; Compose startup conditions alone do not provide an ongoing dependency recovery controller.')],
     'Say: “An alive process can be unable to serve orders. Our ready check is deliberately narrow and does not verify all schema invariants. A passing health check is useful evidence, but the smoke test exercises a different, wider contract.”',
     'If an API is unhealthy at startup, inspect migration exits and its DB before increasing retries. A longer timeout cannot fix a bad URL, missing table, or invalid credential.')

demo(45, 'Launch the whole application and verify the imported dataset.', 'A–C stopped. Database-only phase passed. Imported named volumes must be retained.', [
    step('Remove the temporary publication topology', 'In D run this exactly without -v. The native DBs remain stopped.', 'docker compose -f compose.yaml -f compose.db.yaml down', 'Phase 2 containers and networks are removed; imported named volumes remain.'),
    step('Build and start the base model', 'Wait for database health, migration completion, and API readiness.', 'docker compose up -d --build --wait\ndocker compose ps -a', 'Five running services and two migration services exited with code 0. Client alone publishes 127.0.0.1:3000.'),
    step('Verify the service contract and old row', 'Run smoke, then the saved-key comparison below.', 'python3 scripts/smoke.py', 'PASS under full Compose.'),
    step('Prove continuity', 'Compare against the original native order.', REPLAY, 'Original order preserved.'),
    step('Inspect health and publication', 'Use Python already present in the image; no curl installation is needed inside containers.', '''docker compose exec -T catalog python -c 'import urllib.request; print(urllib.request.urlopen("http://127.0.0.1:8000/health/ready").read().decode())'
docker compose port client 8000
docker inspect "$(docker compose ps -q catalog-db)" --format '{{json .HostConfig.PortBindings}}' ''', 'Catalog ready, client loopback publication, and no host port bindings for the database.')],
     'Say: “We changed service placement and naming while preserving behavior and state. Exited migration containers are successful jobs, not failed long-running servers. We now have one launch model that expresses runtime policy as well as topology.”',
     'On failure use docker compose ps -a and docker compose logs --tail 60 catalog-db orders-db catalog-migrate orders-migrate catalog orders client. Fix the first failed dependency. Do not use down -v. If a migration already completed, check its exit code before assuming it needs rerunning.')

demo(46, 'Show the browser’s actual origin and request path.', 'Full Compose stack healthy on http://127.0.0.1:3000.', [
    step('Open developer tools', 'Open the live app tab. Open the browser’s developer tools, choose Network, select Fetch/XHR if available, and clear earlier requests. Click Refresh products.'),
    step('Read the selected request', 'Select the products request and point to Request URL, status, and response body. Then click Buy one and inspect the Orders POST payload and idempotency header.'),
    step('Show the proxy destination separately', 'In D display only the two upstream variables from Client.', 'docker compose exec -T client python -c \'import os; print(os.environ["CATALOG_URL"]); print(os.environ["ORDERS_URL"])\'', 'Browser URL begins http://127.0.0.1:3000/api/. Client’s upstreams are http://catalog:8000 and http://orders:8000.')],
     'Say: “The network panel shows what the browser sends, not every internal hop. The client’s environment provides the next hop. This keeps browser access same-origin while letting the server use internal service discovery.”',
     'If you accidentally inspect the presentation tab, switch to localhost:3000. The deck’s embedded screenshots are not live network requests. If an old response is confusing, clear the Network log and trigger one new action.')

TRACE = '''TRACE_KEY="trace-$(python3 -c 'import uuid; print(uuid.uuid4().hex)')"
curl -sS -i http://127.0.0.1:3000/api/orders/orders \\
  -H 'Content-Type: application/json' \\
  -H 'X-Request-ID: workshop-demo' \\
  -H "Idempotency-Key: $TRACE_KEY" \\
  -d '{"product_id":1,"quantity":1}'
docker compose logs --since 2m catalog orders | grep workshop-demo'''

demo(47, 'Follow one new order across the service boundary.', 'Full Compose healthy. D used for request and logs.', [
    step('Create a traceable fresh request', 'Generate a new idempotency key so this is a new order and actually calls Catalog. The request ID is a separate tracing label.', TRACE, 'HTTP 201. Orders logs POST /orders and Catalog logs GET /products/1 with workshop-demo.'),
    step('Show where the row lives', 'Read the most recent Orders rows from its own DB.', "docker compose exec -T orders-db psql -U orders_app -d orders -c 'SELECT id, product_id, quantity, unit_price_cents FROM orders ORDER BY id DESC LIMIT 3;'", 'A row contains the unit price read from Catalog. There is no SQL connection to Catalog DB from Orders.')],
     'Say: “The request ID ties log entries together, while the idempotency key identifies one intended write. Reusing a successful key can skip the Catalog lookup, which is why a new key matters for this particular trace.”',
     'If you only see Orders, confirm the key was fresh and that you selected a new-order request. The client proxy forwards the ID but does not emit the same structured JSON middleware logs as the two APIs.')

demo(48, 'Inspect actual process, filesystem, network, and authority boundaries.', 'Full Compose healthy. These probes are bounded and do not change application configuration.', [
    step('Inspect identity and policy', 'Run in D and explain each field before showing the filesystem probes.', "docker compose exec -T catalog id\ndocker inspect \"$(docker compose ps -q catalog)\" --format 'User={{.Config.User}} Readonly={{.HostConfig.ReadonlyRootfs}} CapDrop={{json .HostConfig.CapDrop}} SecurityOpt={{json .HostConfig.SecurityOpt}}'", 'UID/GID 10001, read-only root, ALL capabilities dropped, no-new-privileges configured.'),
    step('Compare writable and read-only paths', 'The /tmp file is disposable. The second command deliberately returns a nonzero status.', "docker compose exec -T catalog sh -c 'printf demo > /tmp/presenter-demo; cat /tmp/presenter-demo; rm /tmp/presenter-demo'\ndocker compose exec -T catalog sh -c 'touch /app/presenter-demo'", '/tmp succeeds; /app write fails. Interpret this together with read-only configuration and identity, rather than attributing every permission error to one mechanism.'),
    step('Read namespace and process evidence', 'This reads only the current container’s /proc metadata.', '''docker compose exec -T catalog sh -c 'for ns in /proc/self/ns/*; do printf "%s " "$ns"; readlink "$ns"; done; cat /proc/1/comm; grep -E "^(CapEff|NoNewPrivs|Seccomp):" /proc/self/status' ''', 'Namespace identifiers, the init process at PID 1, zero effective capabilities, and NoNewPrivs 1. Seccomp depends on the active engine profile; inspect rather than assuming a universal value.'),
    step('Test owned and unowned database names', 'Run the two probes from the same Catalog container. The script catches failures and closes successful sockets.', '''docker compose exec -T catalog python - <<'PY'
import socket
for host in ('catalog-db', 'orders-db'):
    try:
        with socket.create_connection((host, 5432), timeout=2):
            print(host, 'TCP reachable')
    except OSError as exc:
        print(host, type(exc).__name__, str(exc))
PY
docker inspect "$(docker compose ps -q catalog)" --format '{{json .NetworkSettings.Networks}}' ''', 'Catalog DB is reachable. Orders DB normally fails name resolution from Catalog because no network is shared. Membership output shows why.')],
     'Say: “These are observable pieces of isolation. A failed name lookup is evidence about service discovery, not a complete adversarial network test. The APIs intentionally remain reachable on app. UID 10001 is a process identity, not proof that user namespace remapping or rootless Docker is enabled.”',
     'Expected write failure should not abort the workshop. If /app is writable, inspect for a dev bind mount or different config. If orders-db resolves, inspect actual attachments and overrides before claiming the intended network separation. Do not mount the Docker socket to perform these checks.')

demo(49, 'Read resource limits separately from observed resource usage.', 'Full Compose stack healthy.', [
    step('Inspect configured limits', 'Run in D. Translate memory bytes and NanoCpus into the configured values.', "docker inspect \"$(docker compose ps -q catalog)\" --format 'Memory={{.HostConfig.Memory}} NanoCpus={{.HostConfig.NanoCpus}} PidsLimit={{.HostConfig.PidsLimit}}'\ndocker compose stats --no-stream", 'Catalog: 268435456 bytes, 500000000 NanoCpus, PID limit 100. Live usage varies with host and traffic.'),
    step('Optional Linux cgroup v2 evidence', 'Read the files if this engine exposes cgroup v2. Missing v2 files means the environment needs a different inspection path, not that no limits exist.', '''docker compose exec -T catalog sh -c 'if [ -f /sys/fs/cgroup/cgroup.controllers ]; then cat /sys/fs/cgroup/memory.max; cat /sys/fs/cgroup/cpu.max; cat /sys/fs/cgroup/pids.max; else echo "cgroup v2 files unavailable; use Engine inspection above"; fi' ''', 'Memory and PID maxima match configuration; CPU quota/period represents 0.5 CPU when enforced by this environment.')],
     'Say: “A CPU limit caps scheduling time; it does not reserve a dedicated core. Memory usage below a limit tells us little about peak demand. PID limits count tasks, which can include threads. We have teaching budgets, not load-tested production sizing.”',
     'If the engine reports unsupported constraints, describe that limitation and use the configuration output as intent only. Do not intentionally exhaust the user’s host to demonstrate OOM during this workshop.')

demo(50, 'Establish a healthy starting point for failure experiments.', 'Full Compose and the original saved order available.', [
    step('Check the system before breaking it', 'Run in D and inspect service status.', 'docker compose ps\npython3 scripts/smoke.py', 'All five long-running services run; APIs and DBs healthy; smoke passes.'),
    step('Confirm continuity evidence', 'Compare the original order once more before the drills.', REPLAY, 'Original order preserved.'),
    step('State the restoration rule', 'Tell the audience you will stop one dependency at a time, observe specific surviving/failing paths, and restore it before the next drill. Keep all data volumes intact.')],
     'Say: “A failure experiment has a starting state, an intervention, an observation, and a recovery check. If the system is already unhealthy, we cannot attribute the result to our intervention.”',
     'Resolve existing errors before stopping anything. If evidence files are missing, explicitly create a new checkpoint and state that it proves continuity only from this point, not from the original native phase.')

demo(51, 'Distinguish tracing labels from retry identity.', 'Healthy full Compose.', [
    step('Generate and inspect one request', 'Run the fresh-key trace so both service log entries are expected.', TRACE, 'Matching workshop-demo entries in Catalog and Orders for the new purchase.'),
    step('Explain what the logs omit', 'Read timestamps, service, method, path, status, and request_id. Explain that these logs are not a distributed tracing backend and do not show a complete timing waterfall.')],
     'Say: “The request ID helps us correlate one attempt. The idempotency key helps the server recognize an intended write across attempts. They have different lifetimes and purposes. We use a fixed request label here to find the demo easily and a unique write key to avoid accidental replay.”',
     'If the filter returns older demos, narrow --since or use a new valid request ID and match it consistently. Do not log actual credentials or personal request payloads to make tracing easier.')

demo(52, 'Show that losing Catalog affects new orders but not every Orders path.', 'Healthy full Compose; saved original key already committed to Orders.', [
    step('Stop only Catalog', 'Run in D. Leave Orders and both databases running.', 'docker compose stop catalog', 'Catalog stops; other service containers stay up.'),
    step('Compare a read, a new write, and a product read', 'Use a new failure key to force a price lookup. curl intentionally prints non-2xx responses without treating them as an unexpected script failure.', '''curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:3000/api/orders/orders
FAILURE_KEY="outage-$(python3 -c 'import uuid; print(uuid.uuid4().hex)')"
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:3000/api/orders/orders -H 'Content-Type: application/json' -H "Idempotency-Key: $FAILURE_KEY" -d '{"product_id":1,"quantity":1}'
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:3000/api/catalog/products''', 'Orders list 200. Fresh order 503 because price lookup fails. Products 503 because its service is stopped.'),
    step('Replay an already accepted order', 'Run the saved-key check while Catalog is still stopped.', REPLAY, 'Original order preserved: replay succeeds using Orders DB without calling Catalog.'),
    step('Restore and recheck', 'Start Catalog, then wait for readiness with the bounded check below. Run smoke only after ready.', '''docker compose start catalog
python3 - <<'PY'
import time, urllib.request
for attempt in range(30):
    try:
        with urllib.request.urlopen('http://127.0.0.1:3000/api/catalog/health/ready', timeout=4) as r:
            print('Catalog ready:', r.status)
        break
    except OSError:
        time.sleep(1)
else:
    raise SystemExit('Catalog did not recover; inspect logs')
PY
python3 scripts/smoke.py''', 'Catalog ready and smoke PASS.')],
     'Say: “A new write needs a price, so it fails. A previously accepted key can return its stored row before contacting Catalog. This is why we predict failure by the operation’s dependency path rather than declaring the whole system simply up or down.”',
     'If you interrupt the drill, run docker compose start catalog before leaving. If recovery stalls, inspect docker compose logs --tail 60 catalog and its DB. Do not rebuild or delete data as a first response to an intentionally stopped process.')

demo(53, 'Show a database outage with a live API process and partial application availability.', 'Catalog recovered from slide 52; full stack healthy again.', [
    step('Stop only Orders DB', 'Run in D and immediately inspect the contrasting paths.', '''docker compose stop orders-db
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:3000/api/catalog/products
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:3000/api/orders/health/live
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:3000/api/orders/health/ready
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:3000/api/catalog/products/1/activity
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:3000/api/orders/orders -H 'Content-Type: application/json' -H 'Idempotency-Key: orders-db-outage-demo' -d '{"product_id":1,"quantity":1}' ''', 'Products 200, Orders live 200, Orders ready 503, activity 503, write 503. The database failure also prevents old-key replay.'),
    step('Observe health over time', 'Explain that Docker health status can lag individual HTTP failures because it waits through configured probes/retries. Inspect immediately and later rather than promising an instant unhealthy label.', 'docker compose ps\ndocker compose logs --tail 20 orders', 'Orders process remains running even when its DB-dependent paths fail.'),
    step('Restart the DB and wait for the API', 'Run the bounded probe, then smoke.', '''docker compose start orders-db
python3 - <<'PY'
import time, urllib.request
for attempt in range(30):
    try:
        with urllib.request.urlopen('http://127.0.0.1:3000/api/orders/health/ready', timeout=4) as r:
            print('Orders ready:', r.status)
        break
    except OSError:
        time.sleep(1)
else:
    raise SystemExit('Orders did not recover; inspect database and API logs')
PY
python3 scripts/smoke.py''', 'Orders ready and smoke PASS without creating an empty replacement volume.')],
     'Say: “Liveness observes a process, while readiness observes a narrower serving prerequisite. Catalog’s own products survive because its data owner is independent. Activity fails because it crosses into Orders. The application opens database connections per operation, so later requests can recover when the database returns.”',
     'Always start orders-db again before continuing. If recovery fails, inspect orders-db and orders logs. Do not infer an automatic retry: the original failed request is not resubmitted by Docker.')

demo(54, 'Demonstrate idempotency with exact response codes and stored-row evidence.', 'Both dependencies recovered. Original saved key available.', [
    step('Replay the original', 'Run the full field comparison.', REPLAY, 'The same accepted record returns.'),
    step('Conflict on the same key', 'Load the saved key and change quantity to 2. This must not replace the old row.', '''PRESENTER_KEY=$(cat .state/presenter-key.txt)
curl -sS -i http://127.0.0.1:3000/api/orders/orders -H 'Content-Type: application/json' -H "Idempotency-Key: $PRESENTER_KEY" -d '{"product_id":1,"quantity":2}'
python3 scripts/smoke.py''', 'Conflict request returns HTTP 409. Smoke independently reports successful new order, replay, conflict rejection, and reverse call.'),
    step('Connect the UI retry', 'Explain that the page retains its pending key while it stays open. A page reload discards that in-memory key; do not describe browser retry persistence as durable.')],
     'Say: “This uniqueness constraint protects one order row per key in this database. It does not provide exactly-once delivery or a distributed transaction. A payment integration would require its own retry and reconciliation design.”',
     'If the conflict returns 201, check that you loaded the original key and did not generate a new one. If it returns 503, restore dependencies before evaluating idempotency.')

demo(55, 'Replace an API container and prove old business data survived.', 'Full Compose healthy; original native evidence retained.', [
    step('Record and replace the Orders container', 'In D record its ID, recreate only Orders, and wait for readiness.', '''ORDERS_BEFORE=$(docker compose ps -q orders)
docker compose up -d --no-deps --force-recreate --wait orders
ORDERS_AFTER=$(docker compose ps -q orders)
printf 'Before: %s\nAfter:  %s\n' "$ORDERS_BEFORE" "$ORDERS_AFTER"
test "$ORDERS_BEFORE" != "$ORDERS_AFTER"''', 'The container IDs differ. Orders DB and its named volume were not replaced.'),
    step('Compare the known business record', 'Run the full original-row comparison and then smoke.', REPLAY + '\npython3 scripts/smoke.py', 'Original order preserved and smoke PASS.'),
    step('Optional: replace the database container too', 'Only on a rehearsed lab stack, recreate Orders DB while retaining its named volume, wait, then repeat the saved-key comparison. Explain the brief outage first.', 'docker compose up -d --no-deps --force-recreate --wait orders-db', 'Database becomes healthy with existing state. This tests volume reuse across database container replacement, not host-loss recovery.')],
     'Say: “Replacing the API proves that business data does not live in that disposable application container. Replacing the database container while retaining its volume demonstrates the separate storage lifecycle. Neither test proves that the disk or host can be lost safely.”',
     'If the ID did not change, check that the command completed against the intended project. If replay differs, stop the drill and inspect data ownership and volume mounts. Never create a new baseline to conceal lost state.')

demo(56, 'Produce a logical backup, restore it, and inspect the restored original row.', 'Healthy Orders DB. Pause audience writes during count comparisons. This drill restores to a new database in the same instance.', [
    step('Create the backup', 'In D run the helper and copy its printed archive path.', 'sh scripts/backup-orders.sh', 'Orders backup: /…/backups/orders.<suffix>/orders.dump.'),
    step('Restore the selected archive', 'Replace the path with the exact output above. The script creates a unique target database and retains it.', 'ORDERS_BACKUP="/absolute/path/printed/by/backup-orders.sh/orders.dump"\ntest -s "$ORDERS_BACKUP"\nsh scripts/verify-restore.sh "$ORDERS_BACKUP"', 'A row count and total_cents appear, followed by Restored database retained for inspection: restore_<...>.'),
    step('Inspect the restored record', 'Set RESTORED_DB to the actual printed name, then find the original saved key in the restored database. The psql variable handles quoting.', '''RESTORED_DB="replace_with_printed_restore_database_name"
PRESENTER_KEY=$(cat .state/presenter-key.txt)
docker compose exec -T orders-db psql -v ON_ERROR_STOP=1 -v key="$PRESENTER_KEY" -U pilot_admin -d "$RESTORED_DB" <<'SQL'
SELECT id, idempotency_key, product_id, quantity, unit_price_cents, created_at
FROM orders WHERE idempotency_key = :'key';
SQL
python3 -m json.tool .state/presenter-order.json''', 'The restored row matches the original JSON fields. Timestamp formatting can differ between SQL display and JSON.'),
    step('State what the drill proves', 'Keep the restored database for inspection. Explain that the helper restores without original object ownership and does not redirect the application to it.')],
     'Say: “A nonempty backup file is only the beginning. We have shown that the archive restores into a fresh database and contains our known order. Independent-host restoration, application permissions, completeness, and measured recovery time remain additional production tests.”',
     'If restore fails, retain the archive and the error. The production orders database is not the target. Do not point the app at the drill database or drop the production database. A partial drill target may remain and should be inspected separately.')

demo(57, 'Demonstrate the development source mount and return to image-based execution.', 'Full Compose healthy. Use D. This exercise temporarily edits one source file and restores its exact pre-demo bytes.', [
    step('Start the development override', 'Only Catalog gets the source bind mount and one reload-enabled Gunicorn worker.', 'docker compose -f compose.yaml -f compose.dev.yaml up -d --no-deps --wait catalog\ncat compose.dev.yaml', 'Catalog has a read-only /app/services bind mount; the host source is still editable.'),
    step('Save and change one response', 'The script refuses to overwrite an earlier unfinished backup. It adds a harmless field to the activity response. It preserves any existing source edits by backing up the exact current file.', '''python3 - <<'PY'
from pathlib import Path
source = Path('services/catalog/app.py')
backup = Path('.state/presenter-catalog-before.py')
backup.parent.mkdir(exist_ok=True)
if backup.exists():
    raise SystemExit('Existing presenter backup: restore or inspect it before repeating')
original = source.read_bytes()
text = original.decode()
old = 'return jsonify(upstream('
new = 'return jsonify(presenter_demo="live reload", **upstream('
if text.count(old) != 1:
    raise SystemExit('Expected activity handler changed; inspect source before editing')
backup.write_bytes(original)
source.write_text(text.replace(old, new))
PY''', 'Only the local Catalog source changes. The image has not been rebuilt.'),
    step('Observe the reload', 'Give Gunicorn a few seconds to detect the edit, then request activity and inspect logs.', 'curl --fail-with-body -sS http://127.0.0.1:3000/api/catalog/products/1/activity\ndocker compose logs --tail 20 catalog', 'The response includes presenter_demo: live reload and the worker reload is visible. Retry the curl after a few seconds if the old worker served the first request.'),
    step('Restore exact source and base config', 'Run even if the live edit demonstration failed. Restore bytes from the backup, rebuild Catalog, and check the base mounts.', '''python3 - <<'PY'
from pathlib import Path
source = Path('services/catalog/app.py')
backup = Path('.state/presenter-catalog-before.py')
if not backup.exists():
    raise SystemExit('Backup missing; inspect source before continuing')
source.write_bytes(backup.read_bytes())
backup.unlink()
PY
docker compose up -d --no-deps --build --wait catalog
docker inspect "$(docker compose ps -q catalog)" --format '{{json .Mounts}}'
python3 scripts/smoke.py''', 'No /app/services bind mount remains. Smoke passes and the extra response field is gone.')],
     'Say: “The read-only flag applies to the container’s view of the bind mount, not to host editing. Development reload trades a stable artifact for a convenient edit loop. Returning to base Compose removes that source mount and runs the files baked into the rebuilt image.”',
     'If interrupted after the edit, use the restore block before continuing. Do not git checkout or git restore the file: that could discard preexisting edits. If reload does not occur, inspect the active mount and command before repeatedly modifying source.')

demo(58, 'Explain the final image recipe and distinguish build policy from runtime policy.', 'Base Compose restored after slide 57.', [
    step('Compare build recipes', 'In D read both recipes and explain each final instruction.', 'cat Dockerfile.basic\ncat Dockerfile', 'The final image copies a dependency virtual environment between compatible Python base stages, copies source, sets USER 10001, and uses exec-form CMD.'),
    step('Inspect the actual running artifact', 'Use the container’s image ID rather than assuming a tag has not changed.', "docker inspect \"$(docker compose ps -q catalog)\" --format 'ImageID={{.Image}} User={{.Config.User}} Command={{json .Config.Cmd}}'\ndocker image inspect workshop-store:local --format 'ID={{.Id}} RepoDigests={{json .RepoDigests}}'", 'The local build may have no RepoDigests. Its local image ID is not the same concept as a registry manifest digest.'),
    step('Map the release extension', 'Explain build once, test, scan, publish to the intended registry, resolve a digest, and promote that artifact. Registry login, a registry name, and signing policy are organization-specific and are not performed in this local workshop.')],
     'Say: “The Dockerfile supplies files, user defaults, and a process default. Compose supplies mounts, networks, limits, and environment. The two stages improve dependency organization; we have not measured a size reduction and do not claim one. A pinned production release also needs transitive dependencies, platform choices, and verified provenance.”',
     'If PILOT_IMAGE was intentionally overridden, inspect the actual image ID reported by the running container instead of workshop-store:local. Do not run a registry push with a guessed account or tag.')

demo(59, 'Identify the concrete gap between this local pilot and a deployed service.', 'Discussion exercise; no production infrastructure is created.', [
    step('Review the limits in source', 'Show the README scope section, runtime settings, and the absence of an authentication layer.', 'cat README.md', 'Known limitations include dummy credentials, no authentication/payment/stock guarantees, initial schema bootstrap, and single-host storage.'),
    step('Assign the next acceptance criteria', 'Ask the room to choose two changes for its actual environment: secret rotation and least-privilege roles, versioned schema migration, independent backup recovery, authenticated ingress, capacity tests, or independently released service images. For each, require a testable outcome and an owner.')],
     'Say: “Container packaging is one part of deployment. Production requirements depend on the data and service contract. For example, backup readiness means restoring independently and measuring recovery, while secret readiness means delivery, scope, and rotation rather than merely moving a password into another file.”',
     'Do not apply production policies to this local demo by guesswork. Record the environment-specific decisions as follow-up work. Explain clearly which guarantees are absent today.')

demo(60, 'Finish with a verified final state, retained data, and a repeatable restart path.', 'Final base Compose healthy; all failure experiments restored; optional source edit undone.', [
    step('Run the closing checks', 'In D run smoke and the saved-row comparison one last time.', 'python3 scripts/smoke.py\ndocker compose ps -a', 'PASS; five long-running containers and successful migration jobs.'),
    step('Confirm continuity from the beginning', 'Use the original baseline files.', REPLAY, 'Original order preserved through the journey.'),
    step('Stop the lab without deleting data', 'When the audience is finished, stop only this Compose project and any retained native clusters.', 'docker compose down\nsh scripts/native-db.sh stop\ndocker volume ls --filter label=com.docker.compose.project=workshop-store', 'Containers and networks are removed. Named volumes, native .state data, exports, and backups remain.'),
    step('Show how to resume later', 'This is the next-session command. Run it only if you want the lab active again after cleanup.', 'docker compose up -d --wait\npython3 scripts/smoke.py', 'The same retained data becomes available again without a fresh migration from native.')],
     'Say: “Explain the final application by following a request, naming its caller context, and locating its durable state. Then explain what can fail independently and how you would prove recovery. Those explanations matter more than memorizing one launch command.”',
     'Do not add -v to cleanup unless deliberately deleting this project’s database volumes after reviewing backups. Leave the lab stopped or running according to the session plan and tell participants which state they have.')

assert set(DEMOS) == set(range(1, 61)), 'Every slide needs a presenter procedure'
