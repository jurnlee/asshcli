# winget 清单模板 —— 提交到 microsoft/winget-pkgs 用。
#
# 用法（见 docs/PACKAGING.md）：
#   1. 确定包标识符（Publisher.Product 格式，如 `Asshcli.Asshcli`），
#      首次提交是手动 PR，合并后可用 winget-releaser action 随版本自动提交
#   2. 把三个模板里的占位符替换为真实值，放进
#      manifests/<标识符首字母>/<标识符>/<版本>/ 三个同名文件
#      （文件名后缀分别是 .yaml / .installer.yaml / .locale.en-US.yaml）
#
# 占位符：{{PACKAGE_ID}} {{VERSION}} {{OWNER}} {{REPO}} {{SHA256_ZIP}}

# ---- <ID>.yaml（版本清单）----
PackageIdentifier: {{PACKAGE_ID}}
PackageVersion: {{VERSION}}
DefaultLocale: en-US
ManifestType: version
ManifestVersion: 1.6.0

# ---- <ID>.installer.yaml（安装清单）----
PackageIdentifier: {{PACKAGE_ID}}
PackageVersion: {{VERSION}}
Installers:
  - Architecture: x64
    InstallerUrl: https://github.com/{{OWNER}}/{{REPO}}/releases/download/v{{VERSION}}/asshcli-windows-x86_64.zip
    InstallerType: zip
    InstallerSha256: {{SHA256_ZIP}}
    NestedInstallerType: portable
    NestedInstallerFiles:
      - RelativeFilePath: asshcli.exe
        PortableCommandAlias: asshcli
    InstallerSwitches:
      Portable: {}
ManifestType: installer
ManifestVersion: 1.6.0

# ---- <ID>.locale.en-US.yaml（元数据清单）----
PackageIdentifier: {{PACKAGE_ID}}
PackageVersion: {{VERSION}}
PackageLocale: en-US
Publisher: {{PUBLISHER}}
PackageName: asshcli
PackageUrl: https://github.com/{{OWNER}}/{{REPO}}
License: MIT
ShortDescription: Single-file SSH CLI for AI agents; credentials never enter agent context.
Description: |-
  asshcli lets AI agents run commands, upload and download files on SSH hosts
  while passwords stay encrypted in a local vault and never appear in the
  agent's context, argv, or logs.
Tags:
  - ssh
  - cli
  - automation
  - security
ManifestType: defaultLocale
ManifestVersion: 1.6.0
