<p align="center"><img src="docs/icon.png" width="76" alt="Mianmian"></p>
<h1 align="center">Cottonap · 棉眠</h1>
<p align="center"><strong>Welcome home. Mianmian’s been waiting for you.</strong></p>
<p align="center">A cozy, cat-omated Minecraft Java Edition launcher for Windows.</p>

<p align="center">
  <a href="https://github.com/iLrs9935/Cottonap/releases/latest"><strong>Download for Windows x64</strong></a> ·
  <a href="https://youtu.be/6Lg_9XGH7Ek">Watch in English</a> ·
  <a href="https://youtu.be/HYJTofE0tQ4">中文演示</a> ·
  <a href="README.md">简体中文</a>
</p>

[![The Cottonap home screen, with Mianmian asleep by the lake. Watch the English walkthrough.](docs/home-en.png)](https://youtu.be/6Lg_9XGH7Ek)

## One setup for building solo, another for the weekend

I like building houses on my own during the week. On weekends, my friends and I wanted a Waystone at each front door so we could drop in on each other. I built **presets** so I could switch between those two setups without sorting through a folder of JARs every Friday.

In **Downloads → Manage mods**, copy your usual preset and call it *Weekend*. Search for **Waystones**. Cottonap lists **Balm**, the mod it needs, so you can install both together. Switch back to your usual preset beside **Play** when you’re ready for some quiet building time.

Presets share world saves and settings. Back up your world before changing mods. Create a separate instance if you want separate saves.

## What Mianmian can help with

- **Performance mods.** See what’s already enabled or disabled. Pick compatible additions for your game version and loader, then install them together.
- **Memory and shaders.** Cottonap checks your active mods and available RAM before each launch. On compatible setups it can also reclaim idle memory after a shader change. VRAM cleanup only releases unused Sodium buffers.
- **Downloads.** Search Modrinth and CurseForge for mods and modpacks without losing your filters. Check manually added mods for missing dependencies. Browse resource packs, shaders, data packs and maps.
- **Appearance and screenshots.** Preview Java skins, configure LittleSkin and manage local YSM models. Press **F2** in game and browse each instance’s shots under **Screenshots**.

## First launch

1. Choose the **`-win64.zip`** file on the [latest release](https://github.com/iLrs9935/Cottonap/releases/latest). Extract the whole folder somewhere writable and open **`Cottonap.exe`**.
2. Choose **设置 → 语言与更新 → English → 保存设置**. In **Settings → Account & Java**, check the game directory and player name. Use the same player identity you used for existing worlds.
3. Pick an installed game or create a **NeoForge, Fabric, Forge or Quilt** instance. The first launch needs an internet connection to prepare game files.

You’ll need Windows x64 and [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/). The portable build is unsigned. Check it against `SHA256SUMS.txt` on the release page. Back up your saves and `CottonapData` before upgrading.

Cottonap can launch existing vanilla installations. New downloads require a mod loader. Microsoft sign-in requires a client ID approved for the Minecraft API.

[Player guide](docs/guide.en.md) · [Build and test](docs/development.md) · [Releases](https://github.com/iLrs9935/Cottonap/releases) · [Report an issue](https://github.com/iLrs9935/Cottonap/issues)

---

Both walkthroughs feature “大家” (Everyone) from SKYOND, an indie game I’m developing.

Cottonap is an independent project unaffiliated with Mojang or Microsoft. [Credits and sources](docs/credits.md)
