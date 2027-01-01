# Cottonap player guide

[Home](../README.en.md) · [简体中文](guide.md) · [Watch the walkthrough](https://youtu.be/6Lg_9XGH7Ek)

## Find your game

To switch languages, choose **设置 → 语言与更新 → English → 保存设置**. Under **Settings → Account & Java**, point the launcher at the folder containing `versions`. Cottonap treats each external version folder as a game directory. Check the paths before editing mods if several installations share one folder for mods and saves.

Choose an installed game on the home screen or create a new modded instance. Leave the loader version blank for automatic selection. The first launch downloads the necessary files. Use the original installer to repair libraries for an external instance.

Cottonap starts in offline mode. Check your name and account before loading an existing world. A different player identity may give you a different inventory or spawn point. Optional Microsoft sign-in requires an approved Minecraft API client ID with the desktop redirect `http://localhost`. The browser handles sign-in and the session ends when you quit Cottonap.

## Set up a weekend preset

1. Quit the game. In **Downloads → Mod → Manage mods**, copy your current preset and name it *Weekend*.
2. Open **Explore mods** and select **Match instance**. Choose Modrinth or CurseForge. Your Minecraft version and loader filters stay in place when you switch.
3. Search for *Waystones*. Choose a compatible file and check the list for *Balm*. Confirm the installation to add both.
4. Pick a preset beside **Play**. Switching changes which files are enabled in the instance’s `mods` folder. Avoid editing it with another launcher at the same time.

Back up your world before changing mods. Presets share saves and settings. Removing a file affects every preset in that instance. Use separate instances for worlds with different blocks, dimensions or world generation.

## Find content and fix missing dependencies

- Select manually installed files under **Manage mods** and choose **Fix dependencies**. Cottonap matches files against provider records and checks declared requirements. For unknown files or undeclared dependencies, consult the author’s instructions.
- The default CurseForge connection uses MCIM and needs no personal API key. Official-only mode requires an authorized key. Search terms, project IDs or file fingerprints go to the selected provider. Local JARs and saves stay on your computer.
- If the author restricts distribution, follow the project link in **Download tasks**. Put the exact file in **Manual downloads**, keep its original name and retry. Only install content you trust.
- Browse modpacks or import a Modrinth `.mrpack` or a CurseForge ZIP with a root `manifest.json`. Each pack gets a separate instance. Resolving the manifest requires internet access.
- Choose a world before installing a data pack. Map archives must contain a single world. Enable downloaded resource packs and shaders in game.
- In **Settings → Downloads**, choose sources for files, version lists and community searches. The Chinese name index updates daily by default. Chinese descriptions are a separate option. [Data sources](credits.md)

## Tune memory and shaders

Under **Optimization**, select an instance and review active and disabled mods. Choose compatible suggestions and click **Install selected**. Recommendations come from Modrinth. If the preset changes or a conflict appears, check your selection and scan again.

**Settings → Memory & shaders** controls three separate features.

- The Java heap limit is recalculated before each launch. Total process memory also includes allocations outside the heap.
- After a shader change, Cottonap waits for loading to settle. It can request garbage collection with HotSpot G1 and `jcmd` on Java 17 or newer. Recent collections can cause a request to be skipped.
- VRAM cleanup needs Java 21 or newer, a compatible Sodium buffer pool, and either Fabric with Fabric API or NeoForge with FML 4. Only idle buffers are released. Active textures and shader quality stay unchanged. Other setups can only report usage where available.

Keep Cottonap running or minimized. **Download tasks** shows what ran or why a step was skipped. Zero bytes released can be a normal result. The driver may retain memory even after buffers are released.

## Appearance and screenshots

Preview PNG skins under **Appearance**. Local skins and [LittleSkin](https://manual.littleskin.cn/newbee/csl) require CustomSkinLoader in the selected instance. Uploading or resetting a profile skin changes the signed-in account. For [Yes Steve Model](https://yesstevemodel.github.io/wiki/faq/), run the game once to generate settings, quit to import models, and choose your active model in game.

Press F2 in game. Open **Screenshots**, pick the instance and use the arrow keys to browse. The originals stay in the game’s `screenshots` folder.

## Upgrade safely

Quit Cottonap and the game. Back up worlds, including external saves, and the data directory in use. Portable installs normally keep settings, presets and new instances in `CottonapData` beside the executable. Extract the full new build and keep the data folder alongside it. Verify your worlds before retiring your old copy.

**Settings → Language & updates** lets you configure stable release checks and a GitHub mirror. Verified archives are saved under `updates` for manual extraction.

When [reporting a bug](https://github.com/iLrs9935/Cottonap/issues), include the launcher version, game version, loader, steps and error message. Remove private paths, account details, tokens and keys.
