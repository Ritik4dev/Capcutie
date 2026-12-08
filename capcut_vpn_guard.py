"""Automatic Proton VPN controller tied to CapCut Desktop lifecycle.

Watches for CapCut.exe:
  - When CapCut starts: launches Proton VPN, clicks Connect / Quick Connect via
    Windows UI Automation if not already connected, and minimizes Proton VPN.
  - When CapCut stays closed past the grace period (8s, so quick draft reloads
    don't drop the VPN): clicks Disconnect cleanly and closes ProtonVPN.Client.exe.
"""

from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes
import logging
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG_FILE = ROOT / "work" / "vpn_guard.log"
STATE_FILE = ROOT / "work" / "vpn_guard_state.json"
DOCK_SCRIPT = ROOT / "capcut_studio_dock.py"
PYTHONW_EXE = ROOT / ".venv" / "Scripts" / "pythonw.exe"
PROTON_LAUNCHER = Path(r"C:\Program Files\Proton\VPN\ProtonVPN.Launcher.exe")
PROTON_CLIENT_LOG = Path.home() / "AppData" / "Local" / "Proton" / "Proton VPN" / "Logs" / "client-logs.txt"
_MUTEX_HANDLE: int | None = None


def setup_logging() -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    handlers: list[logging.Handler] = [logging.FileHandler(LOG_FILE, encoding="utf-8")]
    if sys.stdout is not None:
        handlers.append(logging.StreamHandler(sys.stdout))
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=handlers,
    )


def acquire_single_instance_mutex() -> bool:
    """Prevent duplicate background watchers with safe HANDLE and GetLastError check."""
    global _MUTEX_HANDLE
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.argtypes = [ctypes.wintypes.LPVOID, ctypes.wintypes.BOOL, ctypes.wintypes.LPCWSTR]
    k32.CreateMutexW.restype = ctypes.wintypes.HANDLE
    k32.CloseHandle.argtypes = [ctypes.wintypes.HANDLE]
    k32.CloseHandle.restype = ctypes.wintypes.BOOL

    handle = k32.CreateMutexW(None, False, "Local\\CapCutProtonVPNGuardMutex")
    err = ctypes.get_last_error()
    if not handle:
        logging.warning("CreateMutexW failed (err=%s); continuing.", err)
        return True
    ERROR_ALREADY_EXISTS = 183
    if err == ERROR_ALREADY_EXISTS:
        k32.CloseHandle(handle)
        return False
    _MUTEX_HANDLE = handle
    return True


def _get_pids_by_exe(exe_name: str) -> set[int]:
    proc = subprocess.run(
        ["tasklist", "/FI", f"IMAGENAME eq {exe_name}", "/FO", "CSV", "/NH"],
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    pids: set[int] = set()
    for line in (proc.stdout or "").splitlines():
        parts = [p.strip().strip('"') for p in line.split(",")]
        if len(parts) >= 2 and parts[0].lower() == exe_name.lower():
            try:
                pids.add(int(parts[1]))
            except ValueError:
                pass
    return pids


def is_process_running(exe_name: str) -> bool:
    return bool(_get_pids_by_exe(exe_name))


def _restore_if_minimized(win) -> None:
    try:
        hwnd = int(win.NativeWindowHandle or 0)
        if hwnd:
            user32 = ctypes.windll.user32
            if user32.IsIconic(hwnd):
                user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                return
    except Exception:
        pass
    try:
        win.Restore()
    except Exception:
        pass


def _find_proton_window(timeout_sec: float = 20.0):
    """Locate the Proton VPN UIA WindowControl verified by ProtonVPN.Client.exe PID."""
    import uiautomation as auto

    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        proton_pids = _get_pids_by_exe("ProtonVPN.Client.exe")
        if proton_pids:
            try:
                children = auto.GetRootControl().GetChildren()
            except Exception:
                children = []
            for win in children:
                try:
                    pid = int(win.ProcessId or 0)
                    if pid not in proton_pids:
                        continue
                    name = (win.Name or "").strip().lower()
                    if "proton" in name:
                        _restore_if_minimized(win)
                        return win
                except Exception:
                    continue
        time.sleep(0.6)
    return None


def _matches_button_label(label: str, targets: tuple[str, ...]) -> bool:
    norm = " ".join(label.strip().lower().split())
    if not norm:
        return False
    for tgt in targets:
        if norm == tgt or norm.startswith(f"{tgt} "):
            return True
    return False


def _click_button_matching(win, targets: tuple[str, ...]) -> str | None:
    """Walk UIA descendants of win and invoke the first matching enabled ButtonControl."""
    import uiautomation as auto

    queue = [win]
    visited = 0
    while queue and visited < 1500:
        ctrl = queue.pop(0)
        visited += 1
        try:
            if ctrl.ControlType == auto.ControlType.ButtonControl:
                label = ctrl.Name or ""
                if _matches_button_label(label, targets) and ctrl.IsEnabled:
                    try:
                        ctrl.GetInvokePattern().Invoke()
                    except Exception:
                        ctrl.Click(simulateMove=False)
                    return label.strip()
            queue.extend(ctrl.GetChildren())
        except Exception:
            continue
    return None


def _minimize_window(win) -> None:
    try:
        win.Minimize()
    except Exception:
        pass


def is_proton_vpn_connected() -> bool:
    """Return True when Proton VPN's WinTUN tunnel IP (10.2.0.2) or client log shows Connected."""
    if not is_process_running("ProtonVPN.Client.exe"):
        return False
    try:
        proc = subprocess.run(
            ["ipconfig"],
            capture_output=True,
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=False,
        )
        out = proc.stdout or ""
        if "10.2.0." in out and ("proton" in out.lower() or "wintun" in out.lower() or "wireguard" in out.lower()):
            return True
    except Exception:
        pass
    try:
        if PROTON_CLIENT_LOG.exists():
            tail = PROTON_CLIENT_LOG.read_text(encoding="utf-8", errors="ignore").splitlines()[-80:]
            for line in reversed(tail):
                low = line.lower()
                if "status updated to connected." in low:
                    return True
                if "status updated to disconnected." in low:
                    return False
    except Exception:
        pass
    return False


def turn_on_proton_vpn(timeout_sec: float = 35.0) -> str:
    """Launch Proton VPN if needed and wait up to timeout_sec until connected.

    Returns one of: 'connected_by_guard', 'already_connected', 'failed'.
    """
    if not PROTON_LAUNCHER.exists():
        logging.warning("ProtonVPN.Launcher.exe not found at %s", PROTON_LAUNCHER)
        return "failed"

    if is_proton_vpn_connected():
        logging.info("Proton VPN is already connected.")
        return "already_connected"

    was_client_open = is_process_running("ProtonVPN.Client.exe")
    logging.info("Starting/waking Proton VPN and waiting for tunnel connection...")
    subprocess.Popen(
        [str(PROTON_LAUNCHER)],
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        start_new_session=True,
    )

    import uiautomation as auto

    clicked_connect = False
    deadline = time.time() + timeout_sec
    with auto.UIAutomationInitializerInThread():
        while time.time() < deadline:
            if is_proton_vpn_connected():
                logging.info("Proton VPN tunnel established.")
                return "connected_by_guard" if (clicked_connect or not was_client_open) else "already_connected"

            win = _find_proton_window(timeout_sec=1.5)
            if win:
                if _has_button(win, ("disconnect",)):
                    _minimize_window(win)
                    logging.info("Proton VPN reports connected/connecting via UIA.")
                    return "already_connected" if not clicked_connect and was_client_open else "connected_by_guard"
                if not clicked_connect:
                    btn_name = _click_button_matching(win, ("quick connect", "connect"))
                    if btn_name:
                        clicked_connect = True
                        logging.info("Clicked Proton VPN button: '%s'", btn_name)
                _minimize_window(win)
            time.sleep(0.8)

    if is_proton_vpn_connected():
        return "connected_by_guard" if (clicked_connect or not was_client_open) else "already_connected"
    logging.warning("Proton VPN tunnel did not report connected within %.0fs.", timeout_sec)
    return "failed"


def _has_button(win, targets: tuple[str, ...]) -> bool:
    import uiautomation as auto

    queue = [win]
    visited = 0
    while queue and visited < 1500:
        ctrl = queue.pop(0)
        visited += 1
        try:
            if ctrl.ControlType == auto.ControlType.ButtonControl:
                if _matches_button_label(ctrl.Name or "", targets):
                    return True
            queue.extend(ctrl.GetChildren())
        except Exception:
            continue
    return False


def turn_off_proton_vpn() -> None:
    """Disconnect cleanly via UIA if connected, then close ProtonVPN.Client.exe."""
    if not is_process_running("ProtonVPN.Client.exe"):
        logging.info("ProtonVPN.Client.exe is already closed.")
        return

    logging.info("CapCut exited — disconnecting and closing Proton VPN...")
    if PROTON_LAUNCHER.exists():
        subprocess.Popen(
            [str(PROTON_LAUNCHER)],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            start_new_session=True,
        )

    import uiautomation as auto

    with auto.UIAutomationInitializerInThread():
        win = _find_proton_window(timeout_sec=12.0)
        if win:
            deadline = time.time() + 4.0
            while time.time() < deadline:
                if _has_button(win, ("disconnect", "cancel", "quick connect", "connect")):
                    break
                time.sleep(0.4)
            clicked = _click_button_matching(win, ("disconnect", "cancel"))
            if clicked:
                logging.info("Clicked Proton VPN button: '%s' — waiting for clean tunnel close.", clicked)
                time.sleep(2.5)

    subprocess.run(
        ["taskkill", "/IM", "ProtonVPN.Client.exe"],
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    time.sleep(1.0)
    if is_process_running("ProtonVPN.Client.exe"):
        subprocess.run(
            ["taskkill", "/F", "/IM", "ProtonVPN.Client.exe"],
            capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=False,
        )
    logging.info("Proton VPN closed.")


def ensure_studio_dock_running() -> None:
    """Launch (or bring to front) CapCut Studio Dock alongside CapCut."""
    if not DOCK_SCRIPT.exists():
        return
    py_exe = PYTHONW_EXE if PYTHONW_EXE.exists() else Path(sys.executable)
    try:
        subprocess.Popen(
            [str(py_exe), str(DOCK_SCRIPT)],
            cwd=str(ROOT),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            start_new_session=True,
        )
        logging.info("Ensured CapCut Studio Dock is running/visible.")
    except Exception as exc:
        logging.warning("Could not start CapCut Studio Dock: %s", exc)


def _save_guard_state(activated: bool) -> None:
    try:
        import json
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps({"vpn_activated_by_guard": activated, "ts": time.time()}), encoding="utf-8")
    except Exception:
        pass


def _consume_guard_state() -> bool:
    try:
        import json
        if STATE_FILE.exists():
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            STATE_FILE.unlink(missing_ok=True)
            if (time.time() - float(data.get("ts", 0))) < 120.0:
                return bool(data.get("vpn_activated_by_guard", False))
    except Exception:
        pass
    return False


def prepare_vpn_before_capcut(settle_sec: float = 7.0, timeout_sec: float = 35.0) -> str:
    """Establish Proton VPN first, wait settle_sec (5-10s) for stability, then signal ready."""
    print("[VPN] Starting Proton VPN and waiting for connection...", flush=True)
    status = turn_on_proton_vpn(timeout_sec=timeout_sec)
    activated = (status == "connected_by_guard")
    _save_guard_state(activated)
    if status == "failed":
        print(f"[VPN] Still initializing — waiting {settle_sec:.0f}s before starting CapCut...", flush=True)
    else:
        print(f"[VPN] Status: {status}. Letting tunnel settle for {settle_sec:.0f}s before launching CapCut...", flush=True)
    if settle_sec > 0:
        time.sleep(settle_sec)
    return status


def watch_loop(poll_sec: float = 2.0, exit_grace_sec: float = 8.0, auto_dock: bool = True) -> None:
    """Monitor CapCut.exe and toggle Proton VPN + Studio Dock automatically."""
    logging.info("CapCut <-> Proton VPN guard started (poll=%.1fs, grace=%.1fs, auto_dock=%s).", poll_sec, exit_grace_sec, auto_dock)
    vpn_activated_by_guard = _consume_guard_state()
    capcut_was_running = False
    closed_since: float | None = None

    while True:
        try:
            running = is_process_running("CapCut.exe")

            if running:
                closed_since = None
                if not capcut_was_running:
                    capcut_was_running = True
                    if auto_dock:
                        ensure_studio_dock_running()
                    status = turn_on_proton_vpn()
                    if status == "connected_by_guard":
                        vpn_activated_by_guard = True
            else:
                if capcut_was_running:
                    if closed_since is None:
                        closed_since = time.time()
                    elif (time.time() - closed_since) >= exit_grace_sec:
                        capcut_was_running = False
                        closed_since = None
                        if vpn_activated_by_guard:
                            turn_off_proton_vpn()
                            vpn_activated_by_guard = False
        except Exception:
            logging.error("Watcher iteration error:\n%s", traceback.format_exc())

        time.sleep(poll_sec)


def main() -> None:
    p = argparse.ArgumentParser(description="Auto-toggle Proton VPN & Studio Dock when CapCut runs/exits.")
    p.add_argument("--poll", type=float, default=2.0, help="Polling interval in seconds")
    p.add_argument("--grace", type=float, default=8.0, help="Seconds after CapCut exits before closing VPN")
    p.add_argument("--no-dock", action="store_true", help="Do not auto-launch CapCut Studio Dock")
    p.add_argument("--prepare-launch", action="store_true", help="Connect Proton VPN and settle before launching CapCut")
    p.add_argument("--settle", type=float, default=7.0, help="Seconds to let VPN settle before launching CapCut")
    p.add_argument("--status", action="store_true", help="Print CapCut/Proton VPN status and exit")
    args = p.parse_args()

    setup_logging()
    if args.status:
        print("CapCut.exe running:", is_process_running("CapCut.exe"))
        print("ProtonVPN.Client.exe running:", is_process_running("ProtonVPN.Client.exe"))
        print("Proton VPN connected:", is_proton_vpn_connected())
        print("Launcher exists:", PROTON_LAUNCHER.exists())
        print("Studio Dock script exists:", DOCK_SCRIPT.exists())
        return

    if args.prepare_launch:
        prepare_vpn_before_capcut(settle_sec=args.settle)
        return

    if not acquire_single_instance_mutex():
        logging.info("CapCut Proton VPN guard is already running.")
        return

    watch_loop(poll_sec=args.poll, exit_grace_sec=args.grace, auto_dock=not args.no_dock)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8") as fh:
            fh.write(traceback.format_exc() + "\n")
        raise
