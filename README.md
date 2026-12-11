# OpenSafe

**A Linux-based sandbox for safer document viewing**

OpenSafe is a cybersecurity project that aims to open documents inside a restricted Linux environment instead of exposing the normal host environment directly to document-handling processes.

The project uses Linux isolation technologies to reduce the potential impact of unsafe document files.

> **Project status:** Early development. The sandbox engine has passed initial isolation tests. The document launcher and complete application are not implemented yet.

---

## 1. Project Objectives

The main objectives of OpenSafe are:

- Open documents inside an isolated environment.
- Restrict access to the host filesystem.
- Separate sandbox processes from host processes.
- Isolate network access.
- Run document-reading applications with reduced privileges.
- Clean up temporary sandbox resources after use.

The first version will use a command-line document reader. A graphical interface may be considered in a later version.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Ubuntu 26.04.1 LTS | Development environment |
| Linux Namespaces | Process, user and network isolation |
| Bubblewrap (bwrap) | Sandbox creation |
| AppArmor | Linux application security restrictions |
| Python | Planned application and launcher logic |
| Bash | Initial sandbox testing and commands |
| Git and GitHub | Version control and collaboration |

## 3. Current Development Environment

Development is being performed inside an Ubuntu virtual machine.

| Component | Details |
|---|---|
| Operating system | Ubuntu 26.04.1 LTS |
| Kernel | Linux 7.0.0-43-generic |
| Bubblewrap | 0.11.1-1ubuntu0.3 |
| AppArmor | 5.0.2 |
| UID mapping utilities | uidmap installed |

## 4. Work Completed

### 4.1 Environment Setup

- Inspected the Linux environment.
- Verified that user namespaces are available.
- Installed the `uidmap` package.
- Inspected AppArmor security policies.
- Installed `apparmor-utils`.
- Confirmed that AppArmor restrictions remain enabled.

### 4.2 Bubblewrap Investigation

Initially, direct unprivileged UID mapping with `unshare -Ur` failed with:

`Operation not permitted`

Instead of disabling AppArmor, Bubblewrap was investigated as an alternative sandbox engine.

Bubblewrap was already installed on the system.

### 4.3 Initial Sandbox Test

The following command successfully launched a basic sandbox:

```bash
bwrap --ro-bind / / --unshare-user --unshare-pid true
```

Exit code:

```text
0
```

### 4.4 Isolation Test

The following features were tested:

- User namespace creation.
- PID namespace creation.
- Network namespace creation.
- Read-only root filesystem.
- UID mapping.

Observed UID mapping:

```text
1000  0  1
```

This means namespace UID 0 maps to host UID 1000 in the tested configuration.

The filesystem write test returned:

```text
PASS: root filesystem is read-only
```

**Note:** These are initial functional tests, not a complete security assessment.

## 5. Current Project Status

| Feature | Status |
|---|---|
| Linux environment inspection | Completed |
| Bubblewrap installation | Completed |
| Basic sandbox launch | Tested successfully |
| User namespace | Tested |
| PID namespace | Tested |
| Network namespace | Tested |
| Read-only root filesystem | Tested |
| Restricted document access | Pending |
| Document reader integration | Pending |
| Sandbox launcher | Pending |
| Resource limits | Pending |
| Safe cleanup | Pending |
| Security testing | Pending |
| User interface | Future work |

## 6. Planned Architecture

The intended workflow is:

1. User selects a document.
2. OpenSafe validates the selected file.
3. The launcher creates a restricted sandbox.
4. Only the required document is exposed to the sandbox.
5. A command-line document reader opens the file.
6. The sandbox terminates when the reading session ends.
7. Temporary resources are cleaned up.

## 7. Planned Project Structure

```text
OpenSafe/
│
├── README.md
├── .gitignore
├── docs/
│   ├── architecture.md
│   ├── security-model.md
│   └── testing.md
│
├── src/
│   ├── launcher/
│   ├── sandbox/
│   └── reader/
│
├── tests/
│
└── test-files/
    └── sample.txt
```

This is the proposed structure. Directories and features will be added as they are implemented.

## 8. Security Considerations

OpenSafe is being developed with a security-first approach.

- Avoid running the document reader as host root.
- Keep the host filesystem read-only inside the sandbox wherever possible.
- Expose only the required document and necessary runtime files.
- Isolate network access unless explicitly required.
- Apply appropriate process and resource restrictions.
- Avoid disabling AppArmor globally.
- Test sandbox cleanup and failure handling.

No sandbox can guarantee complete protection against every vulnerability or escape technique. OpenSafe will require further security testing before being considered suitable for untrusted documents.

## 9. Development Roadmap

- [x] Inspect Linux namespace support.
- [x] Install and investigate Bubblewrap.
- [x] Test user and PID namespaces.
- [x] Test network namespace creation.
- [x] Verify read-only root filesystem.
- [ ] Create restricted document access.
- [ ] Build the sandbox launcher.
- [ ] Integrate a command-line document reader.
- [ ] Implement safe cleanup.
- [ ] Add resource limits.
- [ ] Perform security tests.
- [ ] Develop a user interface.

## 10. Team Contributions

This project is being developed collaboratively.

Team members will contribute to their assigned modules, testing, documentation, and integration. Individual contributions will be recorded through Git commits and pull requests.

## 11. Disclaimer

OpenSafe is an educational cybersecurity project under development. It is not yet a production-ready security product.

Use disposable virtual machines and harmless test documents during development and testing.

---

**OpenSafe — Safer Document Viewing Through Linux Isolation**
