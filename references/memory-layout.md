# Memory layout and obstacle detection

This layout applies to the verified Windows game build. Check the build using [Running and verification](runtime.md). The sampler opens the game process with `OpenProcess` and reads selected fields using `ReadProcessMemory`.

## Addresses and identifiers

| Data | Scope and use |
| --- | --- |
| Module base and absolute object addresses | Windows loads modules into the current process. The game allocates levels and actors at runtime. Addresses can change after a restart, a level reset, or course chunk recycling. The sampler keeps them in the process. |
| Relative offsets such as `0x2E06530` | Module-relative locations or field offsets for the verified Windows Shipping build. The same build uses the same offsets across machines and accounts. The sampler resolves actual addresses on each run. |
| Build SHA-256 and Steam App ID | The hash identifies the supported executable build. The App ID is the public product identifier on Steam. |
| Position, obstacle bounds, and movement state | These values describe the current run and change with player actions and course generation. |

The sampler selects game objects by class name and limits its reads to the fields it needs to plan jumps.

## Find the player and course objects

`scripts/course_telemetry.py` reads the loaded Shipping module base. `WORLD_RVA` comes from the local game's debug symbols. At runtime the sampler reads the `GWorld` pointer at `module base + 0x2E06530`. `UWorld + 0x30` points to the persistent level, and `level + 0xA0` holds the actor array. `Course.array()` reads its pointer, element count, and capacity.

`Course.object()` reads the class pointer and owner from the object header. `Course.name()` decodes class names using the name table at `module base + 0x2CFF5C8`. `Sampler.refresh()` selects `SideScrollerCharacter_C`, `A_Piki_C`, and chunks whose class names start with `A_Chank`. It decodes mesh asset names when identifying static terrain.

## Read position and movement state

The root component pointer is at `Actor + 0x158`. Its `(x, y, z)` coordinates are three floats at `root component + 0x190`. The dinosaur runs along negative Y, so the controller uses `s = -y`. About 100 world units equal one meter.

The movement component pointer is at `Actor + 0x390`. Its velocity vector is at `+0x104`, movement mode at `+0x1BC`, jump velocity at `+0x1AC`, and gravity multiplier at `+0x1A4`. The sampler reports forward speed `-vy`, vertical speed `vz`, and gravity for the planner.

## Extract obstacles and landing surfaces

| Obstacle or surface | Where the data comes from | What the planner uses |
| --- | --- | --- |
| Ground and upright spikes | `A_Piki_C + 0x330` points to a collision box. At `box + 0x140`, six floats describe its world-space center and half extents. The sampler reads the box on each snapshot. | A longitudinal hazard interval, widened using the dinosaur's collision radius of 42, and the height its center needs to clear. |
| Ground, bridges, and platforms | `Course.components()` selects static mesh components by owner and class. The mesh asset pointer is at `+0x598`, and the bounds are at `+0x140`. | Walkable intervals from mesh names, surface height plus the capsule half-height of 70, and the mesh name. Cache entries are dropped when their chunks are removed. |
| Water and broken bridges | Water chunk `BoxComponent` bounds mark water regions. `courseGaps()` infers openings between walkable intervals. | Takeoff edge, landing edge, and surface heights. Solid platform intervals determine where the dinosaur can land. |
| Steps and rocks | Steps are inferred from height differences between nearby surfaces. Rock detection uses `rocks_` or `stones_` mesh names and their height above the ground. | A forward interval and a height to clear. |

Bounds approximate collision geometry on slopes and irregular meshes. To diagnose a failure, compare the game view with the position, height, movement mode, and obstacle interval in `end.trace`.

`scripts/run_dino.mjs` exchanges line-delimited JSON with the sampler. `scripts/dino_controller.mjs` simulates candidate jump trajectories and selects a takeoff point near the middle of a viable window. `scripts/game_input.py` checks the foreground window and cursor position before sending a left click.
