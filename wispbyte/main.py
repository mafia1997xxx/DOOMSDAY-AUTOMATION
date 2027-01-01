from datetime import datetime
import json
import os
import queue
import random
import shutil
import signal
import subprocess
import sys
import threading
import time
import zipfile

FULL_LOG_FILE = os.path.abspath("./full.log")
FULL_LOG_MAX_BYTES = 1024 * 1024  # 1 MB active log (~1.5 days at ~620 KB/day)
FULL_LOG_MAX_AGE_SECONDS = 2 * 24 * 60 * 60  # Prune rotated backup after 2 days
FULL_LOG_CHECK_EVERY = 50
_full_log_lock = threading.Lock()
_full_log_fh = None
_full_log_writes = 0
_stdout_is_full_log = False


def _detect_stdout_is_full_log():
    try:
        if not os.path.exists(FULL_LOG_FILE):
            return False
        st_out = os.fstat(sys.stdout.fileno())
        st_log = os.stat(FULL_LOG_FILE)
        return (st_out.st_dev, st_out.st_ino) == (st_log.st_dev, st_log.st_ino)
    except Exception:
        return False


def _prune_expired_full_log_backup(now=None):
    backup = FULL_LOG_FILE + ".1"
    ts = now if now is not None else time.time()
    try:
        if os.path.exists(backup) and (ts - os.path.getmtime(backup)) > FULL_LOG_MAX_AGE_SECONDS:
            os.remove(backup)
    except OSError:
        pass


def _close_full_log():
    global _full_log_fh
    with _full_log_lock:
        if _full_log_fh is not None:
            try:
                _full_log_fh.close()
            except OSError:
                pass
            _full_log_fh = None


def _rotate_full_log_if_needed(force_stat=False):
    global _full_log_fh, _full_log_writes
    if not force_stat:
        _full_log_writes += 1
        if _full_log_writes < FULL_LOG_CHECK_EVERY:
            return
    _full_log_writes = 0
    _prune_expired_full_log_backup()
    try:
        if os.path.exists(FULL_LOG_FILE) and os.path.getsize(FULL_LOG_FILE) >= FULL_LOG_MAX_BYTES:
            if _stdout_is_full_log:
                return
            if _full_log_fh is not None:
                _full_log_fh.close()
                _full_log_fh = None
            backup = FULL_LOG_FILE + ".1"
            if os.path.exists(backup):
                os.remove(backup)
            os.replace(FULL_LOG_FILE, backup)
    except OSError:
        if _full_log_fh is not None:
            try:
                _full_log_fh.close()
            except OSError:
                pass
            _full_log_fh = None


def _write_full_log_line(formatted_line):
    global _full_log_fh
    if _stdout_is_full_log:
        return
    with _full_log_lock:
        try:
            _rotate_full_log_if_needed(force_stat=False)
            if _full_log_fh is None or _full_log_fh.closed:
                _full_log_fh = open(FULL_LOG_FILE, "a", encoding="utf-8", buffering=1)
            _full_log_fh.write(formatted_line + "\n")
        except OSError:
            if _full_log_fh is not None:
                try:
                    _full_log_fh.close()
                except OSError:
                    pass
                _full_log_fh = None


def _write_startup_snapshot():
    global _stdout_is_full_log
    _stdout_is_full_log = _detect_stdout_is_full_log()
    with _full_log_lock:
        _rotate_full_log_if_needed(force_stat=True)
        try:
            with open(FULL_LOG_FILE, "a", encoding="utf-8") as _log:
                _log.write(f"\n==================== STARTUP SNAPSHOT ({datetime.now().isoformat()}) ====================\n")
                _cmds = [
                    ("OS & Kernel", ["uname", "-a"]),
                    ("OS Release", ["cat", "/etc/os-release"]),
                    ("CPU Architecture & Model (lscpu)", ["lscpu"]),
                    ("CPU Info (First Core)", ["sh", "-c", "awk '/^$/{exit} {print}' /proc/cpuinfo"]),
                    ("CPU Host Core Count", ["nproc", "--all"]),
                    ("Container CPU Quota (cgroups)", ["sh", "-c", "cat /sys/fs/cgroup/cpu.max /sys/fs/cgroup/cpu/cpu.cfs_quota_us /sys/fs/cgroup/cpu/cpu.cfs_period_us 2>/dev/null"]),
                    ("Memory & Swap", ["free", "-h"]),
                    ("Container Memory Limit", ["sh", "-c", "cat /sys/fs/cgroup/memory.max /sys/fs/cgroup/memory/memory.limit_in_bytes 2>/dev/null"]),
                    ("Disk Space", ["df", "-h"]),
                    ("Uptime & Load", ["uptime"]),
                    ("Python & Pip Packages", ["sh", "-c", f"{sys.executable} -V && {sys.executable} -m pip list 2>/dev/null"]),
                ]
                for _title, _cmd in _cmds:
                    _log.write(f"\n--- {_title} ---\n")
                    try:
                        _res = subprocess.run(_cmd, capture_output=True, text=True, timeout=5)
                        _out = (_res.stdout or _res.stderr or "").strip()
                        _log.write((_out if _out else "(no output)") + "\n")
                    except Exception as _exc:
                        _log.write(f"(error: {_exc})\n")
                _log.write("=========================================================================================\n\n")
        except OSError:
            pass

import importlib.util
import py_compile
import traceback

BINARY_NAME = "./FesticalDoomsdayClient.Cli"
FARM_BINARY_NAME = "./FesticalDoomsdayClient.Farm.Cli"
FARM_SUPERVISOR_FILE = os.path.abspath("./farm_supervisor.py")
DATA_DIR = os.path.abspath("./DlsResourceFarm")
FARM_XDG_DIR = os.path.abspath("./farm_xdg")
FARM_DATA_DIR = os.path.join(FARM_XDG_DIR, "DlsResourceFarm")
ACCOUNTS_DIR = os.path.abspath("./accounts")
FARM_ACCOUNTS_DIR = os.path.abspath("./farm_accounts")
FARM_PAUSED_DIR = os.path.abspath("./farm_paused")
BACKUPS_DIR = os.path.abspath("./backups")
BACKUP_MAX_KEEP = 2
BACKUP_SKIP_DIRS = {
    "backups",
    "__pycache__",
    ".cache",
    ".local",
    ".dotnet",
    ".git",
}
BACKUP_SKIP_SUFFIXES = (".tmp", ".log", ".log.1", ".bak", ".pyc")
BACKUP_STORE_MIN_BYTES = 1024 * 1024  # Store >= 1 MB files uncompressed to avoid CPU spikes
BACKUP_FREE_MARGIN_BYTES = 50 * 1024 * 1024

ENABLE_AUTO_FARM = True

RESTART_INTERVAL = 12 * 60 * 60
LOGIN_DELAY_MIN = 3.0
LOGIN_DELAY_MAX = 5.0
HELP_DELAY_MIN = 0.65
HELP_DELAY_MAX = 1.45
HELP_DELAY_MODE = 0.95
HELP_BATCH_MIN = 10
HELP_BATCH_MAX = 10
HELP_BATCH_COLLECT_WINDOW = 0.35
HELP_WAVE_LIMIT = 30
HELP_WAVE_PAUSE_MIN = 1.0
HELP_WAVE_PAUSE_MAX = 3.0
HELP_WAVE_PAUSE_MODE = 1.8
RECONNECT_DELAY = 2.0
RECONNECT_COOLDOWN = 20.0
HARD_BACKOFF_COOLDOWN = 50.0
HANDSHAKE_TIMEOUT = 35.0
SILENCE_TIMEOUT = 150.0
WATCHDOG_INTERVAL = 25.0
KEEPALIVE_INTERVAL = 45.0
KEEPALIVE_STAGGER = 1.0
ZOMBIE_THRESHOLD = 3
ZOMBIE_RESTART_COOLDOWN = 600.0
ENABLE_GIFT_COLLECT = True
GIFT_COLLECT_INTERVAL = 6 * 60 * 60
GIFT_COLLECT_WINDOW = 300.0
ENABLE_ALLIANCE_TECH = True
ALLIANCE_TECH_INTERVAL = 20 * 30 * 60
ALLIANCE_TECH_WINDOW = 300.0
SHOWDOWN_CONTROL_FILE = os.path.abspath("./showdown_control.json")
FARM_CONFIG_PATH = os.path.abspath("./farm_config.json")

active_processes = []
process_labels = {}
shutting_down = False
healing_zombie_cooldown = [0.0]
_cpu_state_lock = threading.Lock()
_cpu_start = {"wall": 0.0, "cg_usec": None, "proc_ticks": {}}
_cpu_last = {"wall": 0.0, "cg_usec": None, "proc_ticks": {}}

_healing_handle_lock = threading.Lock()
_healing_handle = {"proc": None, "lock": None}

_farm_ctl_lock = threading.Lock()
_farm_handle = None
_farm_env_ref = None
_farm_mod_rev = 0
_backup_lock = threading.Lock()
_showdown_state_lock = threading.Lock()
_showdown_state = {
    "enabled": False,
    "event_active": False,
    "active_accounts": 0,
    "last_state": "off",
    "last_summary": "",
    "remaining_silver_total": 0,
    "remaining_silver_accounts": 0,
    "completed_ts": 0.0,
}
_showdown_accounts = {}
_showdown_drain_active = threading.Event()
_showdown_drain_stop = threading.Event()
_showdown_drain_lock = threading.Lock()
_showdown_drain_thread = [None]
SHOWDOWN_DICE_REGEN_SEC = 1800.0
SHOWDOWN_AUTO_DRAIN_DICE = 19
_auto_drain_lock = threading.Lock()
_auto_drain_thread = [None]
_auto_drain_boot_ts = time.time()


def _drain_timer_path():
    return os.path.join(os.path.dirname(os.path.abspath(SHOWDOWN_CONTROL_FILE)), "showdown_drain_timer.json")


def _load_drain_timer():
    try:
        with open(_drain_timer_path(), "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return {
            "last_drain_ts": float(data.get("last_drain_ts", 0.0) or 0.0),
            "last_attempt_ts": float(data.get("last_attempt_ts", 0.0) or 0.0),
            "auto_drain_enabled": bool(data.get("auto_drain_enabled", True)),
        }
    except Exception:
        return {"last_drain_ts": 0.0, "last_attempt_ts": 0.0, "auto_drain_enabled": True}


def _save_drain_timer(last_drain_ts=None, last_attempt_ts=None, auto_drain_enabled=None):
    cur = _load_drain_timer()
    if last_drain_ts is not None:
        cur["last_drain_ts"] = float(last_drain_ts)
    if last_attempt_ts is not None:
        cur["last_attempt_ts"] = float(last_attempt_ts)
    if auto_drain_enabled is not None:
        cur["auto_drain_enabled"] = bool(auto_drain_enabled)
    path = _drain_timer_path()
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(cur, fh)
    os.replace(tmp, path)
    return cur


def _fmt_dur(sec):
    sec = max(0, int(sec))
    h, rem = divmod(sec, 3600)
    m = rem // 60
    return f"{h}h {m}m" if h else f"{m}m"


def _auto_drain_scheduler():
    last_wait_log = 0.0
    t = _load_drain_timer()
    if t["last_drain_ts"] > 0 and t["auto_drain_enabled"]:
        elapsed = time.time() - t["last_drain_ts"]
        need = SHOWDOWN_AUTO_DRAIN_DICE * SHOWDOWN_DICE_REGEN_SEC
        safe_print(f"[SHOWDOWN AUTO-DRAIN] Loaded timer: ~{elapsed / SHOWDOWN_DICE_REGEN_SEC:.1f}/{SHOWDOWN_AUTO_DRAIN_DICE} dice (next auto-drain in {_fmt_dur(need - elapsed)}).")
    else:
        safe_print("[SHOWDOWN AUTO-DRAIN] No saved drain timer yet. Run 'showdown drain' once to start the 9h 30m (19-dice) cycle.")

    while not shutting_down:
        time.sleep(30.0)
        if shutting_down or _showdown_drain_active.is_set():
            continue
        now_t = time.time()
        if (now_t - _auto_drain_boot_ts) < 180.0:
            continue
        with _healing_handle_lock:
            h_proc = _healing_handle.get("proc")
        if h_proc is None or h_proc.poll() is not None:
            continue
        t = _load_drain_timer()
        if not t["auto_drain_enabled"] or t["last_drain_ts"] <= 0:
            continue
        elapsed = now_t - t["last_drain_ts"]
        need = SHOWDOWN_AUTO_DRAIN_DICE * SHOWDOWN_DICE_REGEN_SEC
        if elapsed < need:
            continue
        if t["last_attempt_ts"] > 0 and (now_t - t["last_attempt_ts"]) < 1800.0:
            continue
        with _showdown_state_lock:
            h_ev = bool(_showdown_state.get("event_active", False))
        f_ev = False
        fmod = _get_farm_mod_sd()
        f_stat_fn = getattr(fmod, "get_showdown_drain_status", None)
        if callable(f_stat_fn):
            try:
                f_ev = bool(f_stat_fn().get("event_active", False))
            except Exception:
                f_ev = False
        if not h_ev and not f_ev:
            if (now_t - last_wait_log) >= 1800.0:
                last_wait_log = now_t
                safe_print(f"[SHOWDOWN AUTO-DRAIN] Timer ready (~{elapsed / SHOWDOWN_DICE_REGEN_SEC:.1f} dice), waiting for live event...")
            continue
        safe_print(f"[SHOWDOWN AUTO-DRAIN] Reached ~{elapsed / SHOWDOWN_DICE_REGEN_SEC:.1f}/{SHOWDOWN_AUTO_DRAIN_DICE} dice ({_fmt_dur(elapsed)} since last clean drain). Starting coordinated drain...")
        _save_drain_timer(last_attempt_ts=now_t)
        start_showdown_drain()


def _ensure_auto_drain_scheduler():
    with _auto_drain_lock:
        th = _auto_drain_thread[0]
        if th is not None and th.is_alive():
            return
        th = threading.Thread(target=_auto_drain_scheduler, daemon=True)
        _auto_drain_thread[0] = th
        th.start()


def _send_healing_cmd(payload):
    with _healing_handle_lock:
        proc = _healing_handle.get("proc")
        lock = _healing_handle.get("lock")
    if proc is not None and lock is not None and proc.poll() is None:
        return send_json(proc, lock, payload)
    return False


def _get_farm_mod_sd():
    return sys.modules.get("farm_supervisor")


def _drain_coordinator():
    reason = "completed"
    started_at = time.time()
    deadline = started_at + 3600.0
    last_h_trigger = started_at
    last_f_trigger = started_at
    h_triggers = 1
    f_triggers = 1
    try:
        safe_print("[SHOWDOWN DRAIN] STARTING: pausing Healing & Farm duties, draining silver dice to 0 across all accounts (real-time Vine help ON)...")
        _send_healing_cmd({"action": "showdown_pause_duties", "enabled": True})
        fmod = _get_farm_mod_sd()
        f_set = getattr(fmod, "set_showdown_drain_mode", None)
        if callable(f_set):
            f_set(True)
        _send_healing_cmd({"action": "showdown_auto_set", "enabled": True})
        _send_healing_cmd({"action": "showdown_drain_now"})
        while not shutting_down and not _showdown_drain_stop.is_set():
            if _showdown_drain_stop.wait(5.0):
                reason = "manual stop"
                break
            now_d = time.time()
            if now_d >= deadline:
                reason = "60m safety timeout"
                break
            if (now_d - started_at) < 25.0:
                continue
            with _showdown_state_lock:
                h_comp_ts = float(_showdown_state.get("completed_ts", 0.0) or 0.0)
                h_ev = bool(_showdown_state.get("event_active", False))
                h_rem_tot = int(_showdown_state.get("remaining_silver_total", 0) or 0)
                h_rem_acc = int(_showdown_state.get("remaining_silver_accounts", 0) or 0)
            fmod = _get_farm_mod_sd()
            f_stat_fn = getattr(fmod, "get_showdown_drain_status", None)
            f_has = callable(f_stat_fn)
            if f_has:
                fst = f_stat_fn()
                f_comp = fst.get("completed", {})
                f_comp_ts = float(f_comp.get("ts", 0.0) or 0.0)
                f_ev = bool(fst.get("event_active", False))
                f_rem_tot = int(f_comp.get("remaining_silver_total", 0) or 0)
                f_rem_acc = int(f_comp.get("remaining_silver_accounts", 0) or 0)
            else:
                f_comp_ts = started_at + 1.0
                f_ev = False
                f_rem_tot = 0
                f_rem_acc = 0
            h_done = h_comp_ts >= last_h_trigger
            f_done = (not f_has) or (f_comp_ts >= last_f_trigger)
            if h_done and f_done:
                if not h_ev and not f_ev:
                    reason = "event not live"
                    break
                if h_rem_tot == 0 and h_rem_acc == 0 and f_rem_tot == 0 and f_rem_acc == 0:
                    reason = "all accounts drained to 0 silver dice"
                    break
                if h_rem_tot > 0 and h_triggers < 5 and (now_d - h_comp_ts) >= 15.0:
                    h_triggers += 1
                    last_h_trigger = now_d
                    safe_print(f"[SHOWDOWN DRAIN] Healing still has {h_rem_tot} silver dice ({h_rem_acc} acc); running follow-up pass #{h_triggers}...")
                    _send_healing_cmd({"action": "showdown_drain_now"})
                if f_has and f_rem_tot > 0 and f_triggers < 5 and (now_d - f_comp_ts) >= 15.0:
                    f_trig = getattr(fmod, "trigger_showdown_drain_now", None)
                    if callable(f_trig):
                        f_triggers += 1
                        last_f_trigger = now_d
                        safe_print(f"[SHOWDOWN DRAIN] Farms still have {f_rem_tot} silver dice ({f_rem_acc} acc); running follow-up pass #{f_triggers}...")
                        f_trig()
                if (h_rem_tot > 0 and h_triggers >= 5) or (f_rem_tot > 0 and f_triggers >= 5):
                    reason = "max follow-up passes reached"
                    break
        if shutting_down:
            reason = "shutdown"
    except Exception as exc:
        reason = f"error: {exc}"
    finally:
        try:
            fmod = _get_farm_mod_sd()
            f_set = getattr(fmod, "set_showdown_drain_mode", None)
            if callable(f_set):
                f_set(False)
        except Exception:
            pass
        try:
            _send_healing_cmd({"action": "showdown_pause_duties", "enabled": False})
            restore_h = _load_showdown_enabled()
            _send_healing_cmd({"action": "showdown_auto_set", "enabled": restore_h})
        except Exception:
            pass
        if reason == "all accounts drained to 0 silver dice":
            done_ts = time.time()
            _save_drain_timer(last_drain_ts=done_ts, last_attempt_ts=done_ts)
            safe_print(f"[SHOWDOWN AUTO-DRAIN] Timer reset: next auto-drain at {SHOWDOWN_AUTO_DRAIN_DICE} dice ({_fmt_dur(SHOWDOWN_AUTO_DRAIN_DICE * SHOWDOWN_DICE_REGEN_SEC)}).")
        elif reason not in ("manual stop", "shutdown"):
            _save_drain_timer(last_attempt_ts=time.time())
        _showdown_drain_active.clear()
        _showdown_drain_stop.clear()
        with _showdown_drain_lock:
            _showdown_drain_thread[0] = None
        with _showdown_state_lock:
            h_left = sum(int(v.get("silver_count", 0) or 0) for v in _showdown_accounts.values())
            h_left_a = sum(1 for v in _showdown_accounts.values() if int(v.get("silver_count", 0) or 0) > 0)
        left_note = f" (note: {h_left_a} Healing acct(s) still report {h_left} dice)" if h_left > 0 else ""
        safe_print(f"[SHOWDOWN DRAIN] FINISHED ({reason}){left_note}. All Healing & Farm duties resumed!")


def start_showdown_drain():
    with _showdown_drain_lock:
        if _showdown_drain_active.is_set():
            safe_print("[SHOWDOWN DRAIN] Already running. Use 'showdown drain stop' to cancel early.")
            return False
        _showdown_drain_stop.clear()
        _showdown_drain_active.set()
        t = threading.Thread(target=_drain_coordinator, daemon=True)
        _showdown_drain_thread[0] = t
        t.start()
        return True


def stop_showdown_drain():
    if not _showdown_drain_active.is_set():
        safe_print("[SHOWDOWN DRAIN] Not currently running.")
        return False
    _showdown_drain_stop.set()
    safe_print("[SHOWDOWN DRAIN] Stop requested; resuming duties shortly...")
    return True


def _load_showdown_enabled():
    try:
        with open(SHOWDOWN_CONTROL_FILE, "r", encoding="utf-8") as fh:
            return bool(json.load(fh).get("enabled", False))
    except Exception:
        return False


def _save_showdown_enabled(enabled):
    tmp = SHOWDOWN_CONTROL_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"enabled": bool(enabled)}, fh, indent=2)
        fh.write("\n")
    os.replace(tmp, SHOWDOWN_CONTROL_FILE)


def _load_farm_showdown_enabled():
    try:
        with open(FARM_CONFIG_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return bool(data.get("enable_showdown", False)) if isinstance(data, dict) else False
    except Exception:
        return False


def _set_farm_showdown_config(enabled):
    try:
        cfg = {}
        if os.path.exists(FARM_CONFIG_PATH):
            with open(FARM_CONFIG_PATH, "r", encoding="utf-8") as fh:
                loaded = json.load(fh)
            if isinstance(loaded, dict):
                cfg = loaded
        cfg["enable_showdown"] = bool(enabled)
        tmp = FARM_CONFIG_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, indent=2)
            fh.write("\n")
        os.replace(tmp, FARM_CONFIG_PATH)
        return True
    except Exception as exc:
        safe_print(f"[SHOWDOWN] Warning: could not update farm_config.json ({exc}).")
        return False


def set_farm_showdown_enabled(enabled):
    flag = bool(enabled)
    if _set_farm_showdown_config(flag):
        if flag:
            safe_print("[SHOWDOWN] FARMS ONLY ENABLED (silver-only, gathering keeps priority, auto-detects live event).")
        else:
            safe_print("[SHOWDOWN] FARMS ONLY DISABLED (healing accounts unchanged).")


def set_showdown_enabled(enabled):
    flag = bool(enabled)
    _save_showdown_enabled(flag)
    _set_farm_showdown_config(flag)
    with _showdown_state_lock:
        _showdown_state["enabled"] = flag
        if not flag:
            _showdown_state["last_state"] = "off"
    with _healing_handle_lock:
        proc = _healing_handle.get("proc")
        lock = _healing_handle.get("lock")
    if proc is not None and lock is not None and proc.poll() is None:
        send_json(proc, lock, {"action": "showdown_auto_set", "enabled": flag})
    if flag:
        safe_print("[SHOWDOWN] ENABLED on healing + farms (silver-only, auto-detects live event).")
    else:
        safe_print("[SHOWDOWN] DISABLED on healing + farms.")


def get_showdown_status_line():
    h_on = _load_showdown_enabled()
    f_on = _load_farm_showdown_enabled()
    with _showdown_state_lock:
        ev = _showdown_state.get("event_active", False)
        ac = _showdown_state.get("active_accounts", 0)
        st = _showdown_state.get("last_state", "off")
        summ = _showdown_state.get("last_summary", "")
        h_accs = dict(_showdown_accounts)
    h_rem = sum(int(v.get("silver_count", 0) or 0) for v in h_accs.values())
    h_rem_a = sum(1 for v in h_accs.values() if int(v.get("silver_count", 0) or 0) > 0)
    fmod = _get_farm_mod_sd()
    f_stat_fn = getattr(fmod, "get_showdown_drain_status", None)
    if callable(f_stat_fn):
        fst = f_stat_fn()
        f_rem = int(fst.get("remaining_silver_total", 0) or 0)
        f_rem_a = int(fst.get("remaining_silver_accounts", 0) or 0)
        f_ev = bool(fst.get("event_active", False))
        f_cnt = int(fst.get("account_count", 0) or 0)
        f_part = f"Farms: {'ON' if f_on else 'OFF'} ({f_cnt} tracked, rem={f_rem}/{f_rem_a}a, {'LIVE' if f_ev else 'wait'})"
    else:
        f_part = f"Farms: {'ON' if f_on else 'OFF'}"
    t_cfg = _load_drain_timer()
    if not t_cfg["auto_drain_enabled"]:
        a_txt = "OFF"
    elif t_cfg["last_drain_ts"] <= 0:
        a_txt = "not armed (run 'showdown drain' or 'showdown timer reset')"
    else:
        el = max(0.0, time.time() - t_cfg["last_drain_ts"])
        need = SHOWDOWN_AUTO_DRAIN_DICE * SHOWDOWN_DICE_REGEN_SEC
        est_d = el / SHOWDOWN_DICE_REGEN_SEC
        if el >= need:
            a_txt = f"READY (~{est_d:.1f}/{SHOWDOWN_AUTO_DRAIN_DICE} dice, waiting for event)"
        else:
            a_txt = f"~{est_d:.1f}/{SHOWDOWN_AUTO_DRAIN_DICE} dice (next in {_fmt_dur(need - el)})"
    d_txt = "ACTIVE" if _showdown_drain_active.is_set() else "idle"
    live = f"LIVE ({ac} acc)" if ev else "wait"
    extra = f" | {summ}" if summ else ""
    return f"[SHOWDOWN] Drain: {d_txt} | Auto-Drain: {a_txt} | Healing: {'ON' if h_on else 'OFF'} ({len(h_accs)} tracked, rem={h_rem}/{h_rem_a}a, {live}, {st}{extra}) | {f_part}"


def _prune_old_backups(keep=BACKUP_MAX_KEEP):
    if not os.path.isdir(BACKUPS_DIR):
        return 0
    zips = []
    for name in os.listdir(BACKUPS_DIR):
        if name.startswith("backup_") and name.endswith(".zip"):
            full = os.path.join(BACKUPS_DIR, name)
            if os.path.isfile(full):
                try:
                    zips.append((os.path.getmtime(full), name, full))
                except OSError:
                    pass
    zips.sort(key=lambda item: (item[0], item[1]), reverse=True)
    removed = 0
    for _, _, full in zips[max(1, keep):]:
        try:
            os.remove(full)
            removed += 1
        except OSError:
            pass
    return removed


def _format_size(num_bytes):
    if num_bytes >= 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.1f} MB"
    return f"{num_bytes / 1024.0:.1f} KB"


def _collect_backup_entries(root):
    entries = []
    total_bytes = 0
    for cur_root, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in BACKUP_SKIP_DIRS)
        for fname in sorted(files):
            if fname.endswith(BACKUP_SKIP_SUFFIXES):
                continue
            if fname.startswith("backup_") and fname.endswith(".zip"):
                continue
            src = os.path.join(cur_root, fname)
            if not os.path.isfile(src) or os.path.islink(src):
                continue
            try:
                sz = os.path.getsize(src)
            except OSError:
                continue
            arc = os.path.relpath(src, root)
            entries.append((src, arc, sz))
            total_bytes += sz
    return entries, total_bytes


def create_backup(tag="manual"):
    safe_tag = "".join(ch if (ch.isalnum() or ch in ("-", "_")) else "-" for ch in str(tag or "manual")).strip("-") or "manual"
    root = os.path.abspath(".")
    tmp_path = None
    with _backup_lock:
        try:
            os.makedirs(BACKUPS_DIR, exist_ok=True)
            entries, total_bytes = _collect_backup_entries(root)
            free_bytes = shutil.disk_usage(BACKUPS_DIR).free
            needed_bytes = total_bytes + BACKUP_FREE_MARGIN_BYTES
            if free_bytes < needed_bytes:
                msg = (
                    f"[BACKUP] Skipped ({safe_tag}): not enough free disk space "
                    f"(need ~{_format_size(needed_bytes)}, free {_format_size(free_bytes)})."
                )
                safe_print(msg)
                return False, msg
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            zip_name = f"backup_{stamp}_{safe_tag}.zip"
            zip_path = os.path.join(BACKUPS_DIR, zip_name)
            suffix = 1
            while os.path.exists(zip_path):
                zip_name = f"backup_{stamp}_{safe_tag}_{suffix}.zip"
                zip_path = os.path.join(BACKUPS_DIR, zip_name)
                suffix += 1
            tmp_path = zip_path + ".tmp"
            safe_print(f"[BACKUP] Creating {zip_name} ({len(entries)} files, ~{_format_size(total_bytes)})...")
            file_count = 0
            with zipfile.ZipFile(tmp_path, "w", allowZip64=True) as zf:
                for src, arc, sz in entries:
                    if not os.path.isfile(src):
                        continue
                    try:
                        if sz >= BACKUP_STORE_MIN_BYTES:
                            zf.write(src, arcname=arc, compress_type=zipfile.ZIP_STORED)
                        else:
                            zf.write(src, arcname=arc, compress_type=zipfile.ZIP_DEFLATED, compresslevel=1)
                        file_count += 1
                    except OSError:
                        continue
            os.replace(tmp_path, zip_path)
            tmp_path = None
            size_bytes = os.path.getsize(zip_path)
            removed = _prune_old_backups(BACKUP_MAX_KEEP)
            prune_note = f" (pruned {removed} old)" if removed else ""
            msg = f"[BACKUP] Saved {zip_name} ({file_count} files, {_format_size(size_bytes)}) in ./backups{prune_note}"
            safe_print(msg)
            return True, msg
        except Exception as exc:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            msg = f"[BACKUP] Failed ({safe_tag}): {type(exc).__name__}: {exc}"
            safe_print(msg)
            return False, msg


def list_backups():
    if not os.path.isdir(BACKUPS_DIR):
        return "[BACKUP] No backups yet. Run `backup` to create one."
    zips = []
    for name in os.listdir(BACKUPS_DIR):
        if name.startswith("backup_") and name.endswith(".zip"):
            full = os.path.join(BACKUPS_DIR, name)
            if os.path.isfile(full):
                try:
                    zips.append((os.path.getmtime(full), name, os.path.getsize(full)))
                except OSError:
                    pass
    if not zips:
        return "[BACKUP] No backups yet. Run `backup` to create one."
    zips.sort(key=lambda item: (item[0], item[1]), reverse=True)
    lines = [f"[BACKUP] {len(zips)} backup(s) in ./backups (keeping last {BACKUP_MAX_KEEP}):"]
    for _, name, sz in zips:
        lines.append(f"  - {name} ({_format_size(sz)})")
    return "\n".join(lines)

def _read_text_quiet(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def _read_cgroup_cpu_usec():
    txt = _read_text_quiet("/sys/fs/cgroup/cpu.stat")
    if txt:
        for ln in txt.splitlines():
            parts = ln.split()
            if len(parts) == 2 and parts[0] == "usage_usec":
                try:
                    return int(parts[1])
                except ValueError:
                    break
    v1 = _read_text_quiet("/sys/fs/cgroup/cpuacct/cpuacct.usage")
    if v1.isdigit():
        return int(v1) // 1000
    return None


def _read_cgroup_cpu_limit_pct():
    v2 = _read_text_quiet("/sys/fs/cgroup/cpu.max")
    if v2:
        parts = v2.split()
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit() and int(parts[1]) > 0:
            return (int(parts[0]) / int(parts[1])) * 100.0
    q = _read_text_quiet("/sys/fs/cgroup/cpu/cpu.cfs_quota_us")
    p = _read_text_quiet("/sys/fs/cgroup/cpu/cpu.cfs_period_us")
    try:
        qi, pi = int(q), int(p)
        if qi > 0 and pi > 0:
            return (qi / pi) * 100.0
    except ValueError:
        pass
    return None


def _read_cgroup_mem_mb():
    cur_txt = _read_text_quiet("/sys/fs/cgroup/memory.current")
    max_txt = _read_text_quiet("/sys/fs/cgroup/memory.max")
    if not cur_txt:
        cur_txt = _read_text_quiet("/sys/fs/cgroup/memory/memory.usage_in_bytes")
        max_txt = _read_text_quiet("/sys/fs/cgroup/memory/memory.limit_in_bytes")
    cur_mb = (int(cur_txt) / (1024 * 1024)) if cur_txt.isdigit() else None
    lim_mb = None
    if max_txt.isdigit():
        raw = int(max_txt)
        if 0 < raw < (1 << 50):
            lim_mb = raw / (1024 * 1024)
    return cur_mb, lim_mb


def _read_proc_cpu_ticks(pid):
    raw = _read_text_quiet(f"/proc/{pid}/stat")
    if not raw:
        return None
    rparen = raw.rfind(")")
    if rparen < 0:
        return None
    fields = raw[rparen + 2:].split()
    if len(fields) < 13:
        return None
    try:
        # utime (field 14, index 11 after state) + stime (field 15, index 12 after state)
        return int(fields[11]) + int(fields[12])
    except ValueError:
        return None


def _read_proc_rss_mb(pid):
    raw = _read_text_quiet(f"/proc/{pid}/status")
    for ln in raw.splitlines():
        if ln.startswith("VmRSS:"):
            parts = ln.split()
            if len(parts) >= 2 and parts[1].isdigit():
                return int(parts[1]) / 1024.0
    return None


def _snapshot_proc_ticks():
    ticks = {}
    my_pid = os.getpid()
    t_self = _read_proc_cpu_ticks(my_pid)
    if t_self is not None:
        ticks[my_pid] = t_self
    for p in list(active_processes):
        if p is not None and p.poll() is None:
            t_child = _read_proc_cpu_ticks(p.pid)
            if t_child is not None:
                ticks[p.pid] = t_child
    return ticks


def _init_cpu_baseline():
    snap = {
        "wall": time.monotonic(),
        "cg_usec": _read_cgroup_cpu_usec(),
        "proc_ticks": _snapshot_proc_ticks(),
    }
    with _cpu_state_lock:
        _cpu_start.update({"wall": snap["wall"], "cg_usec": snap["cg_usec"], "proc_ticks": dict(snap["proc_ticks"])})
        _cpu_last.update({"wall": snap["wall"], "cg_usec": snap["cg_usec"], "proc_ticks": dict(snap["proc_ticks"])})


def _format_cpu_ram_report():
    now_m = time.monotonic()
    cg_now = _read_cgroup_cpu_usec()
    ticks_now = _snapshot_proc_ticks()
    try:
        clk_tck = float(os.sysconf("SC_CLK_TCK"))
    except (ValueError, OSError, AttributeError):
        clk_tck = 100.0

    with _cpu_state_lock:
        s_wall, s_cg, s_ticks = _cpu_start["wall"], _cpu_start["cg_usec"], dict(_cpu_start["proc_ticks"])
        l_wall, l_cg, l_ticks = _cpu_last["wall"], _cpu_last["cg_usec"], dict(_cpu_last["proc_ticks"])
        _cpu_last["wall"] = now_m
        _cpu_last["cg_usec"] = cg_now
        _cpu_last["proc_ticks"] = dict(ticks_now)

    up_s = max(0.001, now_m - s_wall) if s_wall > 0 else 0.001
    win_s = max(0.001, now_m - l_wall) if l_wall > 0 else 0.001
    lim_pct = _read_cgroup_cpu_limit_pct()
    lim_note = f" (container peak limit ~{lim_pct:.0f}%)" if lim_pct else ""

    lines = [f"[STATS] Uptime: {up_s / 60.0:.1f}m | Window since last check: {win_s:.1f}s{lim_note}"]
    if cg_now is not None and s_cg is not None:
        cg_avg = ((cg_now - s_cg) / 1_000_000.0) / up_s * 100.0
        cg_win = ((cg_now - l_cg) / 1_000_000.0) / win_s * 100.0 if l_cg is not None else cg_avg
        lines.append(f"[STATS] Container CPU (% of 1 core): avg_since_start={cg_avg:.2f}% | last_window={cg_win:.2f}%")
    else:
        lines.append("[STATS] Container cgroup CPU counter unavailable; showing process CPU below.")

    rss_total = 0.0
    for pid, t_cur in sorted(ticks_now.items()):
        label = "main.py" if pid == os.getpid() else process_labels.get(pid, f"child:{pid}")
        rss = _read_proc_rss_mb(pid)
        if rss is not None:
            rss_total += rss
        rss_s = f"{rss:.1f}MB" if rss is not None else "n/a"
        parts = [f"RAM={rss_s}"]
        if pid in s_ticks and t_cur >= s_ticks[pid]:
            parts.append(f"avg={((t_cur - s_ticks[pid]) / clk_tck) / up_s * 100.0:.2f}%")
        if pid in l_ticks and t_cur >= l_ticks[pid]:
            parts.append(f"win={((t_cur - l_ticks[pid]) / clk_tck) / win_s * 100.0:.2f}%")
        lines.append(f"[STATS]   - {label} (pid {pid}): " + " | ".join(parts))

    mem_cur, mem_lim = _read_cgroup_mem_mb()
    if mem_cur is not None and mem_lim is not None:
        lines.append(f"[STATS] RAM: procs={rss_total:.1f}MB | container={mem_cur:.1f}/{mem_lim:.1f}MB")
    elif mem_cur is not None:
        lines.append(f"[STATS] RAM: procs={rss_total:.1f}MB | container={mem_cur:.1f}MB")
    else:
        lines.append(f"[STATS] RAM: procs={rss_total:.1f}MB")
    return "\n".join(lines)


def request_healing_restart(reason="Console command"):
    with _healing_handle_lock:
        proc = _healing_handle["proc"]
        send_lock = _healing_handle["lock"]
    if proc is None or proc.poll() is not None:
        safe_print(f"[HEALING] {reason}: Healing CLI is not currently running.")
        return False
    safe_print(f"[HEALING] {reason}: restarting Healing CLI only (Farm stays online)...")
    send_json(proc, send_lock, {"action": "shutdown"})
    try:
        proc.wait(timeout=10)
        return True
    except Exception:
        pass
    try:
        proc.terminate()
        proc.wait(timeout=5)
        return True
    except Exception:
        pass
    try:
        proc.kill()
        proc.wait(timeout=3)
    except Exception:
        pass
    return True


def _shared_farm_context():
    return {
        "active_processes": active_processes,
        "process_labels": process_labels,
        "is_shutting_down": lambda: shutting_down,
        "safe_print": safe_print,
        "scan_json_dir": scan_json_dir,
        "write_accounts_json": write_accounts_json,
        "send_json": send_json,
        "UniqueQueue": UniqueQueue,
        "reconnect_worker": reconnect_worker,
        "watchdog_worker": watchdog_worker,
        "initial_login_wave": initial_login_wave,
        "restart_after_delay": restart_after_delay,
        "schedule_reconnect": schedule_reconnect,
    }


def _load_farm_module():
    global _farm_mod_rev
    if not os.path.exists(FARM_SUPERVISOR_FILE):
        raise FileNotFoundError(f"Missing {FARM_SUPERVISOR_FILE}")
    # Compile check first so syntax errors never stop the running farm or healing loop.
    py_compile.compile(FARM_SUPERVISOR_FILE, doraise=True)
    _farm_mod_rev += 1
    mod_name = f"farm_supervisor_rev_{_farm_mod_rev}"
    spec = importlib.util.spec_from_file_location(mod_name, FARM_SUPERVISOR_FILE)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to build import spec for {FARM_SUPERVISOR_FILE}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "start") or not callable(mod.start):
        raise AttributeError("farm_supervisor.py must define a callable start(shared, farm_env, skip_startup_delay=False)")
    return mod


def start_farm_supervisor(farm_env, skip_startup_delay=False):
    global _farm_handle, _farm_env_ref
    with _farm_ctl_lock:
        _farm_env_ref = farm_env
        try:
            mod = _load_farm_module()
        except Exception as exc:
            safe_print(f"[FARM] Failed to load farm_supervisor.py: {exc}")
            traceback.print_exc()
            return False
        sys.modules["farm_supervisor"] = mod
        _farm_handle = mod.start(_shared_farm_context(), farm_env, skip_startup_delay=skip_startup_delay)
        safe_print(f"[FARM] Loaded farm_supervisor.py (rev {_farm_mod_rev}).")
        return True


def request_farm_restart(reason="Console command"):
    with _farm_ctl_lock:
        handle = _farm_handle
    if handle is None:
        safe_print(f"[FARM] {reason}: no active farm supervisor handle.")
        return False
    return handle.restart_cli(reason=reason)


def request_farm_reload(reason="Console command"):
    global _farm_handle
    with _farm_ctl_lock:
        if _farm_env_ref is None:
            safe_print(f"[FARM] {reason}: farm environment is not initialized.")
            return False
        # Step 1: validate & import the new file BEFORE touching the live farm process.
        try:
            new_mod = _load_farm_module()
        except Exception as exc:
            safe_print(f"[FARM] {reason} ABORTED — farm_supervisor.py error: {exc}")
            safe_print("[FARM] Existing Farm CLI & Healing CLI were left running untouched.")
            traceback.print_exc()
            return False
        # Safety snapshot of scripts, configs, and account JSONs before switching revisions.
        create_backup(tag="pre-reload")
        old_handle = _farm_handle
        if old_handle is not None:
            old_handle.stop(reason=f"{reason} (hot reload)")
        # Safety net: sweep any orphaned "Farm CLI" process left in active_processes
        # (e.g., if a prior revision hung before registering its handle). Never touches Healing CLI.
        for orphan in list(active_processes):
            if process_labels.get(orphan.pid) == "Farm CLI":
                if orphan.poll() is None:
                    safe_print(f"[FARM] Cleaning up leftover Farm CLI (pid {orphan.pid}) during reload...")
                    try:
                        orphan.terminate()
                        orphan.wait(timeout=3)
                    except Exception:
                        try:
                            orphan.kill()
                            orphan.wait(timeout=2)
                        except Exception:
                            pass
                process_labels.pop(orphan.pid, None)
                if orphan in active_processes:
                    active_processes.remove(orphan)
        sys.modules["farm_supervisor"] = new_mod
        _farm_handle = new_mod.start(_shared_farm_context(), _farm_env_ref, skip_startup_delay=True)
        safe_print(f"[FARM] Hot-reloaded farm_supervisor.py (rev {_farm_mod_rev}) without touching Healing.")
        return True


def console_command_worker():
    while not shutting_down:
        try:
            raw = sys.stdin.readline()
        except (EOFError, OSError, ValueError):
            return
        if raw == "":
            # Non-interactive/closed stdin; exit immediately so we never spin CPU
            return
        cmd = " ".join(raw.strip().lower().lstrip("/").split())
        if not cmd:
            continue
        if cmd in ("cpu", "ram", "stats", "status", "usage"):
            for ln in _format_cpu_ram_report().splitlines():
                safe_print(ln)
        elif cmd in ("restart farm", "farm restart", "restart-farm"):
            threading.Thread(target=request_farm_restart, args=("Console command",), daemon=True).start()
        elif cmd in ("reload farm", "farm reload", "reload-farm"):
            threading.Thread(target=request_farm_reload, args=("Console command",), daemon=True).start()
        elif cmd in ("farm", "farm status", "farm-status"):
            fmod = sys.modules.get("farm_supervisor")
            fn = getattr(fmod, "get_status_summary", None)
            if callable(fn):
                for ln in fn().splitlines():
                    safe_print(ln)
            else:
                safe_print("[FARM] Status summary unavailable in current farm_supervisor.py.")
        elif cmd in ("reset farmmem", "clear farmmem", "reset-farmmem"):
            fmod = sys.modules.get("farm_supervisor")
            fn = getattr(fmod, "reset_pair_memory", None)
            if callable(fn):
                safe_print(fn())
            else:
                safe_print("[FARM] reset_pair_memory unavailable in current farm_supervisor.py.")
        elif cmd in ("restart healing", "healing restart", "restart-healing"):
            threading.Thread(target=request_healing_restart, args=("Console command",), daemon=True).start()
        elif cmd in ("backup", "save backup", "make backup"):
            threading.Thread(target=create_backup, args=("manual",), daemon=True).start()
        elif cmd in ("backups", "list backups"):
            for ln in list_backups().splitlines():
                safe_print(ln)
        elif cmd in ("showdown enable", "showdown on", "enable showdown"):
            set_showdown_enabled(True)
        elif cmd in ("showdown disable", "showdown off", "disable showdown"):
            set_showdown_enabled(False)
        elif cmd in ("showdown farm enable", "showdown farms enable", "farm showdown enable", "farms showdown enable", "showdown farm on", "showdown farms on"):
            set_farm_showdown_enabled(True)
        elif cmd in ("showdown farm disable", "showdown farms disable", "farm showdown disable", "farms showdown disable", "showdown farm off", "showdown farms off"):
            set_farm_showdown_enabled(False)
        elif cmd in ("drain", "showdown drain", "showdown drain start", "drain showdown", "showdown-drain"):
            start_showdown_drain()
        elif cmd in ("drain stop", "drain-stop", "showdown drain stop", "showdown resume", "resume duties", "showdown-resume"):
            stop_showdown_drain()
        elif cmd in ("showdown autodrain on", "showdown auto-drain on", "showdown auto drain on", "showdown autodrain enable"):
            _save_drain_timer(auto_drain_enabled=True)
            safe_print("[SHOWDOWN AUTO-DRAIN] ENABLED (auto-drains at 19 dice / 9h 30m while event is live).")
        elif cmd in ("showdown autodrain off", "showdown auto-drain off", "showdown auto drain off", "showdown autodrain disable"):
            _save_drain_timer(auto_drain_enabled=False)
            safe_print("[SHOWDOWN AUTO-DRAIN] DISABLED (timer preserved; manual 'showdown drain' still works).")
        elif cmd in ("showdown timer reset", "showdown timer now", "showdown-timer-reset"):
            now_r = time.time()
            _save_drain_timer(last_drain_ts=now_r, last_attempt_ts=now_r)
            safe_print(f"[SHOWDOWN AUTO-DRAIN] Timer reset to now: next auto-drain at {SHOWDOWN_AUTO_DRAIN_DICE} dice ({_fmt_dur(SHOWDOWN_AUTO_DRAIN_DICE * SHOWDOWN_DICE_REGEN_SEC)}).")
        elif cmd in ("showdown", "showdown status", "showdown-status"):
            safe_print(get_showdown_status_line())
        elif cmd == "help":
            safe_print("[STATS] Commands: cpu | ram | stats | farm | showdown enable|disable|farm enable|farm disable|drain|drain stop|autodrain on|autodrain off|timer reset|status | backup | backups | reset farmmem | restart farm | reload farm | restart healing")


def run_standalone_cpu_check(sample_seconds=2.0):
    _init_cpu_baseline()
    time.sleep(max(0.5, sample_seconds))
    for ln in _format_cpu_ram_report().splitlines():
        print(ln, flush=True)


def _build_envs():
    base = os.environ.copy()
    base["XDG_DATA_HOME"] = os.path.abspath(".")
    base["DOTNET_EnableDiagnostics"] = "0"
    base["DOTNET_gcServer"] = "0"
    base["DOTNET_GCHeapCount"] = "1"
    base["DOTNET_ThreadPool_ForceMinWorkerThreads"] = "1"
    base["DOTNET_TieredCompilation"] = "0"
    base["FESTICALDOOMSDAY_SHOWDOWN_ROB"] = "1"
    base["FESTICALDOOMSDAY_SHOWDOWN_ROB_MAX"] = "100"

    # Healing CLI runs with unmodified CPU priority so help/gifts/tech stay at max speed
    healing = base.copy()

    # Farm CLI yields CPU priority to Healing CLI and stays gentle on Wispbyte CPU limits
    farm = base.copy()
    farm["XDG_DATA_HOME"] = FARM_XDG_DIR
    farm["DOTNET_PROCESSOR_COUNT"] = "1"
    return healing, farm


def safe_print(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    try:
        print(line, flush=True)
    except (BrokenPipeError, OSError, ValueError):
        pass
    _write_full_log_line(line)


def handle_exit_signal(signum, frame):
    global shutting_down
    shutting_down = True
    safe_print(f"Received signal {signum}. Stopping all CLI processes cleanly...")
    handle = _farm_handle
    if handle is not None:
        try:
            handle.stop_event.set()
            proc, send_lock, proc_stop = handle.snapshot_process()
            if proc_stop is not None:
                proc_stop.set()
            if send_lock is not None and proc is not None and proc.poll() is None:
                send_json(proc, send_lock, {"action": "shutdown"})
        except Exception:
            pass
    for p in list(active_processes):
        if p and p.poll() is None:
            try:
                p.terminate()
                p.wait(timeout=5)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
    _close_full_log()
    os._exit(0)


def scan_json_dir(folder):
    if not os.path.isdir(folder):
        return []
    return [
        os.path.join(folder, f)
        for f in sorted(os.listdir(folder))
        if f.endswith(".json") and f not in ("captured_f3.json", "accounts.json")
    ]


def write_accounts_json(target_dir, files):
    os.makedirs(target_dir, exist_ok=True)
    tmp_path = os.path.join(target_dir, "accounts.json.tmp")
    final_path = os.path.join(target_dir, "accounts.json")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump({"CaptureFiles": files}, f, indent=2)
    os.replace(tmp_path, final_path)


def send_json(proc, lock, payload):
    if proc is None or proc.poll() is not None or proc.stdin is None:
        return False
    with lock:
        try:
            proc.stdin.write(json.dumps(payload) + "\n")
            proc.stdin.flush()
            return True
        except (BrokenPipeError, OSError, ValueError):
            return False


class UniqueQueue:
    def __init__(self):
        self._q = queue.Queue()
        self._pending = set()
        self._lock = threading.Lock()

    def put(self, item):
        with self._lock:
            if item not in self._pending:
                self._pending.add(item)
                self._q.put(item)

    def get(self, timeout=1.0):
        return self._q.get(timeout=timeout)

    def done(self, item):
        with self._lock:
            self._pending.discard(item)


def trigger_cli_restart(proc, lock, reason, cooldown_ref=None):
    if cooldown_ref is None:
        cooldown_ref = healing_zombie_cooldown
    now = time.time()
    if now - cooldown_ref[0] < ZOMBIE_RESTART_COOLDOWN:
        return
    cooldown_ref[0] = now
    if proc is None or proc.poll() is not None:
        return
    safe_print(f"{reason} Triggering clean CLI restart...")
    send_json(proc, lock, {"action": "shutdown"})
    try:
        proc.wait(timeout=10)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def help_worker(proc, lock, help_q, connected_set, state_lock, stop_event):
    processed_since_pause = 0
    while not stop_event.is_set() and proc.poll() is None:
        try:
            first_acc = help_q.get(timeout=1.0)
        except queue.Empty:
            processed_since_pause = 0
            continue

        remaining_in_wave = max(1, HELP_WAVE_LIMIT - processed_since_pause)
        target_batch_size = min(
            random.randint(HELP_BATCH_MIN, HELP_BATCH_MAX), remaining_in_wave
        )

        raw_batch = [first_acc]
        collect_deadline = time.time() + HELP_BATCH_COLLECT_WINDOW
        while len(raw_batch) < target_batch_size:
            wait_left = collect_deadline - time.time()
            if wait_left <= 0:
                break
            try:
                raw_batch.append(help_q.get(timeout=wait_left))
            except queue.Empty:
                break

        with state_lock:
            active_batch = [a for a in raw_batch if a in connected_set]

        try:
            if active_batch and not _showdown_drain_active.is_set():
                for acc_path in active_batch:
                    send_json(proc, lock, {
                        "action": "alliance_auto_help",
                        "account": acc_path,
                        "enabled": True,
                    })
                if stop_event.wait(
                    random.triangular(HELP_DELAY_MIN, HELP_DELAY_MAX, HELP_DELAY_MODE)
                ):
                    break
        finally:
            for acc_path in raw_batch:
                help_q.done(acc_path)

        processed_since_pause += len(active_batch)
        if processed_since_pause >= HELP_WAVE_LIMIT:
            processed_since_pause = 0
            if stop_event.wait(
                random.triangular(
                    HELP_WAVE_PAUSE_MIN, HELP_WAVE_PAUSE_MAX, HELP_WAVE_PAUSE_MODE
                )
            ):
                break


def gift_collect_worker(proc, lock, stop_event):
    if not ENABLE_GIFT_COLLECT:
        return
    if stop_event.wait(130.0) or proc.poll() is not None:
        return

    while not stop_event.is_set() and proc.poll() is None:
        if _showdown_drain_active.is_set():
            if stop_event.wait(10.0):
                break
            continue
        safe_print("Running Gift Collection sweep (next sweep in 6 hours)...")
        send_json(proc, lock, {"action": "gift_collect_set", "enabled": True})
        if stop_event.wait(GIFT_COLLECT_WINDOW):
            break
        send_json(proc, lock, {"action": "gift_collect_set", "enabled": False})
        remaining_sleep = max(60.0, GIFT_COLLECT_INTERVAL - GIFT_COLLECT_WINDOW)
        if stop_event.wait(remaining_sleep):
            break


def alliance_tech_worker(proc, lock, stop_event):
    if not ENABLE_ALLIANCE_TECH:
        return
    if stop_event.wait(135.0) or proc.poll() is not None:
        return

    while not stop_event.is_set() and proc.poll() is None:
        if _showdown_drain_active.is_set():
            if stop_event.wait(10.0):
                break
            continue
        safe_print("Running Alliance Tech sweep (next sweep in 10 hours / 20x30m)...")
        send_json(proc, lock, {"action": "alliance_tech_set", "enabled": True})
        if stop_event.wait(ALLIANCE_TECH_WINDOW):
            break
        send_json(proc, lock, {"action": "alliance_tech_set", "enabled": False})
        remaining_sleep = max(60.0, ALLIANCE_TECH_INTERVAL - ALLIANCE_TECH_WINDOW)
        if stop_event.wait(remaining_sleep):
            break


def showdown_worker(proc, lock, stop_event):
    _ensure_auto_drain_scheduler()
    if stop_event.wait(140.0) or proc.poll() is not None:
        return
    enabled = _load_showdown_enabled()
    with _showdown_state_lock:
        _showdown_state["enabled"] = enabled
    if enabled:
        send_json(proc, lock, {"action": "showdown_auto_set", "enabled": True})
        safe_print("[SHOWDOWN] Restored ON state after CLI start (auto-detects in-game event).")


def schedule_reconnect(acc_path, reconnect_q, connected_set, in_flight_set, connect_started, fail_counts, last_retry, state_lock):
    now = time.time()
    with state_lock:
        connected_set.discard(acc_path)
        connect_started.pop(acc_path, None)
        if acc_path in in_flight_set:
            return
        fails = fail_counts.get(acc_path, 0)
        cooldown = HARD_BACKOFF_COOLDOWN if fails >= 3 else RECONNECT_COOLDOWN
        if now - last_retry.get(acc_path, 0) < cooldown:
            return
        in_flight_set.add(acc_path)
        last_retry[acc_path] = now
    reconnect_q.put(acc_path)


def reconnect_worker(proc, lock, reconnect_q, connected_set, in_flight_set, manual_disconnects, connect_started, fail_counts, last_retry, last_seen, state_lock, stop_event, label=""):
    while not stop_event.is_set() and proc.poll() is None:
        try:
            acc_path = reconnect_q.get(timeout=1.0)
        except queue.Empty:
            continue

        try:
            with state_lock:
                if acc_path in connected_set:
                    in_flight_set.discard(acc_path)
                    continue
                fails = fail_counts.get(acc_path, 0) + 1
                fail_counts[acc_path] = fails
                manual_disconnects.add(acc_path)
                last_retry[acc_path] = time.time()
            if stop_event.wait(RECONNECT_DELAY) or proc.poll() is not None:
                break

            with state_lock:
                if acc_path in connected_set:
                    manual_disconnects.discard(acc_path)
                    in_flight_set.discard(acc_path)
                    continue

            acc_name = os.path.basename(acc_path)
            if fails >= 3:
                safe_print(f"{label}Deep-reconnecting stubborn account (attempt #{fails}): {acc_name}...")
            else:
                safe_print(f"{label}Auto-reconnecting offline/stale account: {acc_name}...")
            send_json(proc, lock, {
                "action": "disconnect",
                "account": acc_path,
            })
            pause_after_dc = 2.5 if fails >= 3 else 0.8
            if stop_event.wait(pause_after_dc) or proc.poll() is not None:
                break

            now = time.time()
            with state_lock:
                manual_disconnects.discard(acc_path)
                connect_started[acc_path] = now
                last_seen[acc_path] = now
                last_retry[acc_path] = now

            send_json(proc, lock, {
                "action": "connect",
                "account": acc_path,
                "capture_path": acc_path,
            })
            if stop_event.wait(random.uniform(1.5, 2.5)):
                break
        finally:
            with state_lock:
                in_flight_set.discard(acc_path)
            reconnect_q.done(acc_path)


def watchdog_worker(proc, accounts, reconnect_q, connected_set, in_flight_set, zombie_set, connect_started, fail_counts, last_seen, last_retry, state_lock, lock, stop_event, check_silence=True, label="", zombie_cooldown_ref=None, initial_delay_max=LOGIN_DELAY_MAX):
    initial_wait = max(90.0, len(accounts) * initial_delay_max)
    if stop_event.wait(initial_wait):
        return

    was_draining = False
    while not stop_event.is_set() and proc.poll() is None:
        if stop_event.wait(WATCHDOG_INTERVAL):
            break
        now = time.time()
        draining_now = _showdown_drain_active.is_set()
        to_reconnect = []
        with state_lock:
            zombie_count = len(zombie_set)
            for acc_path in list(accounts):
                if acc_path in in_flight_set:
                    continue
                started = connect_started.get(acc_path, 0)
                if started > 0 and (now - started) < HANDSHAKE_TIMEOUT:
                    continue
                if acc_path not in connected_set:
                    to_reconnect.append(acc_path)
                    continue
                if check_silence:
                    if draining_now or was_draining:
                        last_seen[acc_path] = now
                        continue
                    seen_at = last_seen.get(acc_path, 0)
                    if seen_at > 0 and (now - seen_at) >= SILENCE_TIMEOUT:
                        to_reconnect.append(acc_path)
        was_draining = draining_now

        if zombie_count >= ZOMBIE_THRESHOLD:
            trigger_cli_restart(proc, lock, f"{label}{zombie_count} zombie sockets detected.", cooldown_ref=zombie_cooldown_ref)
            return

        for acc_path in to_reconnect:
            schedule_reconnect(acc_path, reconnect_q, connected_set, in_flight_set, connect_started, fail_counts, last_retry, state_lock)


NOISY_EVENT_TYPES = {
    "transport_info", "bag_item", "bag_items", "account_stats",
    "alliance_tech_status", "refinery_building", "bounty_tickets",
    "bounty_turntable", "special_vehicles", "heroes", "army", "guild_state",
    "city_queue_state", "gift_collect_state", "alliance_tech_state",
    "alliance_help_state", "showdown_account_state", "showdown_state",
}

NOISY_LOG_PHRASES = (
    "no trading post yet",
    "no refinery building yet",
    "bounty tickets:",
    "bounty wheel activity id",
    "alliance state (server):",
    "completing the world handshake",
    "initializing the account session",
    "connecting to the gameserver",
    "connecting to loginserver",
    "-> 204.141.",
    "auto collect rewards disabled",
    "alliance technology disabled",
    "alliance auto help stopped",
    "trading post level",
    "refinery building detected",
)


def keepalive_worker(proc, accounts, help_q, connected_set, last_seen, state_lock, stop_event):
    if stop_event.wait(140.0):
        return

    while not stop_event.is_set() and proc.poll() is None:
        if _showdown_drain_active.is_set():
            if stop_event.wait(15.0):
                return
            continue
        now = time.time()
        idle_accounts = []
        with state_lock:
            for acc_path in accounts:
                if acc_path not in connected_set:
                    continue
                seen_at = last_seen.get(acc_path, 0)
                if seen_at > 0 and (now - seen_at) >= KEEPALIVE_INTERVAL:
                    idle_accounts.append(acc_path)

        for acc_path in idle_accounts:
            if stop_event.is_set() or proc.poll() is not None:
                return
            help_q.put(acc_path)
            if stop_event.wait(KEEPALIVE_STAGGER):
                return

        if stop_event.wait(15.0):
            return


def initial_login_wave(proc, accounts, send_lock, connect_started, last_seen, state_lock, stop_event, label="", delay_min=LOGIN_DELAY_MIN, delay_max=LOGIN_DELAY_MAX):
    safe_print(f"{label}Connecting {len(accounts)} account(s) ({delay_min:.1f}-{delay_max:.1f}s stagger)...")
    for acc_path in accounts:
        if stop_event.is_set() or proc.poll() is not None:
            return
        now = time.time()
        with state_lock:
            last_seen[acc_path] = now
            connect_started[acc_path] = now
        send_json(proc, send_lock, {
            "action": "connect",
            "account": acc_path,
            "capture_path": acc_path,
        })
        if stop_event.wait(random.uniform(delay_min, delay_max)):
            return
    safe_print(f"{label}Initial staggered login wave complete.")


def restart_after_delay(proc, lock, delay_seconds, stop_event, label=""):
    if stop_event.wait(delay_seconds):
        return
    if proc.poll() is not None:
        return
    safe_print(f"{label}12-hour scheduled restart triggered. Shutting down CLI...")
    send_json(proc, lock, {"action": "shutdown"})
    try:
        proc.wait(timeout=10)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


# Pure telemetry lines unused by Healing CLI (never skips help, gift, tech, notice, connection, log, error)
HEALING_SKIP_BEFORE_JSON = (
    '"type": "bag_item"', '"type":"bag_item"',
    '"type": "bag_items"', '"type":"bag_items"',
    '"type": "transport_info"', '"type":"transport_info"',
    '"type": "account_stats"', '"type":"account_stats"',
    '"type": "refinery_building"', '"type":"refinery_building"',
    '"type": "bounty_tickets"', '"type":"bounty_tickets"',
    '"type": "bounty_turntable"', '"type":"bounty_turntable"',
    '"type": "special_vehicles"', '"type":"special_vehicles"',
    '"type": "heroes"', '"type":"heroes"',
    '"type": "army"', '"type":"army"',
    '"type": "city_queue_state"', '"type":"city_queue_state"',
)


def run_healing_loop(healing_env):
    while not shutting_down:
        healing_files = scan_json_dir(ACCOUNTS_DIR)
        if not healing_files:
            safe_print(f"No .json account files found in {ACCOUNTS_DIR}. Checking in 30s...")
            time.sleep(30)
            continue

        write_accounts_json(DATA_DIR, healing_files)
        valid_accounts = set(healing_files)
        safe_print(f"Loaded {len(healing_files)} healing account(s). Starting Healing CLI 24/7...")

        process = subprocess.Popen(
            [BINARY_NAME],
            env=healing_env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        active_processes.append(process)
        process_labels[process.pid] = "Healing CLI"
        stdin_lock = threading.Lock()
        with _healing_handle_lock:
            _healing_handle["proc"] = process
            _healing_handle["lock"] = stdin_lock
        state_lock = threading.Lock()
        stop_event = threading.Event()

        help_queue = UniqueQueue()
        reconnect_queue = UniqueQueue()
        connected_accounts = set()
        in_flight_reconnects = set()
        manual_disconnects = set()
        zombie_accounts = set()
        connect_started_at = {}
        consecutive_failures = {}
        last_seen_activity = {}
        last_reconnect_attempt = {}
        commands_sent = False
        wave_checked = set()
        wave_helped = set()
        wave_stats = {"assist_records": 0}
        last_help_event_time = 0.0
        ready_wave = set()
        last_ready_event_time = 0.0

        def _flush_healing_waves(force=False):
            now_w = time.time()
            if ready_wave and (force or len(ready_wave) >= len(healing_files) or (now_w - last_ready_event_time) > 8.0):
                names = ", ".join(sorted(ready_wave))
                safe_print(f"[READY WAVE] {len(ready_wave)}/{len(healing_files)} connected: {names}")
                ready_wave.clear()
            if (wave_checked or wave_helped or wave_stats["assist_records"]) and (
                force or len(wave_checked) >= len(healing_files) or (now_w - last_help_event_time) > 5.0
            ):
                parts = []
                if wave_checked:
                    parts.append(f"Checked {len(wave_checked)}/{len(healing_files)}")
                if wave_helped:
                    parts.append(f"Helped ({len(wave_helped)}): {', '.join(sorted(wave_helped))}")
                elif wave_checked:
                    parts.append("Helped: none")
                if wave_stats["assist_records"]:
                    parts.append(f"Assist records: {wave_stats['assist_records']}")
                if parts and (force or len(wave_checked) >= 5 or wave_helped or wave_stats["assist_records"]):
                    safe_print("[HELP WAVE] " + " | ".join(parts))
                wave_checked.clear()
                wave_helped.clear()
                wave_stats["assist_records"] = 0

        workers = [
            threading.Thread(target=restart_after_delay, args=(process, stdin_lock, RESTART_INTERVAL, stop_event), daemon=True),
            threading.Thread(target=help_worker, args=(process, stdin_lock, help_queue, connected_accounts, state_lock, stop_event), daemon=True),
            threading.Thread(target=gift_collect_worker, args=(process, stdin_lock, stop_event), daemon=True),
            threading.Thread(target=alliance_tech_worker, args=(process, stdin_lock, stop_event), daemon=True),
            threading.Thread(target=showdown_worker, args=(process, stdin_lock, stop_event), daemon=True),
            threading.Thread(target=reconnect_worker, args=(process, stdin_lock, reconnect_queue, connected_accounts, in_flight_reconnects, manual_disconnects, connect_started_at, consecutive_failures, last_reconnect_attempt, last_seen_activity, state_lock, stop_event), daemon=True),
            threading.Thread(target=watchdog_worker, args=(process, healing_files, reconnect_queue, connected_accounts, in_flight_reconnects, zombie_accounts, connect_started_at, consecutive_failures, last_seen_activity, last_reconnect_attempt, state_lock, stdin_lock, stop_event, True, "", healing_zombie_cooldown, LOGIN_DELAY_MAX), daemon=True),
            threading.Thread(target=keepalive_worker, args=(process, healing_files, help_queue, connected_accounts, last_seen_activity, state_lock, stop_event), daemon=True),
        ]
        for w in workers:
            w.start()
        try:
            for line in process.stdout:
                line = line.strip()
                if not line:
                    continue
                if any(tok in line for tok in HEALING_SKIP_BEFORE_JSON):
                    continue
                try:
                    evt = json.loads(line)
                except Exception:
                    if "player_id" not in line:
                        safe_print(line[:140])
                    continue

                evt_type = evt.get("type", "")
                evt_name = evt.get("name", "")
                evt_msg = str(evt.get("message", ""))
                evt_msg_low = evt_msg.lower()
                acc = evt.get("account", "")
                acc_short = os.path.basename(acc).replace(".json", "") if acc else ""

                if evt_type == "showdown_account_state":
                    if acc:
                        with _showdown_state_lock:
                            _showdown_accounts[acc] = {
                                "silver_count": int(evt.get("silver_count", 0) or 0),
                                "event_active": bool(evt.get("event_active", False)),
                                "cur_cell": int(evt.get("cur_cell", 0) or 0),
                                "vine_cell": int(evt.get("vine_cell", 0) or 0),
                                "updated_at": time.time(),
                            }
                    continue

                _flush_healing_waves()

                is_ready_spam = (
                    evt_type == "log"
                    and (
                        "connected and ready for alliance actions" in evt_msg_low
                        or ("account " in evt_msg_low and "might " in evt_msg_low and "bag:" in evt_msg_low)
                    )
                )
                is_help_spam = (
                    evt_type != "error"
                    and (
                    evt_type == "alliance_help_state"
                    or evt_name in (
                        "Gs2ClguildAssistUpdateNotice",
                        "Gs2ClguildAssistListReply",
                        "Gs2ClguildAssistHelpOtherReply",
                    )
                    or "alliance auto help" in evt_msg_low
                    or "alliance assistance list" in evt_msg_low
                    or "alliance assist record:" in evt_msg_low
                    or "no active assistance request" in evt_msg_low
                    )
                )

                if is_ready_spam:
                    if acc_short and "connected and ready for alliance actions" in evt_msg_low:
                        ready_wave.add(acc_short)
                        last_ready_event_time = time.time()
                elif is_help_spam:
                    if acc_short:
                        last_help_event_time = time.time()
                        if "alliance auto help stopped" in evt_msg_low or "alliance auto help disabled" in evt_msg_low or "alliance auto help started" in evt_msg_low:
                            wave_checked.add(acc_short)
                        if evt_name == "Gs2ClguildAssistHelpOtherReply":
                            wave_helped.add(acc_short)
                        elif evt_type == "alliance_help_state" and evt.get("pending_count", 0) > 0:
                            wave_helped.add(acc_short)
                        elif "helped" in evt_msg_low or "sent help" in evt_msg_low:
                            wave_helped.add(acc_short)
                        elif "alliance assist record:" in evt_msg_low:
                            wave_stats["assist_records"] += 1
                else:
                    is_noisy = (
                        evt_type in NOISY_EVENT_TYPES
                        or "player_id" in line
                        or (evt_type == "log" and any(p in evt_msg_low for p in NOISY_LOG_PHRASES))
                    )
                    if not is_noisy and evt_type != "alliance_assist_request":
                        label = f"[{acc_short}] " if acc_short else ""
                        safe_print(f"{label}{evt_type}: {(evt_name or evt_msg or evt_type)[:140]}")

                if not commands_sent and evt_type == "ready":
                    commands_sent = True
                    threading.Thread(target=initial_login_wave, args=(process, healing_files, stdin_lock, connect_started_at, last_seen_activity, state_lock, stop_event), daemon=True).start()
                    continue

                if evt_type == "showdown_state":
                    st = str(evt.get("state", ""))
                    ev = bool(evt.get("event_active", False))
                    ac = int(evt.get("event_active_accounts", 0) or 0)
                    acted = int(evt.get("acted_accounts", 0) or 0)
                    acts = int(evt.get("total_actions", 0) or 0)
                    skip = int(evt.get("skipped_accounts", 0) or 0)
                    fail = int(evt.get("failed_accounts", 0) or 0)
                    rem_tot = int(evt.get("remaining_silver_total", 0) or 0)
                    rem_acc = int(evt.get("remaining_silver_accounts", 0) or 0)
                    with _showdown_state_lock:
                        _showdown_state["enabled"] = bool(evt.get("enabled", _showdown_state["enabled"]))
                        _showdown_state["event_active"] = ev
                        if st == "completed":
                            _showdown_state["active_accounts"] = ac
                            _showdown_state["remaining_silver_total"] = rem_tot
                            _showdown_state["remaining_silver_accounts"] = rem_acc
                            _showdown_state["completed_ts"] = time.time()
                            _showdown_state["last_summary"] = f"acted={acted} actions={acts} rem={rem_tot}({rem_acc}a) skip={skip} fail={fail}"
                        _showdown_state["last_state"] = st
                    if st == "completed" and (ev or acted > 0 or fail > 0):
                        safe_print(f"[SHOWDOWN] Pass complete: acted={acted} actions={acts} rem={rem_tot}({rem_acc}a) skip={skip} fail={fail} (live={ac})")
                    continue

                if not acc or acc not in valid_accounts:
                    continue

                if evt_type == "disconnected" or (evt_type == "connection" and evt.get("connected") is False) or (evt_type == "log" and any(w in evt_msg_low for w in ("disconnected", "connection closed", "socket closed"))) or (evt_type == "error" and any(w in evt_msg_low for w in ("game server disconnected", "server closed the connection", "socket closed", "connection reset", "unexpected eof"))):
                    with state_lock:
                        zombie_accounts.discard(acc)
                        if acc in manual_disconnects:
                            manual_disconnects.discard(acc)
                            continue
                    schedule_reconnect(acc, reconnect_queue, connected_accounts, in_flight_reconnects, connect_started_at, consecutive_failures, last_reconnect_attempt, state_lock)
                    continue

                if evt_type == "log" and "already connected" in evt_msg_low:
                    with state_lock:
                        connected_accounts.discard(acc)
                        zombie_accounts.add(acc)
                        in_flight_reconnects.discard(acc)
                        manual_disconnects.discard(acc)
                    schedule_reconnect(acc, reconnect_queue, connected_accounts, in_flight_reconnects, connect_started_at, consecutive_failures, last_reconnect_attempt, state_lock)
                    continue

                if (evt_type == "connection" and evt.get("connected") is True) or (evt_type == "log" and "connected and ready" in evt_msg_low):
                    now = time.time()
                    with state_lock:
                        connected_accounts.add(acc)
                        zombie_accounts.discard(acc)
                        in_flight_reconnects.discard(acc)
                        manual_disconnects.discard(acc)
                        connect_started_at.pop(acc, None)
                        consecutive_failures.pop(acc, None)
                        last_seen_activity[acc] = now
                        last_reconnect_attempt[acc] = now
                    send_json(process, stdin_lock, {
                        "action": "alliance_help_mode",
                        "account": acc,
                        "mode": "human",
                    })
                    if not _showdown_drain_active.is_set():
                        help_queue.put(acc)
                    continue

                if evt_type in ("notice", "gift_collect_result", "alliance_tech_result", "guild_state", "alliance_assist_request") or (evt_type == "alliance_help_state" and evt.get("enabled") is True) or "alliance assist record" in evt_msg_low:
                    with state_lock:
                        connected_accounts.add(acc)
                        zombie_accounts.discard(acc)
                        connect_started_at.pop(acc, None)
                        consecutive_failures.pop(acc, None)
                        last_seen_activity[acc] = time.time()

                if not _showdown_drain_active.is_set() and (evt_type == "alliance_assist_request" or (evt_type == "notice" and evt_name == "Gs2ClguildAssistUpdateNotice")):
                    help_queue.put(acc)
        finally:
            _flush_healing_waves(force=True)
            stop_event.set()
            with _healing_handle_lock:
                if _healing_handle["proc"] is process:
                    _healing_handle["proc"] = None
                    _healing_handle["lock"] = None
            process_labels.pop(process.pid, None)
            if process in active_processes:
                active_processes.remove(process)
            for pipe in (process.stdin, process.stdout):
                if pipe:
                    try:
                        pipe.close()
                    except Exception:
                        pass

        code = process.wait()
        if shutting_down:
            break
        safe_print(f"CLI exited with code {code}. Restarting in 10 seconds...")
        time.sleep(10)


def main():
    if "--cpu" in sys.argv[1:] or "--stats" in sys.argv[1:]:
        run_standalone_cpu_check(sample_seconds=2.0)
        return

    _write_startup_snapshot()
    _init_cpu_baseline()

    for d in (DATA_DIR, FARM_DATA_DIR, ACCOUNTS_DIR, FARM_ACCOUNTS_DIR, FARM_PAUSED_DIR):
        os.makedirs(d, exist_ok=True)

    healing_env, farm_env = _build_envs()

    if os.path.exists(BINARY_NAME):
        os.chmod(BINARY_NAME, 0o755)
    else:
        raise FileNotFoundError(f"Missing binary: {BINARY_NAME}")
    if os.path.exists(FARM_BINARY_NAME):
        os.chmod(FARM_BINARY_NAME, 0o755)

    signal.signal(signal.SIGINT, handle_exit_signal)
    signal.signal(signal.SIGTERM, handle_exit_signal)

    threading.Thread(target=console_command_worker, daemon=True).start()
    safe_print("[STATS] Commands: cpu | ram | stats | farm | showdown enable|disable|farm enable|farm disable|drain|drain stop|autodrain on|autodrain off|timer reset|status | backup | backups | reset farmmem | restart farm | reload farm | restart healing")

    if ENABLE_AUTO_FARM:
        start_farm_supervisor(farm_env, skip_startup_delay=False)

    run_healing_loop(healing_env)


if __name__ == "__main__":
    main()
