# Master plan

# Task tracking

## Isolated Windows installation
- Owner: Codex
- Status: Implementation complete; verified
- [x] Add repeatable local environment setup and Desktop shortcut creation.
- [x] Install dependencies and verify isolation, tests, and shortcut startup.
- [x] Document setup and review changes.
- Verification: 10 tests passed; pip check passed; all six runtime dependencies
  resolve inside .venv; tray/controller smoke test initialized and exited cleanly;
  Desktop shortcut launched successfully. Live transcription was not exercised.

### 1. Verify the destination before auto-paste — Codex — Complete

Priority: High

- [x] Capture the target window per job and check that it is foreground immediately before sending Ctrl+V.
- [x] Verify that closing the target or switching focus before paste leaves the result on the clipboard and sends no keystrokes to the other window.

### 2. Wait for the processing thread on quit — Codex — Complete

Priority: High

- [x] Request cancellation on Quit and defer application exit until the worker thread finishes.
- [x] Verify that quitting during an in-flight request exits cleanly and leaves history readable.
