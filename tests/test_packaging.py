"""冻结形态（PyInstaller onefile）适配的行为验证。

设计依据: docs/specs/2026-12-29-standalone-cli-packaging-design.md §5、§10。
冻结探测统一是 getattr(sys, "frozen", False)，本文件用 _Frozen 注入
sys.frozen 打分支，不依赖真实二进制（真实产物的验证在 CI 烟雾 + 人工
验收清单，见 PACKAGING.md）。
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _common  # noqa: E402  先注入路径、设环境，再 import scripts 下的模块

TMP = _common.init_data_dir("asshcli-packaging-")

from _common import check, finish  # noqa: E402


@contextmanager
def _frozen():
    """注入 sys.frozen = True，退出时恢复原状（PyInstaller 约定属性）。"""
    missing = object()
    old = getattr(sys, "frozen", missing)
    sys.frozen = True
    try:
        yield
    finally:
        if old is missing:
            del sys.frozen
        else:
            sys.frozen = old


def test_runtime_ensure_frozen_noop() -> None:
    """冻结时 ensure() 必须早退：不碰 venv 路径、不做依赖探测。

    用「venv 路径函数一旦被调用就爆炸」来证明整条自举链路不可达。
    """
    from lib import paths, runtime

    orig = paths.venv_python

    def _boom():
        raise AssertionError("冻结形态不应探测 venv 路径")

    paths.venv_python = _boom
    try:
        with _frozen():
            runtime.ensure()  # 不抛、不 exec、不触网
    finally:
        paths.venv_python = orig
    _common.check("ensure 冻结早退（venv 探测不可达）", True)


def test_console_target_frozen() -> None:
    """冻结时向导目标是 (exe 自身, None)；非冻结时保持现状。"""
    import console_setup  # noqa: F401  证明模块在 sys.path 可达
    from lib import console

    with _frozen():
        wizard_py, wizard_script = console._console_target()
    _common.check("冻结向导用 exe 自身", wizard_py == sys.executable)
    _common.check("冻结无脚本文件", wizard_script is None)

    wizard_py, wizard_script = console._console_target()
    _common.check("非冻结解释器不变", wizard_py == sys.executable)
    _common.check("非冻结仍指 console_setup.py",
                  wizard_script is not None and wizard_script.name == "console_setup.py")


def test_write_cmd_frozen_dispatch() -> None:
    """launcher.write_cmd 在 script=None 时生成 --console-task 调用，
    且参数顺序与 console_setup.main 的 argv 期待完全一致。"""
    from lib import launcher

    work = TMP / "cmd-test"
    cmd_file = launcher.write_cmd(
        work, sys.executable, None, "ping",
        Path("payload.json"), Path("result.json"), Path("pid.json"),
        TMP / "console.log", TMP,
    )
    text = cmd_file.read_text(encoding="utf-8")
    _common.check("cmd 含 --console-task", "--console-task" in text)
    # console_setup.main 读 argv[1]=task argv[2]=payload argv[3]=result argv[4]=pid argv[5]=datadir
    expect = ('"--console-task" "ping" "payload.json" "result.json" '
              '"pid.json"')
    _common.check("参数顺序与 console_setup.main 对齐", expect in text, text)

    # 对照：script 形态保持原样
    cmd_file = launcher.write_cmd(
        work, sys.executable, Path("/x/console_setup.py"), "ping",
        Path("payload.json"), Path("result.json"), Path("pid.json"),
        TMP / "console.log", TMP,
    )
    text = cmd_file.read_text(encoding="utf-8")
    _common.check("非冻结 cmd 仍指脚本文件", "console_setup.py" in text)


def test_manual_cmd_frozen() -> None:
    """冻结时 hint 文案指引 `asshcli <子命令>` 而非 python 脚本路径。"""
    import asshcli as cli

    with _frozen():
        _common.check("冻结 hint 用命令本身", cli._manual_cmd("config") == "asshcli config")
        _common.check("冻结 hint 用命令本身(setup)", cli._manual_cmd("setup") == "asshcli setup")


def test_console_task_dispatch_ping() -> None:
    """--console-task 分发：经 main() 转发到 console_setup.main，
    用 ping 任务（无窗口交互）验证参数链路完整。

    断言走磁盘回传文件而非 stdout：console_setup._bind_console 会把
    流重绑到窗口自己的控制台（CONIN$/CONOUT$），管道输出被接管——
    这正是真实链路的设计行为，测试只能以落盘结果为准。"""
    import asshcli as cli

    work = TMP / "dispatch-test"
    work.mkdir(exist_ok=True)
    payload = work / "payload.json"
    payload.write_text("{}", encoding="utf-8")
    result_file = work / "result.json"
    pid_file = work / "pid.json"

    # console_setup.main 读 sys.argv（非参数），注入后调用；
    # redirect 兜住 _bind_console 的流重绑，退出时恢复原 stdout
    argv_backup = sys.argv
    sys.argv = ["asshcli", "ping", str(payload), str(result_file),
                str(pid_file), str(TMP)]
    with contextlib.redirect_stdout(io.StringIO()), \
            contextlib.redirect_stderr(io.StringIO()):
        try:
            code = cli.main(["--console-task", "ping", str(payload),
                             str(result_file), str(pid_file), str(TMP)])
        finally:
            sys.argv = argv_backup
    _common.check("ping 任务退出码 0", code == 0, str(code))
    ok = False
    try:
        detail = json.loads(result_file.read_text(encoding="utf-8"))
        ok = detail.get("status") == "ok"
    except Exception:
        pass
    _common.check("ping 回传结果文件", ok)


def test_cmd_setup_frozen_noop() -> None:
    """冻结时 manage setup 无事可做、退出码 0（评审结论 §11-4）。"""
    import asshcli as cli

    with _frozen():
        code, _out, _err = _common.run_cli(["manage", "setup"])
    _common.check("冻结 setup 返回 0", code == 0, str(code))


def main() -> int:
    test_runtime_ensure_frozen_noop()
    test_console_target_frozen()
    test_write_cmd_frozen_dispatch()
    test_manual_cmd_frozen()
    test_console_task_dispatch_ping()
    test_cmd_setup_frozen_noop()
    return finish()


if __name__ == "__main__":
    sys.exit(main())
