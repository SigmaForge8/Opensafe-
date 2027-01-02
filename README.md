# OpenSafe

**A Linux-based sandbox for safer document viewing**

OpenSafe is an educational cybersecurity project designed to open documents inside a restricted Linux environment. Its goal is to reduce the risks associated with handling potentially unsafe documents.

The project uses Python, Bubblewrap, and Linux namespaces to provide restricted document access.

> **Project status:** Early development. Basic document validation, Bubblewrap isolation, command-line TXT viewing, per-process resource limits, execution timeouts, and aggregate resource enforcement using systemd and Linux cgroups have been implemented and tested. PDF viewing and graphical application support remain under development. Ubuntu's existing enforced Bubblewrap AppArmor profiles have been investigated and verified; a dedicated OpenSafe profile has not been implemented.

---

## 1. Project Objectives

OpenSafe aims to:

- Open documents inside an isolated Linux environment.
- Restrict access to the host filesystem.
- Separate sandbox processes from host processes.
- Create a separate network namespace.
- Mount the selected document as read-only.
- Provide temporary storage inside the sandbox.
- Run document-reading applications with reduced privileges.
- Improve document-handling security through Linux isolation.

The initial version uses a command-line interface. Graphical document viewing may be considered later.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Ubuntu Linux | Development environment |
| Python | Application and sandbox launcher |
| Bubblewrap | Linux sandbox creation |
| Linux Namespaces | User, process, and network isolation |
| AppArmor | Host-level application security enforcement |
| pytest | Automated testing |
| Git and GitHub | Version control and collaboration |

## 3. Development Environment

| Component | Details |
|---|---|
| Operating system | Ubuntu 26.04.1 |
| Kernel | Linux 7.0.0-43-generic |
| Python | 3.14.4 |
| Bubblewrap | 0.11.1-1ubuntu0.3 |
| AppArmor | 5.0.2 |
| pytest | 9.2.0 |

Versions represent the development environment used during implementation and testing.

## 4. Project Structure

```text
OpenSafe/
├── .gitignore
├── README.md
├── pyproject.toml
├── requirements-dev.txt
│
├── src/
│   └── opensafe/
│       ├── __init__.py
│       ├── main.py
│       ├── validator.py
│       └── sandbox.py
│
├── tests/
│   ├── test_main.py
│   ├── test_validator.py
│   └── test_sandbox.py
│
└── └── test-files/
    ├── sample.txt
    └── sandbox-test/
        └── document.txt
  ```
### Module responsibilities

| File | Responsibility |
|---|---|
| `main.py` | Command-line interface and application workflow |
| `validator.py` | Document path, format, readability, and size validation |
| `sandbox.py` | Builds and executes Bubblewrap sandbox commands |
| `test_main.py` | CLI automated tests |
| `test_validator.py` | Document validation tests |
| `test_sandbox.py` | Sandbox command and execution tests |

## 5. Installation

### 5.1 Install system dependencies

On Ubuntu:

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip bubblewrap
```

### 5.2 Clone the repository

```bash
git clone https://github.com/SigmaForge8/Opensafe-.git
cd Opensafe-
```

### 5.3 Create a Python virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 5.4 Install the project

```bash
python -m pip install -e .
```

### 5.5 Install development dependencies

```bash
python -m pip install -r requirements-dev.txt
```

## 6. Document Validation

OpenSafe currently accepts the following document extensions:

| Extension | Status |
|---|---|
| PDF | Basic validation supported; sandbox viewing not implemented |
| TXT | Validation and sandbox viewing implemented |

The validator opens the selected document and checks its properties through the same file descriptor. This helps ensure that the sandbox uses the originally validated file, even if its pathname is subsequently replaced.

The validation module performs these checks:

1. A document path must be provided.
2. The selected document must exist.
3. The selected path must point to a regular file.
4. The extension must be PDF or TXT.
5. The current user must have read access.
6. The document must not exceed 50 MiB.

**Important:** These checks validate the path and basic file properties. They do not inspect document contents, detect malware, or guarantee that a document is safe.

## 7. Bubblewrap Sandbox

OpenSafe uses Bubblewrap to create a restricted Linux environment.

The current sandbox configuration includes:

| Feature | Implementation |
|---|---|
| User namespace | `--unshare-user` |
| PID namespace | `--unshare-pid` |
| Network namespace | `--unshare-net` |
| Read-only system directories | `--ro-bind` |
| Read-only document snapshot | `--ro-bind` |
| Temporary storage | `--tmpfs /tmp` |
| Process termination handling | `--die-with-parent` |
| Separate terminal session | `--new-session` |
| Sandbox working directory | `/` |

### 7.1 Filesystem restrictions

The current implementation:

- Exposes `/usr`, `/lib`, and `/lib64` as read-only.
- Exposes the dynamic linker cache and SSL certificates as read-only.
- Does not mount the host home directory.
- Creates a private snapshot of the validated document and mounts it at `/document.txt` as read-only.
- Creates temporary writable storage at `/tmp`.

The sandbox therefore has a restricted filesystem view rather than unrestricted access to the host filesystem.

### 7.2 Namespace isolation

Bubblewrap creates separate user, process, and network namespaces.

The network namespace is enabled through `--unshare-net`.

Network isolation was manually verified by comparing host and sandbox connectivity. The host successfully connected to `1.1.1.1:443`, while the sandbox returned `101 (ENETUNREACH)`.

Additional connection attempts to the default gateway and both host interface addresses also returned `ENETUNREACH` inside the sandbox. The corresponding host attempts returned `ECONNREFUSED`, indicating that no service was accepting connections on those tested ports.

These results verify isolation for the tested IPv4 TCP destinations. They do not constitute exhaustive testing of every network protocol or possible network path.

### 7.3 Resource limits and execution control

OpenSafe applies both per-process resource limits and aggregate limits to the systemd scope containing the sandbox and its child processes.

**Per-process limits** are applied by the Python resource-limit launcher:

| Resource | Default | Enforcement |
|---|---:|---|
| CPU time | 10 seconds (soft), 11 seconds (hard) | `RLIMIT_CPU` |
| Virtual address space | 512 MiB | `RLIMIT_AS` |
| Execution timeout | 60 seconds | Python subprocess timeout and scope cleanup |

**Aggregate scope limits** are applied through a systemd user scope backed by Linux cgroups:

| Resource | Default | systemd property |
|---|---:|---|
| CPU quota | 50% of one CPU | `CPUQuota=50%` |
| Memory | 512 MiB | `MemoryMax=512M` |
| Swap | 0 bytes | `MemorySwapMax=0` |
| Processes and threads | 32 tasks | `TasksMax=32` |

These are initial configurable defaults, not universal optimal values. CPU quotas can throttle document processing, and memory or task limits may need adjustment for more demanding readers.

Aggregate enforcement requires a working systemd user manager and compatible Linux cgroup support. The implementation has been tested in the development VM. It should not be assumed to work on every Linux distribution or execution environment.

Timeout cleanup attempts to stop the complete systemd scope, including child processes, and verifies that the scope is no longer active. If termination cannot be confirmed, it attempts forced cleanup. Live timeout and parent-child execution tests in the development VM confirmed that the OpenSafe systemd scope was no longer present after cleanup.

### 7.4 Document snapshot and file consistency

OpenSafe uses the file descriptor obtained during document validation. Instead of resolving the original pathname again, the application copies the opened document into a private temporary snapshot.

The snapshot is created with restrictive permissions and mounted read-only inside Bubblewrap at `/document.txt`.

The snapshot process checks file metadata before and after copying and verifies the number of bytes copied. Detected changes during snapshot creation are rejected. This helps protect against pathname replacement after validation, but does not guarantee protection against every possible concurrent-write scenario.

The temporary snapshot is cleaned up after sandbox execution finishes.


### 7.5 Privilege handling

OpenSafe is designed to run as an ordinary user rather than requiring the application to run as host root.

AppArmor remains enabled in the development environment. A dedicated OpenSafe AppArmor profile has not yet been implemented.

## 8. Running OpenSafe

### 8.1 Display application version

```bash
opensafe --version
```

### 8.2 Display help

```bash
opensafe
```

### 8.3 Open a TXT document inside the sandbox

```bash
opensafe test-files/sample.txt
```

The current TXT workflow:

1. Validates the selected document.
2. Resolves its absolute path.
3. Builds the Bubblewrap command.
4. Mounts the document read-only inside the sandbox.
5. Executes `/bin/cat` inside the sandbox.
6. Displays the document contents.
7. Returns the process exit status.

### 8.4 Validate a PDF document

```bash
opensafe document.pdf
```

PDF files currently pass basic validation, but PDF sandbox viewing has not yet been implemented.

### 8.5 Test an invalid document

```bash
opensafe missing.pdf
```

OpenSafe reports an error if the document does not exist.

### 8.6 Test unsupported formats

```bash
opensafe document.docx
```

Unsupported extensions are rejected.

## 9. Automated Testing

Run the complete test suite:

```bash
python -m pytest -v
```

The tests cover:

- Application version and command-line parser.
- Help and version output.
- Valid TXT document handling.
- Sandbox invocation from the CLI.
- Missing document rejection.
- Unsupported document rejection.
- Empty path rejection.
- Directory rejection.
- File-size restrictions.
- PDF and TXT extension handling.
- Uppercase extensions.
- Invalid path input.
- Read-only document mount configuration.
- User, PID, and network namespace options.
- Missing document handling in the sandbox launcher.
- Empty program rejection.
- Subprocess execution configuration.

**Latest verified result: 69 tests passed.**

The automated tests include mocked subprocess tests. Actual Bubblewrap execution has also been tested separately in the development VM.

## 10. Manual Sandbox Verification

The following tests were performed during development.

### 10.1 Document read test

The selected document was successfully read from inside the sandbox.

### 10.2 Home directory access test

The sandbox could not access the host home directory in the tested configuration.

### 10.3 Read-only document test

An attempt to modify the mounted document returned:

```text
Read-only file system
```

The original document remained unchanged.

### 10.4 Temporary storage test

The sandbox successfully created and read a temporary file inside `/tmp`.

### 10.5 Python launcher test

The Python sandbox module successfully launched Bubblewrap and read the selected document.

### 10.6 CLI integration test

The following command was successfully executed:

```bash
opensafe test-files/sandbox-test/document.txt
```

The application validated the file, launched Bubblewrap, and displayed its contents.

### 10.7 Missing Bubblewrap test

When Bubblewrap was simulated as unavailable, OpenSafe displayed an error and returned exit status `1` without an unhandled exception.

These tests establish basic functionality. They do not constitute a complete security assessment.

## 11. Development Status

| Component | Status |
|---|---|
| Linux environment inspection | Completed |
| Bubblewrap investigation | Completed |
| Initial namespace experiments | Passed |
| Python package foundation | Completed |
| CLI help and version commands | Completed |
| Document validation module | Completed |
| CLI validation integration | Completed |
| Python sandbox launcher | Implemented and tested |
| Read-only document access | Tested |
| Validated file-descriptor handling | Implemented and tested |
| Private document snapshot | Implemented and tested |
| Temporary storage | Tested |
| User/PID/network namespace creation | Tested |
| TXT sandbox CLI integration | Implemented and tested |
| Automated test suite | 69 tests passed |
| PDF sandbox viewing | Pending |
| Graphical document viewer | Pending |
| Per-process and aggregate resource limits | Implemented and tested |
| Ubuntu Bubblewrap AppArmor confinement | Verified (existing system profiles) |
| Further security testing | Pending |

## 12. Planned Application Workflow

The intended application workflow is:

1. User selects a document.
2. OpenSafe validates the selected file.
3. The sandbox launcher creates an isolated environment.
4. The selected document is exposed as read-only.
5. A document reader executes inside the sandbox.
6. The document contents are displayed.
7. The sandbox process terminates.
8. Temporary resources are cleaned up.

The TXT command-line workflow implements the basic lifecycle using /bin/cat, including sandbox execution, process termination, and exit-status handling. More advanced reader and cleanup behavior remains under development.

## 13. Security Considerations and Limitations

OpenSafe is an educational project and is not production-ready.

Current limitations include:

- The TXT reader is terminal-based.
- PDF viewing is not implemented.
- The sandbox still exposes broad read-only system directories.
- Per-process CPU and virtual address-space limits, an execution timeout, and aggregate systemd/cgroup CPU, memory, swap, and task limits have been implemented and tested. The configured defaults require further tuning against real document workloads.
- Network isolation has passed manual IPv4 TCP connectivity tests, but broader network security testing remains necessary.
- Ubuntu's existing `bwrap` and stacked `unpriv_bwrap` AppArmor profiles were verified in enforce mode. The document-viewing process was confirmed to run under `bwrap//&unpriv_bwrap`. A dedicated OpenSafe profile has not been implemented.
- Further testing is needed for filesystem races, symlinks, and sandbox escape resistance.
- No malware detection or document content inspection is performed.

A successful sandbox launch does not guarantee complete protection against vulnerabilities or sandbox escapes.

Use disposable virtual machines and harmless test documents during development.

## 14. Development Roadmap

- [x] Inspect Linux namespace support.
- [x] Investigate Bubblewrap.
- [x] Test user and PID namespaces.
- [x] Test network namespace creation.
- [x] Verify read-only filesystem behavior.
- [x] Create Python package foundation.
- [x] Implement CLI help and version commands.
- [x] Implement document validation.
- [x] Add automated validation tests.
- [x] Build the initial Bubblewrap launcher.
- [x] Test read-only document access.
- [x] Test private temporary storage.
- [x] Integrate TXT viewing into the CLI.
- [x] Add sandbox automated tests.
- [ ] Implement PDF sandbox viewing.
- [ ] Integrate a graphical document reader.
- [ ] Improve filesystem restrictions.
- [x] Verify network isolation through host-versus-sandbox connectivity tests.
- [x] Implement per-process CPU, virtual address-space, and execution-time limits.
- [x] Implement aggregate resource controls using systemd and Linux cgroups.
- [x] Investigate and verify Ubuntu's existing enforced Bubblewrap AppArmor profiles.
- [ ] Perform further security testing.
- [ ] Develop a graphical interface.

## 15. Team Contributions

This project is being developed collaboratively.

Team members contribute to assigned modules, testing, documentation, and integration. Contributions are tracked through Git commits and pull requests.

## 16. Disclaimer

OpenSafe is an educational cybersecurity project under development. It is not a production-ready security product.

Use disposable virtual machines and harmless test documents during development and testing.

---

**OpenSafe — Safer Document Viewing Through Linux Isolation**
