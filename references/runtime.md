# Running and verification

## Check the game and dependencies

- Launch Steam App `3343840`, **Dino running from a FURRY GAMESFORFARM**, and leave it at the main menu.
- The sampler checks the SHA-256 of `Dino_GamesForFarm-Win64-Shipping.exe` before reading memory. The verified hash is `EXE_SHA256` in `scripts/course_telemetry.py`. To check it in advance, run `Get-FileHash -Algorithm SHA256 -LiteralPath <path-to-exe>` against the executable under `Dino_GamesForFarm\Binaries\Win64`. For a different build, use desktop observation or adapt and verify the read-only sampler for that build.
- Use Windows, Node.js 18 or later, and Python 3.11 or later with `psutil` installed. The launcher looks for `node.exe` and `python` on the interactive desktop's PATH by default. It also accepts absolute paths to both executables.

For sampling alone, run `python -B scripts\sample_course.py` with the game open. Send `s` on one line of standard input to get one JSON snapshot, then send `stop` to exit. At the main menu, `s` and `speed` should be close to zero. Use `floor`, `traps`, and `water` to inspect the generated course during a run.

## Launch an automated run

Launch from the same interactive Windows desktop as the game. You can use `wscript.exe` from the Windows Run dialog. Some agent shells can read game coordinates while running outside the interactive desktop and cannot access the foreground window. If the log shows `game_not_foreground`, check which desktop launched the controller and bring the game to the foreground before retrying.

```text
wscript.exe "<skill-directory>\scripts\start_dino.vbs" "<working-directory>\dino-run.jsonl" 1320 12
```

The last two arguments set a 1,320-second time limit and a 12-attempt limit. Pick a fresh log path in an existing writable directory. If Node.js or Python is missing from the desktop PATH, append their quoted executable paths in that order. A shorter time limit is useful for a trial.

The launcher attempts to activate the game once. Press **F8**, move the mouse, or switch windows to stop. Monitor the log during play so the game stays in the foreground.

## Monitor the run and verify the result

`distance` records live distance. `end` records the distance, jumps, and outcome for the attempt. `reached: true` means the sampler saw 5,010 meters. The controller then stops clicking and gives the game time to finish the run. `elapsedMs` is measured from launch.

For an early failure, compare the last entries in `end.log` and `end.trace` with nearby platform intervals, spikes, and the game view. Consecutive water platforms leave little time to jump after landing. Screenshot delays caused missed jumps in desktop trials. The standalone controller completed a live run by sampling positions and sending clicks directly to the foreground game.

Confirm the final distance in the game's main menu. Check Steam for the `2500 meters` and `5000 meters` achievements. If the user takes over or stops the controller, follow their next instruction.

## Share results

Share the distance, outcome, and relevant obstacle samples. The JSONL log uses elapsed time and fixed error codes. Runtime pointers and process IDs stay in the process. Keep full run data in the working directory and share excerpts as needed. Before sharing a screenshot, crop to the track or score and check for visible Steam account details or local paths.
