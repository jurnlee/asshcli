# Homebrew 二进制 formula 模板 —— 自建 tap 用。
#
# 用法（见 docs/PACKAGING.md）：
#   1. 建 tap 仓库 <owner>/homebrew-asshcli，把本文件改名 Formula/asshcli.rb
#   2. 发布 Release 后，用 SHA256SUMS 里的哈希替换各占位符
#   3. 用户：brew tap <owner>/asshcli && brew install asshcli
class Asshcli < Formula
  desc "AI 可用的 SSH 通道，密码不进入 AI 上下文"
  homepage "https://github.com/{{OWNER}}/asshcli"
  version "{{VERSION}}"
  license "MIT"

  on_macos do
    if Hardware::CPU.intel?
      url "https://github.com/{{OWNER}}/asshcli/releases/download/v{{VERSION}}/asshcli-macos-x86_64"
      sha256 "{{SHA256_MACOS_X86_64}}"
    else
      url "https://github.com/{{OWNER}}/asshcli/releases/download/v{{VERSION}}/asshcli-macos-aarch64"
      sha256 "{{SHA256_MACOS_AARCH64}}"
    end
  end

  on_linux do
    if Hardware::CPU.intel?
      url "https://github.com/{{OWNER}}/asshcli/releases/download/v{{VERSION}}/asshcli-linux-x86_64"
      sha256 "{{SHA256_LINUX_X86_64}}"
    end
  end

  # 下载物是裸二进制（url 即文件本身），按下载文件名安装并统一命名为 asshcli
  def install
    file = if OS.mac?
             Hardware::CPU.intel? ? "asshcli-macos-x86_64" : "asshcli-macos-aarch64"
           else
             "asshcli-linux-x86_64"
           end
    bin.install file => "asshcli"
  end

  test do
    assert_match(/^asshcli /, shell_output("#{bin}/asshcli --version"))
  end
end
