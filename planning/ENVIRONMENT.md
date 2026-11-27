# WearSense — Environment Record

**Task:** T01 (REQ-038, REQ-039 support, REQ-044 governance) · **Recorded:** November 24, 2026  
**Status:** Environment verified by automated checks on Member 1's machine. Reproduction on Member 2's machine is a **pending human check**.

## 1. Tested environment (verified)

| Item | Value |
|---|---|
| OS | Ubuntu 24.04.4 LTS on WSL2 (kernel `6.18.33.2-microsoft-standard-WSL2`) |
| Interpreter | CPython **3.11.18** (`.venv`, created with `/usr/bin/python3.11`) |
| pip | 26.3 |
| CPU | Intel Core i7-8665U @ 1.90 GHz — **2 physical cores / 4 logical CPUs** visible to WSL |
| RAM | 11 GiB visible to WSL |
| GPU | None detected (`nvidia-smi` not available); `torch.cuda.is_available() == False` |
| PyTorch build | `2.15.0+cpu` (CPU-only wheel); `torch.get_num_threads() == 2`; oneDNN/MKLDNN available |
| Free disk | ~800 GB on the WSL filesystem |

## 2. Deviation: Python 3.11 instead of SPEC §4.1's 3.10 target

- **Decision (Member 1, Nov 24, 2026):** keep the existing 3.11.18 environment; do not rebuild on 3.10.
- **Rationale:** the existing audit environment already used 3.11; the full pinned set installs and passes all T01 tests on 3.11.18, including a clean reinstall.
- **Not verified:** Python 3.10 compatibility. Do not claim it.
- Recorded in `docs/SPEC.md` §4.1 (authorized deviation note) and `results/experiment_log.md`.

## 3. Reproducible setup (for both team members)

From the repository root, on Linux/WSL with Python 3.11 installed:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip==26.3
python -m pip install -r requirements.txt
python -m pip check
python -m pytest -q
```

`requirements.txt` carries `--extra-index-url https://download.pytorch.org/whl/cpu`, so the
CPU-only `torch==2.15.0+cpu` wheel installs without a separate command. All other packages
come from PyPI. Expected test result: all tests in `tests/test_environment.py` pass.

**CUDA:** not used. A CUDA build would be a documented deviation (different wheel, different
numerical behaviour) and must be logged before use.

## 4. Pinned packages (`pip freeze`, verified identical in `.venv` and a clean reinstall)

Direct (SPEC §4.1): `numpy==2.2.6`, `pandas==2.2.3`, `matplotlib==3.10.8`, `torch==2.15.0+cpu`,
`scikit-learn==1.9.1`, `joblib==1.6.0`, `pytest==9.2.0`.

Transitive: `cloudpickle==3.1.3`, `contourpy==1.3.3`, `cycler==0.12.1`, `filelock==4.2.4`,
`fonttools==4.68.0`, `fsspec==2026.9.0`, `iniconfig==2.3.1`, `Jinja2==3.1.6`, `kiwisolver==1.5.1`,
`MarkupSafe==3.0.3`, `mpmath==1.3.0`, `narwhals==2.29.0`, `networkx==3.6.1`, `packaging==26.3`,
`pillow==13.0.0`, `pluggy==1.7.0`, `Pygments==2.21.0`, `pyparsing==3.3.3`, `python-dateutil==4.0.0`,
`pytz==2026.6`, `scipy==1.17.1`, `sympy==1.14.0`, `threadpoolctl==3.8.0`, `typing_extensions==4.16.0`,
`tzdata==2026.6`.

The authoritative list is `requirements.txt`; regenerate this section only from an actual
`pip freeze`.

## 5. Computational limitations (recommendation, not a measurement)

This is a 2-core laptop CPU without a GPU. The planned primary study is 72 fits (24 RF,
24 CNN, 24 LSTM up to 60 epochs each), and LSTM training on CPU is typically the slowest part.
**Whether the full 72-fit run is feasible on this machine has not been determined.** Feasibility
must come from the planned smoke tests (T17, T23) and the compute estimate at G5. If it is
infeasible, options (other hardware, a documented pre-test protocol change) need a human
decision; the grid must not be reduced silently.

## 6. Determinism notes (to be extended in T20/T24)

Exact bitwise reproducibility across different OS/CPU/package versions is not guaranteed
(SPEC §12.1). Seeding and deterministic-kernel settings are implemented in later tasks, not T01.
