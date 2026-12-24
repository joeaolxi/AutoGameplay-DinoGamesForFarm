---
name: dino-auto-run
description: >-
  Test, analyze, or automate Dino running from a FURRY GAMESFORFARM, a single-player Windows Steam game.
  Use for obstacle analysis, explaining position sampling, or attempting the 2,500-meter and 5,000-meter achievements with a read-only sampler and a mouse controller matched to the verified build.
---

# Dino Auto-Run

Choose the workflow that matches the user's request.

- **Explain the implementation or analyze obstacles.** Read [Memory layout and obstacle detection](references/memory-layout.md). For an unfamiliar obstacle, inspect the game view and compare it with the sampled bounds.
- **Run a desktop trial.** Use the desktop tools authorized by the user to open the Steam game and observe the upcoming course. Left click has been verified to jump during a run. Record takeoff, landing, and failure points for sequences of obstacles.
- **Run a long-distance attempt.** Once the user authorizes the standalone script to send game input, follow [Running and verification](references/runtime.md) to verify the build, dependencies, and foreground session. Launch `scripts/start_dino.vbs`. The controller reads game state to plan jumps and plays by sending normal left clicks.

Track live distance in the log, verify the final score after the game returns to the menu, and confirm the requested achievements on Steam. `reached: true` means the controller observed 5,010 meters. This workflow has passed 5,000 meters in a live run.
