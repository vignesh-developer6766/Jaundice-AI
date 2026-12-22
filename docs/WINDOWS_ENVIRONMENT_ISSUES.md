# Windows Environment Issues & Safe Development Workflow

> **Security Rule:** Never disable Windows Defender, Smart App Control, Application Control policies, or Git SSL verification (`http.sslVerify false`). This document records observed environment restrictions on the developer workstation (`D:\Jaundice-AI`) and verified, policy-compliant alternatives.

---

## 1. Windows Application Control Blocks on Local Python & Native Addons

### Observed Issues
1. **Local Virtualenv Executables (`D:\Jaundice-AI\venv\Scripts\python.exe`, `pip.exe`):** Blocked by Windows Application Control policy (*"An Application Control policy has blocked this file"*).
2. **Compiled Scikit-Learn Extensions (`murmurhash.cp312-win_amd64.pyd`, Event ID 3077):** Blocked from loading natively under Windows Python.
3. **Pandas / C-Extension DLL Loading:** Blocked under restricted native Python environments.
4. **Transient Node Native Binding Block (`oxlint.win32-x64-msvc.node`):** Occasionally flagged transiently by Windows Application Control before succeeding on retry.

### Verified Safe Alternatives (Zero Security Bypass)
- **VS Code / Node.js on Windows:** Author React, TypeScript, CSS Modules, FastAPI source files, and documentation cleanly on Windows (`npm test`, `npm run build`).
- **WSL2 Ubuntu Linux (`wsl.exe -d Ubuntu`, `~/.venvs/jaundice-ai`):** Executes Python `3.12.16`, FastAPI (`uvicorn`), SQLAlchemy/Alembic, Scikit-learn, XGBoost, SHAP, ReportLab, Pillow, and the full `pytest` suite (`87+` tests) cleanly in Linux.
- **Google Colab (`ml/notebooks/*.ipynb`):** Reproducible cloud Linux training/evaluation for EDA, SMOTE CV pipelines, Hybrid Soft-Voting Ensemble, SHAP analysis, and any future eye-sclera CNN training.
- **Render Linux Web Service (`render.yaml`) & GitHub Actions (`ci.yml`):** Clean production & CI Linux runtimes (`Python 3.12`).
- **Windows-Only Static Check (`tests/test_contract_static.py`):** Uses Python standard library `ast`/`unittest` only so contract checks work without loading compiled ML extensions.

---

## 2. Git HTTPS Certificate Trust Error (`schannel: SEC_E_UNTRUSTED_ROOT`)

### Observed Issue
- Running `git ls-remote`, `git fetch`, or `git push` over HTTPS with Windows default `schannel` backend fails with:
  `schannel: SEC_E_UNTRUSTED_ROOT (0x80090325)` when HTTPS passes through an organization/local TLS proxy CA configured via OpenSSL CA bundles (`GIT_SSL_CAINFO`), which Windows `schannel` ignores.

### Safe Fix (Never Disable `sslVerify`)
1. Confirm system clock/date and Windows root certificates are current.
2. Temporarily or explicitly invoke Git's OpenSSL TLS backend **with full certificate verification intact**:
   ```powershell
   git -c http.sslBackend=openssl ls-remote --heads origin
   git -c http.sslBackend=openssl push origin main
   ```
3. **Never** run `git config --global http.sslVerify false`.
