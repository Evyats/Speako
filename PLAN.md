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

### 3. Allow clipboard presets when microphone capture fails — Codex — Complete

Priority: Medium

- [x] Keep the preset chooser usable after a microphone startup failure and report that failure if the user selects a microphone preset.
- [x] Verify that a clipboard preset completes with microphone access denied and that a microphone preset reports the device error.

### 4. Validate recording shortcuts before saving — Codex — Complete

Priority: Medium

- [x] Make the shortcut editor and global listener accept the same key combinations. Preserve the working shortcut when validation fails.
- [x] Check F8, Ctrl+K followed by Ctrl+C, and the default Ctrl+Alt+Space. Each must either activate as entered or be rejected before saving.

### 5. Preserve literal text in node instructions — Codex — Complete

Priority: Medium

- [x] Load and edit instructions as plain text.
- [x] Verify that opening and saving `Return <b>literal</b> tags.` preserves the exact prompt, including both tags.

### 6. Deliver completed output when saving history fails — Codex — Complete

Priority: Medium

- [x] Separate output delivery from history persistence and report a history write error independently.
- [x] Simulate an unwritable history file and verify that the completed text still reaches the clipboard without a second failed write.

### 7. Recover from microphone startup failure — Codex — Complete

Priority: Medium

- [x] Close a stream that fails to start and retain it as the active stream only after successful startup.
- [x] Simulate one failed start and verify that the next attempt opens a new stream and captures audio.

### 8. Recover from malformed preset settings — Codex — Complete

Priority: Medium

- [x] Validate that settings contain at least one usable preset and route invalid settings through the existing backup-and-defaults recovery.
- [x] Verify recovery for a preset missing its name and for an empty preset list. Confirm the original file is backed up and the default preset is usable.
