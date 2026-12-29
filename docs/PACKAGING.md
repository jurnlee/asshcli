# PACKAGING —— 单文件可执行 CLI 的构建与分发手册

> 设计依据：`docs/specs/2026-12-29-standalone-cli-packaging-design.md`（已批准）。
> 宪法关系：单文件 CLI 是**安装方式**不是新分发形态——同一入口、同一协议、同一数据目录。

## 1. 渠道总览与用户体验

| 渠道 | 状态 | 用户命令 |
|---|---|---|
| GitHub Releases | ✅ 自动（tag 触发） | 下载对应平台二进制放进 PATH |
| winget | 首次手动提 PR，之后自动化 | `winget install <包标识符>` |
| scoop | 自建 bucket | `scoop bucket add <bucket>` → `scoop install asshcli` |
| Homebrew | 自建 tap | `brew tap <owner>/asshcli` → `brew install asshcli` |
| deb / rpm | ✅ 自动（附 Release） | `sudo apt install ./asshcli_*_amd64.deb` |
| apt / dnf 仓库 | 二期 | — |
| PyPI（`uv tool install` / `pipx`） | **二期**，绑定源码级包化迁移（设计 §4.2） | — |

## 2. 产物矩阵（每次 Release 附带）

| 产物 | 平台 | 用途 |
|---|---|---|
| `asshcli-windows-x86_64.exe` | Windows 10+ | 直装 |
| `asshcli-windows-x86_64.zip` | Windows 10+ | scoop 源 / 便携分发（**exe + SKILL.md**） |
| `asshcli-linux-x86_64` | glibc ≥ 2.35（ubuntu 22.04 基线） | 直装 / brew on Linux |
| `asshcli-macos-x86_64` / `asshcli-macos-aarch64` | macOS 12+（Intel / Apple Silicon） | 直装 / tap |
| `asshcli_<ver>_amd64.deb` / `asshcli-<ver>.x86_64.rpm` | Linux | 本地包安装 |
| `SHA256SUMS`（各产物 `.sha256`） | — | 清单哈希源 |

## 3. 本地构建

```bash
# 任何平台，仓库根目录执行（Python ≥3.9，建议 3.12）
python -m pip install . pyinstaller
python -m PyInstaller packaging/asshcli.spec --noconfirm --distpath dist --workpath build/pyi
# 产物：dist/asshcli(.exe)，三平台同一份 spec
```

烟雾验证（冻结路径真在产物里生效，不是只在测试里）：

```bash
export ASSHCLI_TEST_MODE=1 ASSHCLI_DATA_DIR=$(mktemp -d)
./dist/asshcli --version          # → asshcli <版本>（单源 __version__）
./dist/asshcli list               # 正常枚举，hint 文案为 `asshcli config`（冻结分支）
./dist/asshcli status             # 版本行 + 数据目录
./dist/asshcli manage setup       # → 「单文件版已内置运行环境，无需 setup」
# 向导分发链路（真实冻结形态的关键路径）：
W=$(mktemp -d); echo '{}' > "$W/p.json"
./dist/asshcli --console-task ping "$W/p.json" "$W/r.json" "$W/pid.json" "$ASSHCLI_DATA_DIR"
cat "$W/r.json"                   # → {"status": "ok"}
```

窗口链路（仅 Windows 桌面，人工验证）：`./dist/asshcli.exe config` 应弹出独立控制台窗口（经 explorer 拉起，脱离作业对象——launcher.py 的设计在冻结形态不变）。

## 4. 发布流程

> **v1.0.0 实录（2026-12-29）**：GitHub macOS runner 容量不足导致 macos 双架构 job
> 排队超时，CI 的 release job（needs: build 全绿才跑）被卡住。当时做法：本地构建
> Windows 产物后 `gh release create v1.0.0 <资产...>` 手动发布 scoop 所需资产；
> CI 的 run 之后用 `gh run rerun --failed` 补跑 macOS，全绿后 release job 会把
> Linux/macOS 资产**补进同一个 Release**（softprops action 对已存在 Release 是更新语义）。

1. 改 `scripts/asshcli.py` 的 `__version__`（**版本单源**，pyproject 与 CI 都从这读）；
2. 提交后打 tag：`git tag v<版本> && git push origin v<版本>`；
3. CI（`.github/workflows/release.yml`）自动执行：
   - 校验 tag 与 `__version__` 一致（防漂移，不一致直接红）；
   - 三平台四产物构建（windows/linux/macos×2）+ macOS ad-hoc 签名；
   - 每个产物跑冻结烟雾（`--version` / `list`）；
   - 打 windows zip、deb/rpm（nfpm）、各产物 sha256；
   - GitHub Release 挂全部产物。
4. 发布后按 §5 更新各渠道清单（人工步骤）。

## 5. 渠道操作手册

### 5.1 winget

- **首次**：把 `packaging/winget/README.md` 里三个模板的占位符填成真实值（包标识符用 `Publisher.Product` 格式），按路径 `manifests/<首字母>/<标识符>/<版本>/` 提 PR 到 `microsoft/winget-pkgs`，哈希取 Release 里 `asshcli-windows-x86_64.zip.sha256`。
- **之后**：包入库后配置 [winget-releaser](https://github.com/microsoft/winget-github) action（`prerelease: false`，监听 release 事件），每个版本自动提 PR。
- 模板改动（如 NestedInstallerFiles 别名）须在 winget-pkgs 评审确认。

### 5.2 scoop

- bucket 仓库：[jurnlee/scoop-bucket](https://github.com/jurnlee/scoop-bucket)（通用 bucket，未来可挂更多软件），**已上线**；
- 清单在 `bucket/asshcli.json`，指向 Release 里的 `asshcli-windows-x86_64.zip`（内含 `asshcli.exe` + `SKILL.md`）；
- 用户安装：`scoop bucket add jurnlee https://github.com/jurnlee/scoop-bucket`（短格式 `scoop bucket add jurnlee` 依赖 Scoop 的仓库发现缓存，新仓库需等其收录或先用显式 URL）；
- 每次发布后更新 `version` / `hash`（哈希 = zip 的 `.sha256`；`checkver: "github"` + `autoupdate` 已配好，hash 经 autoupdate 从 zip 的 `.sha256` 资产自动提取，正常发布后无需手动改清单）；
- 2026-12-29 实测：`bucket add → install → shim → asshcli --version → status` 全链路通过，且已装的旧 `~/.asshcli/` 数据无缝接管。

### 5.3 Homebrew

- 建 tap 仓库 `<owner>/homebrew-asshcli`，把 `packaging/homebrew/asshcli.rb` 填好占位符放到 `Formula/asshcli.rb`；
- 双架构 sha256 分别取自 Release 对应 `.sha256` 文件；
- 更新版本：改 `version` + 两组 `url`/`sha256`（可后续配 CI 自动生成 formula 提交到 tap）；
- 用户侧一次性：`brew tap <owner>/asshcli`。

### 5.4 deb / rpm

CI 已自动出包。用户本地直装；**托管 apt/dnf 仓库（InRelease / repodata 挂 GitHub Pages）是二期**，届时在 CI 追加 `apt-repo` 类步骤即可，nfpm 配置不变。

### 5.5 PyPI（二期，勿提前启动）

前置：源码级包化迁移（`lib` → `asshcli/_lib`，50+ 处绝对导入改名），否则顶层 `lib` 撞名污染 site-packages。迁移完成后 pyproject 已就绪，直接 `python -m build && twine upload` 或接入 trusted publishing。

## 6. 已知预期（如实告知，不掩饰）

- **onefile 首启延迟**：自解压到临时目录，冷启约 0.5–2s，杀软扫描时可到数秒；
- **杀软误报**：未签名 onefile exe 误报率偏高。缓解：CI 公开构建 + sha256 清单；EV/Apple 证书签名在观察名单（收到真实反馈再启动）；
- **macOS 首跑**：ad-hoc 签名不解除 Gatekeeper 隔离，下载产物后执行 `xattr -d com.apple.quarantine asshcli-macos-*`；
- **Linux glibc 下限 2.35**：更老发行版走 skill 形态（`uv run`）或等二期 PyPI；
- **keyring 后端**：Linux 无桌面环境上 keyring 行为与 skill 形态完全一致（既有降级链路，打包不改变它）。

## 7. 冻结形态改变了什么（代码层速查）

| 位置 | 冻结行为 | 门禁 |
|---|---|---|
| `lib/runtime.ensure()` | 早退：无 venv、无 pip、无自举 | `getattr(sys, "frozen", False)` |
| `lib/console._console_target()` | 向导由 exe 拉起自己（`--console-task`） | 同上 |
| `lib/launcher.write_cmd(script=None)` | run.cmd 写 `"<exe>" --console-task ...` | 参数为 None |
| `asshcli.main()` 顶部 | `--console-task` 转发 `console_setup.main()` | argv 前缀 |
| `asshcli._manual_cmd()` | hint 输出 `asshcli <子命令>` | frozen 开关 |
| `asshcli.cmd_setup()` | 「已内置运行环境」直接返回 0 | frozen 开关 |

非冻结路径（skill / 源码 / `uv run`）零行为变化，由全量测试套件（含 `tests/test_packaging.py` 13 项冻结分支断言）守护。
