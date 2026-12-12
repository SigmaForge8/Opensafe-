# OpenSafe

**A Linux-based sandbox for safer document viewing**

OpenSafe is an educational cybersecurity project designed to open documents inside a restricted Linux environment. Its goal is to reduce the risks associated with handling potentially unsafe documents.

The project uses Linux isolation technologies, including Bubblewrap and Linux namespaces.

> **Project status:** Early development. The Python application foundation, document validation module, CLI integration, and initial Bubblewrap isolation tests have been implemented and tested. Restricted document access, sandbox launcher integration, and document-reader integration are still pending.

---

## 1. Project Objectives

OpenSafe aims to:

- Open documents inside an isolated environment.
- Restrict access to the host filesystem.
- Separate sandbox processes from host processes.
- Isolate network access.
- Run document-reading applications with reduced privileges.
- Clean up temporary resources after use.

The initial version uses a command-line interface. A graphical interface may be considered later.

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

| Component | Details |
|---|---|
| Operating system | Ubuntu 26.04.1 |
| Kernel | Linux 7.0.0-43-generic |
| Python | 3.14.4 |
| Bubblewrap | 0.11.1-1ubuntu0.3 |
| AppArmor | 5.0.2 |
| pytest | 9.2.0 |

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
│       ├── main.py
│       └── validator.py
│
├── tests/
│   ├── test_main.py
│   └── test_validator.py
│
└── test-files/
    └── sample.txt
```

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

## 6. Document Validation

OpenSafe currently supports these document extensions:

| Extension | Support |
|---|---|
| PDF | Supported |
| TXT | Supported |

The validation module performs the following basic checks:

1. A document path must be provided.
2. The selected document must exist.
3. The selected path must point to a regular file.
4. The extension must be PDF or TXT.
5. The current user must have read access.
6. The document must not exceed 50 MiB.

**Important:** These checks validate the path and basic file properties. They do not inspect document contents, detect malware, or guarantee that a document is safe.

## 7. Running OpenSafe

### 7.1 Display application version

```bash
opensafe --version
```

### 7.2 Display help

```bash
opensafe
```

### 7.3 Validate a TXT document

```bash
opensafe test-files/sample.txt
```

### 7.4 Validate a PDF document

```bash
opensafe document.pdf
```

Replace `document.pdf` with the actual path to your PDF file.

### 7.5 Test an invalid document

```bash
opensafe missing.pdf
```

OpenSafe displays an error if the document does not exist.

### Current limitation

The CLI currently validates the selected document and displays its resolved path. It does not yet open the document or launch a restricted sandbox.

## 8. Running Automated Tests

Run the complete test suite:

```bash
python -m pytest -v
```

The automated tests cover:

- Application version.
- Command-line parser.
- Help output.
- Version argument.
- Valid document selection.
- Missing document rejection.
- Unsupported extension rejection.
- Empty path rejection.
- Directory rejection.
- File-size limit.
- PDF and TXT extension handling.
- Uppercase file extensions.
- Invalid path input types.

**Latest verified result: 16 tests passed.**

## 9. Sandbox Research and Initial Tests

### 9.1 Environment Investigation

The initial setup included:

- Inspecting Linux namespace support.
- Installing the `uidmap` package.
- Inspecting AppArmor security policies.
- Investigating unprivileged namespace restrictions.

Direct unprivileged UID mapping using `unshare -Ur` failed with:

```text
Operation not permitted
```

AppArmor was kept enabled. Bubblewrap was investigated as an alternative.

### 9.2 Basic Bubblewrap Test

The following command successfully launched a basic sandbox:

```bash
bwrap --ro-bind / / --unshare-user --unshare-pid true
```

Observed exit code:

```text
0
```

### 9.3 Initial Isolation Test

The following capabilities were tested:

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

## 10. Development Status

| Component | Status |
|---|---|
| Linux environment inspection | Completed |
| Bubblewrap investigation | Completed |
| Initial namespace tests | Passed |
| Read-only root filesystem test | Passed |
| Python package foundation | Completed |
| Editable installation | Passed |
| CLI version and help commands | Passed |
| Document validation module | Implemented and tested |
| Document validation | Completed |
| CLI document validation integration | Completed |
| Automated validation tests | 16 passed |
| Restricted document access | Pending |
| Sandbox launcher integration | Pending |
| Document reader integration | Pending |

## 11. Planned Application Workflow

The intended workflow is:

1. User selects a document.
2. OpenSafe validates the selected file.
3. The launcher creates a restricted sandbox.
4. Only the required document is exposed to the sandbox.
5. A command-line document reader opens the document.
6. The sandbox terminates after the reading session.
7. Temporary resources are cleaned up.

This workflow is a design plan. Only the initial document validation and CLI integration steps are currently implemented.

## 12. Security Considerations

OpenSafe is being developed with a security-first approach.

- Avoid running document readers as host root.
- Keep the host filesystem read-only inside the sandbox wherever possible.
- Expose only required files and runtime resources.
- Isolate network access unless explicitly required.
- Apply suitable process and resource restrictions.
- Keep AppArmor enabled.
- Test cleanup and failure handling.

No sandbox can guarantee complete protection against every vulnerability or escape technique. OpenSafe requires further security testing before it can be considered suitable for untrusted documents.

## 13. Development Roadmap

- [x] Inspect Linux namespace support.
- [x] Investigate Bubblewrap.
- [x] Test user and PID namespaces.
- [x] Test network namespace creation.
- [x] Verify read-only root filesystem.
- [x] Create Python package foundation.
- [x] Implement initial CLI help and version commands.
- [x] Add initial automated tests.
- [x] Implement basic document validation.
- [x] Integrate document validation with the CLI.
- [x] Add automated validation tests.
- [ ] Implement restricted document access.
- [ ] Build the sandbox launcher.
- [ ] Integrate a command-line document reader.
- [ ] Implement safe cleanup.
- [ ] Add resource limits.
- [ ] Perform security tests.
- [ ] Develop a graphical interface.

## 14. Team Contributions

This project is being developed collaboratively.

Team members will contribute to assigned modules, testing, documentation, and integration. Contributions will be tracked through Git commits and pull requests.

## 15. Disclaimer

OpenSafe is an educational cybersecurity project under development. It is not a production-ready security product.

Use disposable virtual machines and harmless test documents during development and testing.

---

**OpenSafe — Safer Document Viewing Through Linux Isolation**
