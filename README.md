# Cottonap · 棉眠 0.8.1

**欢迎回家，棉棉已经等你很久了。**

[下载 Windows x64 便携版](https://github.com/iLrs9935/Cottonap/releases/latest) · [English quick start](#english-quick-start) · [开发与验证](#开发与验证)

![Cottonap 游戏主页，演示实例](docs/home.png)

棉眠是一个面向 Minecraft Java 版模组玩家的 Windows 启动器。可以分别管理每个实例的模组预设、角色外观、截图和运行参数。

从发布页下载文件名以 `-win64.zip` 结尾的压缩包，解压到可写入的目录。发布包没有 Windows 数字签名，可以对照发布页上的 SHA256SUMS.txt 核验文件。完整保留 Cottonap 文件夹，双击 Cottonap.exe。升级前备份 CottonapData，解压后保留原来的 CottonapData 文件夹。切换版本前先关闭已经打开的启动器。需要系统已安装 Microsoft Edge WebView2 Runtime。无需另外安装 Python 或 Node.js。

## English quick start

Cottonap is a portable Windows x64 launcher for modded Minecraft Java Edition. [Download the latest release](https://github.com/iLrs9935/Cottonap/releases/latest), choose the win64 ZIP and extract the entire folder. Keep the runtime folder beside Cottonap.exe. Microsoft Edge WebView2 Runtime is required. The executable is unsigned. Check the ZIP against SHA256SUMS.txt before running it.

1. Open **设置 → 语言与更新 → English**, then click **保存设置**. Choose your game directory or create a NeoForge, Fabric, Forge or Quilt instance. Cottonap can open existing vanilla installations. Standalone vanilla downloads are disabled.
2. Open **Downloads → Mod** to browse Modrinth or CurseForge. Filter by game version, loader, category and sorting. Review required dependencies before installing. Switch to **Manage mods** to edit presets. Each modpack gets its own instance. Select a world before installing a data pack.
3. **Appearance** supports a local skin preview, Java profile skins, LittleSkin via CustomSkinLoader and local Yes Steve Model settings. Microsoft sign-in requires an authorized client ID. Select the active YSM model in game.
4. Set your offline name before loading existing saves. Back up worlds and CottonapData before updating. The launcher checks for stable GitHub releases and verifies downloads using GitHub's SHA-256 digest. Updates are never executed automatically. Only install content you trust.

## 下载中心

直接进入「Mod → 探索模组」。选择游戏版本和 NeoForge、Fabric、Forge、Quilt，或查看该版本的全部加载器。更换来源会保留这两个筛选条件。「跟随当前实例」恢复当前游戏的组合。还没创建实例也能浏览模组。文件不匹配时，可以切换到兼容实例或新建匹配实例，随后继续查看所选文件和必需前置。

下载中心还提供整合包、数据包、资源包、光影包和地图。数据包需要选择当前实例中的存档。地图来自 CurseForge，只接受包含单个世界的有效 ZIP。新内容遇到同名文件或世界时会停止，不会覆盖。资源包与光影包需要在游戏中启用。第三方资源可能只允许从项目官方网站下载。

棉眠不提供纯原版游戏下载。新建实例和导入整合包需要模组加载器。首次启动模组实例会准备所需的 Minecraft 基础文件、加载器和运行库。已安装的本地原版实例可以继续启动。

## 角色外观

0.8.1 兼容 [CustomSkinLoader](https://github.com/xfl03/MCCustomSkinLoader) 15.x 的通用包和旧版模组标识。若刚安装了该模组，可在外观页点击刷新查看状态。

![角色外观和棉棉示例皮肤，演示数据](docs/appearance.png)

- **原版皮肤** 支持预览 64×64 和 64×32 PNG，切换正反面和手臂类型。可以选择自带的棉棉皮肤。使用「应用本地皮肤」需要在当前实例启用 CustomSkinLoader。登录 Microsoft 后可以读取、上传或重置正版账号皮肤。上传和重置需要单独确认，影响该正版账号。
- **LittleSkin** 在皮肤站创建同名角色并设置皮肤或披风，按 [LittleSkin 使用说明](https://manual.littleskin.cn/newbee/csl) 配置。点击「LittleSkin 优先」调整当前实例的 CustomSkinLoader 加载顺序，也可切回「正版优先」。游戏登录身份保持不变。
- **YSM** 检查 Yes Steve Model 启用状态，导入 .ysm 或含模型的 ZIP，管理当前实例的模型文件。安装后先启动游戏生成配置，再退出游戏调整显示选项。棉眠仅显示已识别的可用开关。具体模型在游戏内选择，多人服务器可能限制可用模型，详见 [YSM 文档](https://yesstevemodel.github.io/wiki/faq/)。

保存外观配置或替换本地皮肤时，原文件会备份在旁边，扩展名为 .bak。预览示例皮肤不会写入游戏目录。

## 语言与更新

在「设置 → 语言与更新」切换简体中文和 English，保存后立即生效。模组作者提供的项目名称、第三方返回内容和部分诊断信息可能保留原文。

默认在启动时从 [GitHub Releases](https://github.com/iLrs9935/Cottonap/releases) 检查稳定版，持续运行时每 24 小时检查一次，失败后约一小时重试。可以关闭自动检查、手动检查、切换 [gh-proxy.com](https://gh-proxy.com/) 镜像优先或仅官方源。选择下载后，压缩包保存在当前数据目录的 updates 文件夹。镜像返回的版本和摘要需要向 GitHub 官方复核，无法验证时会停止下载。更新包不会自动运行或替换当前程序。

## 湖边小屋

首页使用暖奶油色和林地绿。点击底部的实例名称打开游戏列表，切换或新建实例。左侧的小猫可以轻点，也可用 Tab 聚焦后按 Enter 或空格。这个互动静音，不会更改游戏状态。界面插画和图标本地内嵌，离线启动也可显示。系统开启减少动态效果时只显示静态爱心。

## 游戏截图

在游戏里按 F2 保存截图。进入「游戏截图」，在顶部切换实例。相册读取该实例的 screenshots 文件夹，按修改时间倒序展示 PNG、JPG、JPEG 和 WebP。切回启动器时会刷新，点击「刷新截图」也可以立即检查。点缩略图放大，用左右方向键翻看，按 Esc 关闭。点击「打开截图文件夹」即可查看原图，目录不存在时会创建。

缩略图和大图预览仅在本机内存中生成，原图留在游戏目录。单张超过 64 MiB、4000 万像素、单边超过 32768 像素或无法解码时跳过预览，仍可从文件夹查看。无需开启录屏或添加模组。

## 从 Glassail 或 Grove 升级

将 Cottonap 文件夹放在旧版目录旁，关闭旧版后再打开 Cottonap.exe。全新安装使用程序旁的 CottonapData。该目录不存在时，启动器依次检查本目录的 GlassailData、GroveData，相邻的 Glassail/GlassailData、Glassail/GroveData、Grove/GroveData，沿用找到的首个旧配置。保留原数据目录，设置、预设、独立实例和凭据仍存放在那里。新旧版共用单实例锁。

## 自动优化

左侧选择「自动优化」，用顶部选择器切换游戏实例。扫描当前预设的模组声明和内嵌库，列出已启用与已停用的常见优化模组，显示版本、用途和文件名。无法读到声明时的文件名推测会单独标注。未联网也可以查看本地识别结果。实际加载情况以游戏日志为准。

- 勾选缺少的项目，点击「一键安装」。从 Modrinth 选择匹配当前游戏与加载器的正式版，解析必需前置，检查冲突和文件校验值，下载齐全后写入当前预设。可在模组管理里提前复制预设以便回切。
- 推荐范围包括 Sodium 或 Embeddium、Lithium、FerriteCore、ModernFix、ImmediatelyFast、Entity Culling 和 Dynamic FPS。安装过或已停用的候选会跳过。发现其他渲染器、后台降帧或同类逻辑优化时减少重复推荐。识别清单大于推荐清单，原版游戏只提供说明。
- 若游戏运行中、安装期间有文件或预设变化、依赖冲突，或需要替换现有项目，自动优化会中止。未声明的模组兼容问题仍有可能发生。可在模组管理中手动调整，退出游戏后重新扫描。

## 中文搜索与下载源

在「探索模组」和「整合包」输入中文名称，例如末影接口、工业时代2、格雷科技新视野。棉眠根据 MC 百科的中文名和各平台项目标识查询 Modrinth 或 CurseForge，保留版本、分类及加载器筛选。综合排序时优先展示匹配的项目。模组管理也会读取模组 ID、英文名、JAR 中的本地化字段及文件名开头的中文备注。缺少对应资料时保留项目原名。

### 中文词库自动更新

在「设置 → 下载与镜像 → 社区资源 → 中文词库」查看模组与整合包数量、最近同步时间或点击「立即更新」。每天自动检查默认开启。关闭后保存设置，仍可使用本地缓存和手动更新。首次联网由启动器在后台同步，成功后列表会刷新。检查间隔按各数据源上次成功时间分别计算，间隔为 24 小时。持续运行时也会检查，失败的来源一小时后重试。数据发布频率由上游决定。

- 词库来自 [MC 百科](https://www.mcmod.cn/)，模组平台名称映射使用龙腾猫跃及 PCL 贡献者发布的 [WikiEntries.txt](https://github.com/Meloong-Git/PCL/blob/main/PCLCS/Resource/WikiEntries.txt)。本地 ID 与整合包由 HMCL Authors 发布的 [mod.csv 和 modpack.csv](https://github.com/HMCL-dev/HMCL/tree/main/HMCL/src/main/resources/assets/addon) 补充。使用各自的公开数据文件，无需安装这两个启动器或登录账号。
- 数量按有中文名和可用匹配信息的 MC 百科编号去重，模组和整合包分别统计。一个项目可有多个平台标识。不同平台、加载器或版本下实际可下载数量会不同。未提供中文名的条目不计入。内置常用别名在尚未建立缓存、离线和词库未命中时提供补充，不计入同步数量。
- 词库请求只下载公共数据，不发送本地模组、存档或账号。社区来源选「官方优先」时先访问 GitHub Raw，失败后通过 jsDelivr 获取。镜像优先顺序相反，仅官方模式只访问 GitHub Raw。简介翻译开关与中文词库相互独立。
- 数据缓存在启动器数据目录的 `cache/mcmod`，启动时校验本地文件。检查更新时使用条件请求。每份新数据在格式、体积和条目数校验通过后独立替换，网络错误或文件损坏时保留其余可用来源。缓存不随源码或便携版发布，也不要将本地缓存提交至仓库。

「设置 → 下载与镜像」可分别调整文件、游戏版本列表及社区查询的来源。默认自动使用官方源并启用镜像回退。可选镜像优先和仅使用官方源。游戏清单与受支持的游戏资源使用 BMCLAPI，社区使用 MCIM。实际节点由镜像服务调度。未配置开发者密钥时，CurseForge 在自动模式下直接使用 MCIM，仅官方模式须提供密钥。文件下载仍校验大小与哈希。

棉眠管理的并发下载可设为 1 到 16 个线程，速度 0 表示不限速。外部安装器和登录服务保留自己的网络行为。新安装模组可选择原文件名或中文前缀。切换显示样式不会重命名原有文件。中文简介由 MCIM 提供，查询时批量发送公开的项目 ID。可关闭翻译，仅官方社区模式也会关闭此查询。未获取译文时显示原文。

## CurseForge

「探索模组」和「整合包」顶部都可以在 Modrinth、CurseForge 之间切换。

- **默认免填密钥** 直接搜索名称、项目 ID，或粘贴 CurseForge 项目链接。支持按游戏版本、加载器、分类筛选和排序。可在详情选择版本并一键安装。
- **查询与下载** 默认由桌面客户端直接访问 [MCIM 公益镜像](https://github.com/mcmod-info-mirror/mcim-website-v2/blob/main/content/guide/en/platform/curseforge.md)。镜像缓存可能滞后。文件优先使用项目给出的下载地址，适用时尝试镜像备用地址，落盘前校验大小与 SHA-1。搜索词、项目编号和匹配所需的文件指纹会发往选定的数据源，不上传本地 JAR、存档或账号。
- **可选官方直连** 已有 [CurseForge 官方 API](https://docs.curseforge.com/rest-api/) 授权的开发者可以在「设置 → CurseForge → 高级选项」中验证并保存密钥。Windows DPAPI 以当前用户身份加密保存。也可使用环境变量 COTTONAP_CURSEFORGE_API_KEY（兼容 GLASSAIL_CURSEFORGE_API_KEY 和 GROVE_CURSEFORGE_API_KEY） 或 CURSEFORGE_API_KEY。应用内保存的密钥优先，仅发送到官方 API 和指定的 edge.forgecdn.net 文件地址。不要将密钥放入源码、聊天或共享包。普通玩家可跳过这一项。
- **前置** 安装时解析必需依赖、检测已装版本和冲突，按清单确认后一起下载安装。模组详情里的「检查并补齐前置」支持切换来源。也可勾选多个文件，点「补齐前置」优先核对已记录的 CurseForge 文件编号，来源未知或内容变动时再用指纹批量匹配，复核 SHA-1，合并共用前置。未匹配的文件需要取消勾选后重试。仅依据平台声明进行解析，不能覆盖作者未填写的依赖或复杂版本范围。
- **整合包** 选择客户端版本「下载并安装」，或导入含根目录 manifest.json 的 CurseForge ZIP。按指定项目及文件编号批量下载必需文件，校验后应用 overrides，并创建独立实例。导入清单需要联网，无需自行申请密钥。
- **手动文件** 对禁止第三方下载或未给出可用地址的文件，安装清单或「下载任务」会提供官网链接。请把从官网下载的文件按原名放在「手动文件目录」CottonapData/CurseForge，再次检查或重新安装。校验失败会保留原实例。

## 自动配置与动态内存

「设置」中的自动分配默认开启。Cottonap 按游戏所需 Java 版本、加载器、当前预设已启用的模组数估算堆内存。由此版本安装的 CurseForge 整合包会参考清单中合理的 recommendedRam。启动前重新读取本机物理内存和可用内存，预留系统及非堆空间，计算初始内存和最大内存。自动上限范围为 1 至 16 GB。

首页显示预计上限，设置页定期刷新可用内存，任务记录显示本次实际启动上限。Java 在运行中按需使用堆内存，上限在下次启动时重新计算。该值是经验估算，游戏进程的总内存还包括渲染及其他非堆分配。内存紧张时建议先关闭其他大程序。

升级时保留旧的手动内存值。关闭「自动分配」并保存即可对所有实例使用手动上限。Java 默认按实例匹配，未找到时根据游戏版本清单准备运行时。若已指定自定义 Java，清空自定义路径并保存即可恢复自动匹配。

### 开启光影时自动清理内存

每次计划回收前会尝试读取本次游戏的 JVM 性能计数器。若 5 秒内已回收则跳过，识别到已启用的内存优化模组后窗口延长至 10 秒。计数器不可用时保留原有冷却。跳过时间与原因显示在「下载任务」。

在「设置 → 内存与光影」中默认开启。手动设置最大内存时也可以使用。从 Cottonap 启动游戏，保持启动器运行或最小化。在「下载任务」中查看该游戏的清理状态、时间、次数和 Java 已用堆内存的前后读数。关闭选项并保存可停止当前监测，重新开启后下次启动生效。

- 通过当前游戏新写入的渲染日志和光影配置识别开启、切换和关闭。支持 Iris，兼容 Oculus 和 OptiFine 的常用配置格式。旧日志、聊天内容和单独的维度切换不会触发清理。
- 开启或切换光影后等待约 10 秒，启动后前 35 秒不清理。连续操作会合并，两次回收至少间隔 60 秒，关闭光影会撤销尚未执行的清理。
- 使用光影时，系统可用内存连续 20 秒低于物理内存的 10% 和 2 GB 中较小的值，且距前次清理满 3 分钟，才会追加一次回收。持续处于同一次内存紧张状态不会重复触发。
- 使用当前游戏 Java 目录下的 [jcmd](https://docs.oracle.com/en/java/javase/21/docs/specs/man/jcmd.html) 请求回收。适用于带 jcmd 的 Java 17+ HotSpot G1 环境。工具缺失、使用其他收集器或诊断被禁用时会跳过。需要时可切回自动匹配 Java。
- 回收范围仅限本次由 Cottonap 启动的游戏 JVM 中可回收的对象。不会关闭其他程序、清空系统缓存或释放仍在使用的显存。堆占用会随游戏负载变化，读数不等于系统可用内存的增加量。并发回收仍可能有短暂停顿。

### 光影显存自动清理

等待渲染器就绪后再发出检查。若上次显存组件返回零个闲置缓冲区，3 分钟内不再做常规检查。启用显存优化模组时延长至 5 分钟。显存紧张时仍执行压力判断。

在「设置 → 内存与光影」中单独开关，默认开启。保存后从 Cottonap 启动游戏，保留启动器运行。进入「下载任务」可查看游戏进程的专用和共享显存、所在显卡的整体占用，以及最近一次空闲缓存清理的结果。

- Windows x64 下使用 DXGI 获取适配器容量，通过 GPU 性能计数器按进程编号和适配器标识匹配游戏。多显卡时显示该游戏显存分配最多的适配器。无需指定显卡品牌或安装额外厂商工具。计数器不可用时不猜测占用。
- 游戏需要 Java 21+ 和具有可回收缓冲池的 Sodium。支持带 Fabric API 的 Fabric，以及使用 FML 4 的 NeoForge。启动器检查已启用的模组和接口特征，兼容时才通过加载器的附加模组参数挂载 Cottonap VRAM。组件只随本次启动加载，游戏 mods 文件夹、预设和光影配置不变。若整合包限制额外客户端模组，可以关闭此选项后重新启动。
- 开启或切换光影后等待加载稳定，每次清理至少相隔 60 秒。系统报告的整卡专用显存达到 90% 并持续 20 秒时，如果游戏也在使用这张卡的专用显存，且距上次清理已过 3 分钟，会追加一次。回落到 80% 以下才重置压力状态。小于 1 GiB 的专用容量及缺失读数不会触发压力清理。
- 组件在渲染线程中通过 Sodium 的分配器取回空闲缓冲区，核对对象身份和缓存计数后调用其删除接口。该接口依赖 Sodium 内部实现，版本不匹配时停止清理。缺少支持时仅监测。不会改动 Ultra 设置、清除活动贴图、重置驱动或结束其他程序。
- 显示的释放量来自已删除缓冲区的大小。驱动可能保留分配，整卡统计还受其他进程影响。没有闲置缓存时会显示零。如果正在使用的纹理、阴影和几何数据本身已接近显存上限，这项功能不能保证降低占用。

## 第一次启动

1. 程序依次检查自身目录、上一级目录和 Windows 漫游应用数据里的 .minecraft。也可以在「设置」选择含 versions 的目录。
2. 在「设置」填写原来的离线昵称。默认昵称为 Player。加载已有世界时，账号和 UUID 不同可能导致背包、位置及进度不同。进入重要存档前先备份。
3. 在「游戏主页」选择实例并启动。游戏进程启动后仍需等待游戏加载完成。
4. 新建实例时可填加载器版本，留空自动选择。新实例与下载的整合包在首次启动时准备游戏文件，也可在实例右侧的更多菜单中提前准备或修复。支持自动选择 Java，允许指定 java.exe 或 javaw.exe。

### 账号

默认使用离线账号。Microsoft 登录为可选功能，需要自己提供获准使用 Minecraft API 的公共客户端应用 ID，桌面回调配置为 http://localhost。系统浏览器负责登录，启动器通过本地临时端口接收授权结果。会话信息仅存于进程内，退出后需重新登录。程序不会读取 PCL 的账号、令牌或登录脚本。未使用真实 Microsoft 账号验收。

## 模组与预设

- 「探索模组」默认按当前实例的游戏版本和加载器查询 Modrinth 或 CurseForge，可选版本、搜索项目、按类型筛选和排序。点击项目查看递归解析的安装清单，确认后下载所选模组和必需前置。仅安装可信的模组和整合包，它们能在游戏中执行代码。
- 「模组管理」中可按文件名、模组 ID 和名称查找。点击分类修改标签，勾选后批量启停或分类。自动分类使用名称和文件名规则，可手动修正。
- 点击模组查看详情。选择「检查并补齐前置」时，Modrinth 使用 SHA-1 匹配，CurseForge 使用来源编号或文件指纹匹配。平台未收录的文件、作者未声明的依赖及复杂的跨加载器兼容关系需要手动处理。内嵌库检测与缺失提示供参考，无法保证所有模组组合都兼容。
- 在「模组管理」顶部复制当前预设，再做调整。也可以使用旁边的管理按钮创建空白预设、重命名和删除非当前预设。首页启动按钮旁可切换预设。预设按实例记录启用的文件名，共用该实例的配置和存档。需要隔离存档时请新建实例。
- 切换预设和启停模组会实际重命名 mods 中的文件。外部版本使用 .jar.ban，Cottonap 实例使用 .jar.disabled。安装同一模组 ID 的新版本时会保留旧文件并停用旧版。移出模组会从所有预设中移除该条目，原文件放入实例下的 Grove-Removed。请勿同时通过多个启动器修改同一实例。
- 外部游戏目录按版本隔离，每个 versions 下的版本文件夹作为游戏目录。使用共享根目录存档和 mods 的安装请先确认目录布局。原启动器负责外部实例的运行库修复。

## 整合包和数据

「整合包」也支持 Modrinth 搜索和本地 .mrpack 导入。每个整合包单独建立实例，按清单校验必需文件，跳过仅服务端及可选文件，依次应用 overrides 和 client-overrides。非允许来源、格式异常或校验失败会终止导入。

独立安装的 CottonapData 在程序旁边。升级时以实际沿用的数据目录为准。settings.json 保存设置，presets 保存预设，instances 下是新实例及其 game 目录，runtime 是独立的共享游戏运行库，logs 存放启动及安装日志。更新程序时保留 CottonapData。下载任务按单任务执行，可在「下载任务」查看进度和取消。部分第三方安装步骤需要等到当前操作结束才能响应取消。

## 开发与验证

构建 Windows x64 版需要 Python 3.12、Node.js 22、PowerShell 7 和 JDK 21 或更新版本，确保 javac 在 PATH 中。显存组件从官方 Maven 仓库下载编译依赖并校验 SHA-256，构建无需本地 Minecraft 安装。首次运行构建脚本会安装本项目的依赖。输出在 dist/Cottonap。实际使用时请将 Cottonap 文件夹复制到 dist 外，避免下一次构建覆盖。

```powershell
.\build.ps1 -Setup
.\.venv\Scripts\python.exe -m pytest -q
npm test --prefix ui -- --memory
.\.venv\Scripts\python.exe release.py
.\.venv\Scripts\python.exe main.py
```

## GitHub 发布

release.py 仅收录明确列出的源文件及干净的 Windows 构建输出。Windows build 工作流会在拉取请求、版本标签和手动触发时运行。稳定版标签使用 vX.Y.Z，Windows 便携包命名为 Cottonap-X.Y.Z-win64.zip，供更新检查识别。请勿上传游戏目录、个人配置、令牌和开发者密钥。

可选的显卡测试需要已安装游戏的依赖目录、匹配的 Sodium 版本和 OpenGL 环境。执行 python -m tests.gpu_live --help 查看参数。测试会创建不可见的 OpenGL 上下文，检查回收空闲缓冲区后在用缓冲区是否保持有效。

可选的联网测试要求本机存在按版本隔离的测试环境、Java 21 和 Edge。测试通过临时目录或源码下专用的 .test-local 目录运行。运行游戏测试会启动独立的 Java 进程，并在记录渲染初始化后结束这些测试进程。

```powershell
npm test --prefix ui
npm test --prefix ui -- --memory
npm test --prefix ui -- --dictionary
Push-Location ui
node cf-smoke.mjs
node cf-smoke.mjs --fixtures
node optimize-smoke.mjs
node feature-smoke.mjs
Pop-Location
.\.venv\Scripts\python.exe -m tests.live
.\.venv\Scripts\python.exe -m tests.shader_live
.\.venv\Scripts\python.exe -m tests.neo
.\.venv\Scripts\python.exe -m tests.start_game
.\.venv\Scripts\python.exe -m tests.start_game --neo
```

本版实测重点为 Minecraft 1.21.1、NeoForge 21.1.269 和 Fabric 0.18.4。Forge 与 Quilt 通过启动库接入，未完成游戏实测。版本选择器列出的游戏正式版不代表对应加载器都支持。安装期间请保持网络畅通。免密钥路径已联网验证 Waystones、Balm 的安装与前置补齐、重命名的 JEI 文件指纹匹配、Automojomodpack 的 6 个清单文件，以及整合包缺少受限文件时的手动下载提示。官方密钥路径使用模拟响应测试。

## 项目参考

中文检索和项目匹配思路参考 PCL 的 [ResourceSearcher](https://github.com/Meloong-Git/PCL/blob/main/Plain%20Craft%20Launcher%202/Modules/Resource/ResourceSearcher.vb) 及 [WikiEntry](https://github.com/Meloong-Git/PCL/blob/main/PCLCS/Resource/WikiEntry.cs)。上述名称资料归原权利人所有。资料来源和客户端同步方式见“中文词库自动更新”。棉眠由第三方独立开发，与 MC 百科、PCL 和 HMCL 无隶属关系。简介译文使用 [MCIM Translate](https://github.com/mcmod-info-mirror/mcim-translate)。[BMCLAPI](https://bmclapidoc.bangbang93.com/) 与 [MCIM](https://www.mcimirror.top/) 为第三方服务。主视觉和图标说明见 ui/scenery.md。

多实例组织参考 [Prism Launcher](https://github.com/PrismLauncher/PrismLauncher)。下载中心使用 Modrinth 的[项目搜索](https://docs.modrinth.com/api/operations/searchprojects/)与[版本及依赖清单](https://docs.modrinth.com/api/operations/getprojectversions/)。游戏命令与部分加载器安装使用 [minecraft-launcher-lib](https://minecraft-launcher-lib.readthedocs.io/en/stable/tutorial/install_mod_loader.html)。第三方组件声明见便携版 ThirdPartyNotices.txt。

Cottonap 为独立第三方项目，与 Mojang、Microsoft、Modrinth 及 Prism Launcher 无隶属关系。便携包包含 Cottonap 自建的客户端显存组件，不含游戏本体、第三方模组、整合包或玩家数据。
