# AutoGameplay-DinoGamesForFarm

[简体中文](#简体中文) · [English](#english)

## 简体中文

这是一个适用于 Windows Steam 单机游戏 **Dino running from a FURRY: GAMESFORFARM** 的 Codex skill。采样器读取恐龙的位置和赛道几何，控制器计算起跳时机，再向前台游戏发送鼠标左键。

### 给 agent 的启动提示词

在 agent 中打开本仓库，然后复制下面这段提示词。

```text
请先读当前仓库的 SKILL.md 和 references/runtime.md。我的目标是在 Windows Steam 版《Dino running from a FURRY: GAMESFORFARM》里，让恐龙在同一局跑过 5,000 米。

我授权你用仓库的脚本只读采样这个游戏，并且只在游戏窗口位于前台时发送鼠标左键。请检查游戏版本和运行环境。如果游戏还没打开，请通过 Steam 启动它并等到主菜单。

按运行说明启动控制器，通过日志跟踪进度。跑过目标后，等待游戏正常结算，再报告游戏菜单上的最终距离。如果版本不匹配，或者我按 F8、移动鼠标或切换窗口，请停止并报告原因。
```

### 文档

- [给 agent 的使用说明（英文）](SKILL.md)
- [版本核对、启动和成就验证（英文）](references/runtime.md)
- [内存地址和障碍识别（英文）](references/memory-layout.md)

日志记录相对耗时、跑动距离、障碍几何和固定错误码。运行时地址留在采样器内部，日志写到你指定的工作目录。

## English

This Codex skill supports the single-player Windows Steam game **Dino running from a FURRY: GAMESFORFARM**. The sampler reads the dinosaur's position and course geometry. The controller plans jumps and sends left clicks to the foreground game.

### Launch prompt for your agent

Open this repository in your agent and paste the following prompt.

```text
Read SKILL.md and references/runtime.md in this repository. My goal is to have the dinosaur pass 5,000 meters in one run of Dino running from a FURRY: GAMESFORFARM on Windows through Steam.

I authorize this repository’s scripts to read this game’s state and to send left clicks only while the game window is in the foreground. Check the game build and runtime dependencies. If the game is closed, launch it through Steam and wait for the main menu.

Start the controller as described in the runtime guide and monitor the log. Once the run passes the target, wait for the game to finish and report the final distance shown in the game menu. Stop and report the reason if the build is incompatible, or if I press F8, move the mouse, or switch windows.
```

### Documentation

- [Agent instructions](SKILL.md)
- [Build verification, launch, and achievement checks](references/runtime.md)
- [Memory addresses and obstacle detection](references/memory-layout.md)

Logs record elapsed time, distance, obstacle geometry, and fixed error codes. Runtime addresses stay inside the sampler, and logs go into the working directory you specify.
