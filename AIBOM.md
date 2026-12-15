# AI Bill of Materials (AIBOM)

| Field | Value |
|---|---|
| **Project** | supergenpass (SuperGenPass password generator) |
| **Version** | 0.1 |
| **License** | GPL-3.0-or-later |
| **Repository** | https://github.com/Merlin8000/python-supergenpass |
| **AIBOM date** | 2026-12-14 |
| **Prepared with** | OpenCode coding agent (model: Qwen4 35B A3B, provider: llamacpp) |
| **Scope** | Runtime AI components, AI-assisted development, AI-generated code provenance |
| **Machine-readable form** | `AIBOM.spdx.yaml` (SPDX 2.3 YAML) |

## 1. Summary

**This project contains no AI components at runtime.** It is a deterministic
password generator (SuperGenPass algorithm) implemented in pure Python with an
optional Qt GUI. No machine-learning models, inference libraries, AI APIs,
datasets, or agent frameworks are used when the software runs.

AI *was* used extensively during **development** of this codebase: **all 18
commits authored by Paul Dunbar were AI-assisted**, developed with the
**OpenCode** agentic coding tool using **Qwen 3.8** and **Qwen 4** language
models (Qwen family, Alibaba Group). In addition, two commits were authored
directly by an AI agent (Anthropic's Claude), and this AIBOM itself was
produced with the assistance of OpenCode.

## 2. Runtime AI components

**None.**

### 2.1 Dependency scan

| Dependency | Purpose | AI/ML? |
|---|---|---|
| Python standard library (≥ 3.9) | Core module, CLI | No |
| PySide6-Essentials (optional, `gui` extra) | Qt GUI | No |
| setuptools ≥ 77 (build) | Packaging | No |

`pyproject.toml` declares `dependencies = []`; the only optional dependency is
`PySide6-Essentials` for `supergenpass -g`. No AI/ML packages (e.g. torch,
tensorflow, transformers, langchain, openai, anthropic, scikit-learn,
onnxruntime) appear in any dependency declaration, lock file, or import
statement.

### 2.2 Source scan

A keyword scan of the entire codebase for AI-related terms
(`openai`, `anthropic`, `claude`, `gpt`, `llm`, `copilot`, `gemini`, `ollama`,
`langchain`, `huggingface`, `transformers`, `torch`, `tensorflow`, `sklearn`,
`model`, `inference`, `embedding`) returned only false positives:

- `AppUserModelID` in `supergenpass/pysideui.py` — a Windows taskbar identity API, unrelated to AI.
- "model" in the GPL license text (`COPYING`).
- "embedding" in a docstring in `supergenpass/shortcut.py`.

No network calls to AI services, no model files, no inference code, no
prompt templates exist anywhere in the project.

### 2.3 Data handling

The application processes user master passwords and domain names entirely
locally using deterministic hashing (PBKDF2/HMAC-SHA1 family per the
SuperGenPass specification). No data is sent to any external service, let
alone an AI service. No training data is collected or used.

## 3. AI-assisted development

### 3.1 AI-assisted commits (OpenCode + Qwen)

Per the maintainer's declaration, **all 18 commits authored by Paul Dunbar
were AI-assisted**, developed using the **OpenCode** agentic coding tool with
**Qwen 3.8** and **Qwen 4** language models (Qwen family, Alibaba Group).
This assistance is not recorded in git metadata; it is documented here based
on maintainer disclosure. The maintainer also committed once under the
alternate git identity `merlin8000` (commit `b4960c4`, 2026-09-12, "Modernize
packaging and launcher compatibility"); per the maintainer's declaration,
that commit is included in the AI-assisted set.

### 3.2 AI-authored commits (Claude)

Two commits in the repository history were authored directly by an AI agent:

| Commit | Date | Author | Change |
|---|---|---|---|
| `b925575` | 2026-09-20 | Claude \<noreply@anthropic.com\> | Fix generic Python icon in the PySide6 GUI (application icon, desktop entry name, tests) |
| `c91aefd` | 2026-09-20 | Claude \<noreply@anthropic.com\> | Fix generic icon on Linux desktops (hicolor icon theme install, WM_CLASS/app-id handling, tests) |

Files touched by these commits: `supergenpass/pysideui.py`,
`supergenpass/data/supergenpass.png`, `setup.py`, `tests/test_pysideui.py`.

Commit authorship across the full history:

| Author | Commits | AI involvement |
|---|---|---|
| Paul Dunbar (Merlin8000) | 18 | AI-assisted via OpenCode (Qwen 3.8 / Qwen 4) — maintainer declaration |
| Vianney le Clément de Saint-Marcq | 13 | None (original human author) |
| Claude (Anthropic) | 2 | AI-authored (recorded in git) |
| merlin8000 | 1 | Maintainer alternate identity; included in AI-assisted set per declaration |

### 3.3 AI tooling used

- **OpenCode** agentic coding tool with **Qwen 3.8** and **Qwen 4** (Qwen
  family, Alibaba Group): the development environment used for all Paul
  Dunbar commits in this repository.
- **Claude** (Anthropic): author of the two icon/HiDPI fix commits
  (`b925575`, `c91aefd`).
- **OpenCode** with **Qwen4 35B A3B** served via **llamacpp** on local GPU
  hardware: used to perform the codebase scan and author this AIBOM; no
  project source code was modified during its use.

### 3.4 AI-generated code provenance

- All code in the 18 Paul Dunbar commits (and the `merlin8000` commit) was
  developed with AI assistance (OpenCode + Qwen 3.8/Qwen 4) under human
  direction and review; git metadata does not record this assistance.
- The two Claude-authored commits are the only code in the repository with a
  confirmed AI authorship record. Both changes were reviewed and committed by
  the project maintainer.
- No commit trailers (`Co-Authored-By`, `Generated-by`, etc.) marking AI
  involvement exist elsewhere in the history.
- The 13 commits by Vianney le Clément de Saint-Marcq predate any AI tooling
  in this project's history and are human-authored.

## 4. Models, datasets, and training data

| Item | Runtime | Development |
|---|---|---|
| AI models | None | Qwen 3.8 / Qwen 4 (Alibaba) via OpenCode for all Paul Dunbar commits; Claude (Anthropic) for the two icon-fix commits; Qwen4 35B A3B (llamacpp) for AIBOM generation via OpenCode |
| Datasets | None | None used or collected |
| Training/fine-tuning on project data | N/A | None performed |
| Model weights/artifacts in repo | None | None |

## 5. Methodology

1. Reviewed `README.md`, `pyproject.toml`, and all Python source files.
2. Scanned all files for AI/ML-related keywords (case-insensitive) and
   manually triaged matches.
3. Analyzed full git history for authorship, commit messages, and trailers
   indicating AI involvement (`git log`, author aggregation).
4. Inspected the diffs of AI-attributed commits to identify affected files.
5. Incorporated the maintainer's declaration that all Paul Dunbar commits
   were AI-assisted using OpenCode with Qwen 3.8 and Qwen 4.

## 6. Limitations

- The AI assistance on Paul Dunbar's commits is based on maintainer
  declaration; it leaves no trace in git metadata and cannot be independently
  verified from the repository alone.
- AI assistance that leaves no record at all (e.g. unattributed autocomplete,
  chat-generated snippets pasted into commits) cannot be detected from the
  repository alone.
- This AIBOM reflects the state of the repository as of 2026-12-14, commit
  `57d7be6`.
