"""Supply read-only player and obstacle positions to the input controller."""

import json
import math
import sys

from course_telemetry import Course, GameError


class Sampler:
    def __init__(self):
        self.game = Course()
        self.actor_list = ()
        self.player = 0
        self.chunks = []
        self.traps = []
        self.surfaces = {}

    def refresh(self):
        actors = self.game.actors()
        if actors == self.actor_list:
            return
        self.actor_list = actors
        self.player = 0
        self.chunks = []
        self.traps = []
        for a in actors:
            _, cls, _ = self.game.object(a)
            if cls == "SideScrollerCharacter_C":
                self.player = a
            elif cls.startswith("A_Chank"):
                self.chunks.append((a, cls))
            elif cls == "A_Piki_C":
                self.traps.append((a, self.game.ptr(a + 0x330)))
        active_chunks = {a for a, _ in self.chunks}
        self.surfaces = {a: val for a, val in self.surfaces.items() if a in active_chunks}

    def snapshot(self, include_surfaces=False):
        self.refresh()
        cap = self.game.ptr(self.player + 0x158)
        pos = self.game.position(cap)
        movement = self.game.ptr(self.player + 0x390)
        velocity = self.game.unpack("<3f", movement + 0x104)
        mode = self.game.read(movement + 0x1BC, 1)
        jump = self.game.unpack("<f", movement + 0x1AC)
        gravity = self.game.unpack("<f", movement + 0x1A4)
        if not (pos and velocity and mode and jump and gravity):
            return None
        x, y, z = pos
        trap_bounds = []
        for _, box in self.traps:
            b = self.game.unpack("<6f", box + 0x140)
            if b and y - 12000 < b[1] < y + 300:
                ox, oy, oz, rx, ry, rz = b
                lateral = abs(x - ox) - rx
                if lateral < 42:
                    margin = math.sqrt(42**2 - max(0, lateral)**2)
                    trap_bounds.append([-oy - ry - margin, -oy + ry + margin, oz + rz + 70])
        regions, floor, scenery, chunks = [], [], [], []
        for a, kind in self.chunks:
            origin = self.game.position(self.game.ptr(a + 0x158))
            if not origin or not y - 13000 < origin[1] < y + 11000:
                continue
            if a not in self.surfaces:
                self.surfaces[a] = self.terrain(a, kind, x)
            region, solids, decor = self.surfaces[a]
            chunks.append([-origin[1], kind])
            if region:
                regions.append(region)
            if include_surfaces:
                floor.extend(f for f in solids if -y - 600 < f[1] and f[0] < -y + 9000)
                scenery.extend(f for f in decor if -y - 600 < f[1] and f[0] < -y + 2400)
        return {
            "s": -y, "z": z, "x": x, "speed": -velocity[1], "vz": velocity[2],
            "mode": mode[0], "jump": jump[0], "gravity": gravity[0] * 980,
            "traps": sorted(trap_bounds), "water": sorted(regions),
            "floor": sorted(floor), "scenery": sorted(scenery), "chunks": sorted(chunks),
        }

    def terrain(self, chunk, kind, player_x):
        owned = list(self.game.components(chunk, 0xE00))
        number = kind[8:-2]
        is_water = number.isdigit() and (int(number) - 1) % 9 in (6, 7)
        box = next((p for p, cls in owned if cls == "BoxComponent"), 0) if is_water else 0
        bounds = self.game.unpack("<6f", box + 0x140)
        region = None
        if bounds:
            _, center, _, _, half_length, _ = bounds
            region = [-center - half_length, -center + half_length, kind]
        floors = []
        decor = []
        for mesh, cls in owned:
            if cls != "StaticMeshComponent":
                continue
            extent = self.game.unpack("<6f", mesh + 0x140)
            if not extent:
                continue
            x, y, z, rx, ry, rz = extent
            top = z + rz
            if not (abs(player_x - x) < rx + 8 and -145 < top < 560):
                continue
            name, _, _ = self.game.object(self.game.ptr(mesh + 0x598), include_name=True)
            if any(prefix in name for prefix in ("block-grass", "block-snow", "platform", "bridge", "block-moving")):
                if top < 460:
                    floors.append([-y - ry, -y + ry, top + 70, name])
            elif name.startswith(("rocks_", "stones_")):
                decor.append([-y - ry, -y + ry, top + 70, name])
        return region, floors, decor


if __name__ == "__main__":
    sampler = None
    controls = None
    try:
        sampler = Sampler()
        if "--play" in sys.argv:
            from game_input import GameInput
            controls = GameInput(sampler.game.pid)
        for line in sys.stdin:
            command = line.strip()
            if command == "stop":
                break
            if command == "arm" and controls:
                controls.arm()
                value = {"ok": True}
            elif command == "click" and controls:
                controls.click()
                value = {"ok": True}
            elif command == "s":
                if controls and controls.target:
                    controls.check()
                value = sampler.snapshot(include_surfaces=True)
            else:
                value = {"error": "unknown_command"}
            print(json.dumps(value, separators=(",", ":")), flush=True)
    except GameError as error:
        print(json.dumps({"error": str(error)}), flush=True)
        sys.exit(1)
    except OSError:
        print(json.dumps({"error": "game_access_failed"}), flush=True)
        sys.exit(1)
    finally:
        if controls:
            controls.close()
        if sampler:
            sampler.game.close()
