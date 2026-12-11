# OpenSafe

**A Linux-based sandbox for safer document viewing**

OpenSafe is an educational cybersecurity project designed to open documents inside a restricted Linux environment. Its goal is to reduce the risks associated with handling potentially unsafe documents.

The project uses Linux isolation technologies, including Bubblewrap and Linux namespaces.

> **Project status:** Early development. The Python application foundation and initial Bubblewrap isolation tests have been verified. Restricted document access and document-reader integration are not yet implemented.

---

## 1. Project Objectives

OpenSafe aims to:

- Open documents inside an isolated environment.
- Restrict access to the host filesystem.
- Separate sandbox processes from host processes.
- Isolate network access.
- Run document-reading applications with reduced privileges.
- Clean up temporary resources after use.

The initial version will use a command-line interface. A graphical interface may be considered later.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Ubuntu 26.04.1 | Development environment |
| Python | Application and launcher logic |
| Bubblewrap | Linux sandbox creation |
| Linux Namespaces | Process, user and network isolation |
| AppArmor | Application security restrictions |
| pytest | Automated testing |
| Git and GitHub | Version control and collaboration |

## 3. Development Environment

The project is currently developed inside an Ubuntu VMware virtual machine.

| Component | Details |
|---|---|
| Operating system | Ubuntu 26.04.1 |
| Kernel | Linux 7.0.0-43-generic |
| Python | 3.14.4 |
| Bubblewrap | 0.11.1-1ubuntu0.3 |
| AppArmor | 5.0.2 |
| Python testing | pytest 9.2.0 |

## 4. Current Project Structure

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
│       └── main.py
│
├── tests/
│   └── test_main.py
│
├── test-files/
│   └── sample.txt
│
├── config/
├── docs/
└── logs/
```

Some directories are reserved for future modules and documentation. Features will be added as they are implemented and tested.

## 5. Installation

### 5.1 Clone the repository

```bash
git clone https://github.com/SigmaForge8/Opensafe-.git
cd Opensafe-
```

### 5.2 Create a Python virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 5.3 Install the project

```bash
python -m pip install -e .
```

### 5.4 Install development dependencies

```bash
python -m pip install -r requirements-dev.txt
```

## 6. Running OpenSafe

Display the application version:

```bash
opensafe --version
```

Display available command-line options:

```bash
opensafe
```

The Python module can also be executed directly:

```bash
python -m opensafe.main
```

**Current limitation:** The CLI currently displays application information and help. It does not yet open documents or launch a sandbox.

## 7. Running Tests

Run the automated test suite:

```bash
python -m pytest -v
```

The initial test suite checks:

- Application version.
- Command-line parser name.
- Help output.
- Version argument.

**Latest verified result:** 4 tests passed.

## 8. Sandbox Research and Initial Tests

### 8.1 Environment Investigation

The initial setup included:

- Inspecting Linux namespace support.
- Installing the `uidmap` package.
- Inspecting AppArmor security policies.
- Installing `apparmor-utils`.
- Investigating unprivileged namespace restrictions.

Direct unprivileged UID mapping using `unshare -Ur` failed with:

```text
Operation not permitted
```

AppArmor was kept enabled. Bubblewrap was investigated as an alternative.

### 8.2 Basic Bubblewrap Test

The following command successfully launched a basic sandbox:

```bash
bwrap --ro-bind / / --unshare-user --unshare-pid true
```

Observed exit code:

```text
0
```

### 8.3 Initial Isolation Test

The following capabilities were tested with Bubblewrap:

- User namespace creation.
- PID namespace creation.
- Network namespace creation.
- Read-only root filesystem.
- UID mapping.

Observed UID mapping:

```text
1000  0  1
```

This means namespace UID 0 mapped to host UID 1000 in the tested configuration.

The root filesystem write test returned:

```text
PASS: root filesystem is read-only
```

These tests establish initial functionality only. They do not constitute a complete security assessment or prove protection against sandbox escapes.

## 9. Development Status

| Component | Status |
|---|---|
| Linux environment inspection | Completed |
| Bubblewrap investigation | Completed |
| Initial namespace tests | Passed |
| Read-only root filesystem test | Passed |
| Python package foundation | Completed |
| Editable installation | Passed |
| CLI version and help commands | Passed |
| Initial automated tests | 4 passed |
| Document validation | Pending |
| Restricted document access | Pending |
| Sandbox launcher integration | Pending |
| Document reader integration | Pending |
| Resource limits | Pending |
| Safe cleanup | Pending |
| Security testing | Pending |
| Graphical interface | Future work |

## 10. Planned Application Workflow

The intended workflow is:

1. User selects a document.
2. OpenSafe validates the selected file.
3. The launcher creates a restricted sandbox.
4. Only the required document is exposed to the sandbox.
5. A command-line document reader opens the document.
6. The sandbox terminates after the reading session.
7. Temporary resources are cleaned up.

This workflow is a design plan, not an implemented feature.

## 11. Security Considerations

OpenSafe is being developed with a security-first approach.

- Avoid running document readers as host root.
- Keep the host filesystem read-only inside the sandbox wherever possible.
- Expose only required files and runtime resources.
- Isolate network access unless explicitly required.
- Apply suitable process and resource restrictions.
- Keep AppArmor enabled.
- Test cleanup and failure handling.

No sandbox can guarantee complete protection against every vulnerability or escape technique. OpenSafe requires further security testing before it can be considered suitable for untrusted documents.

## 12. Development Roadmap

- [x] Inspect Linux namespace support.
- [x] Investigate Bubblewrap.
- [x] Test user and PID namespaces.
- [x] Test network namespace creation.
- [x] Verify read-only root filesystem.
- [x] Create Python package foundation.
- [x] Implement initial CLI help and version commands.
- [x] Add initial automated tests.
- [ ] Implement document validation.
- [ ] Implement restricted document access.
- [ ] Build the sandbox launcher.
- [ ] Integrate a command-line document reader.
- [ ] Implement safe cleanup.
- [ ] Add resource limits.
- [ ] Perform security tests.
- [ ] Develop a graphical interface.

## 13. Team Contributions

This project is being developed collaboratively.

Team members will contribute to assigned modules, testing, documentation, and integration. Contributions will be tracked through Git commits and pull requests.

## 14. Disclaimer

OpenSafe is an educational cybersecurity project under development. It is not a production-ready security product.

Use disposable virtual machines and harmless test documents during development and testing.

---

**OpenSafe — Safer Document Viewing Through Linux Isolation**
