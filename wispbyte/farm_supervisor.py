from datetime import datetime
import json
import os
import random
import shutil
import subprocess
import threading
import time

# ---------------------------------------------------------------------------
# Farm CLI configuration (edit here & run `reload farm` in Wispbyte console)
# ---------------------------------------------------------------------------
BINARY_NAME = "./FesticalDoomsdayClient.Cli"
FARM_BINARY_NAME = "./FesticalDoomsdayClient.Farm.Cli"
FARM_XDG_DIR = os.path.abspath("./farm_xdg")
FARM_DATA_DIR = os.path.join(FARM_XDG_DIR, "DlsResourceFarm")
FARM_ACCOUNTS_DIR = os.path.abspath("./farm_accounts")
FARM_PAUSED_DIR = os.path.abspath("./farm_paused")
FARM_LOG_FILE = os.path.abspath("./farm.log")
FARM_LOG_MAX_BYTES = 512 * 1024
FARM_CONFIG_FILE = os.path.abspath("./farm_config.json")

RESTART_INTERVAL = 12 * 60 * 60
FARM_RESTART_INTERVAL = RESTART_INTERVAL + 1800
FARM_LOGIN_DELAY_MIN = 5.0
FARM_LOGIN_DELAY_MAX = 8.0

ENABLE_AUTO_FARM = True
MIN_FARM_SLOTS = 3
MAX_FARM_SLOTS = 3
DEFAULT_MARCH_CAP = 40000
MAX_TROOPS_PER_MARCH = 40000
FARM_RESOURCES = [1, 2, 1]
FARM_RESOURCE_CYCLE = [1, 2]
FARM_NODE_LEVEL = 0
FARM_ROTATE_RESOURCES_ON_REJECT = False
FARM_STAGGER_RESOURCE_ORDER = True
PREFERRED_ENGINE_TROOP_ID = 113
FARM_HUMAN_SIMULATE = True
FARM_AUTO_DISCONNECT = False
FARM_SCAN_INTERVAL = 60.0
FARM_ROSTER_SETTLE_SECONDS = 5.0
FARM_ROSTER_FALLBACK_SECONDS = 35.0
FARM_STALL_REPLAN_SECONDS = 1200.0
FARM_STALL_RECONNECT_SECONDS = 2400.0
FARM_ACTIVE_STALL_RECONNECT_SECONDS = 18000.0
FARM_MARCH_MISMATCH_RECONNECT_SECONDS = 480.0
FARM_MARCH_MISMATCH_QUIET_SECONDS = 90.0
FARM_MARCH_MISMATCH_COOLDOWN_SECONDS = 1800.0
FARM_MARCH_MISMATCH_LOGIN_GRACE_SECONDS = 180.0
FARM_ARMY_BUSY_FRESH_SECONDS = 300.0
FARM_ARMY_BUSY_EMPTY_HOLD_SECONDS = 600.0
FARM_ARMY_BUSY_MAX_HOLD_SECONDS = 3600.0
FARM_SLOT_ARMY_BUSY_ROTATE_SECONDS = 900.0
FARM_SLOT_ARMY_BUSY_ROTATE_HITS = 25
FARM_RETURN_LOCK_SECONDS = 900.0
FARM_HUMAN_WAIT_LOCK_SECONDS = 120.0
FARM_WAITING_FORMATION_TIMEOUT_SECONDS = 180.0
FARM_SINGLE_HERO_RETRY_SECONDS = 7200.0
FARM_DISPATCH_TURN_TIMEOUT = 20.0
FARM_DISPATCH_GAP_SECONDS = 3.5
FARM_CONFIG_STAT_INTERVAL = 10.0
FARM_WATCHDOG_FAST_SECONDS = 3.0
FARM_WATCHDOG_IDLE_SECONDS = 20.0
FARM_REJECT_REPLAN_COOLDOWN = 30.0
FARM_5607_REPLAN_COOLDOWN = 20.0
FARM_5607_MAX_H2_SWAPS = 2
FARM_5607_MAX_LEAD_ROTATIONS = 2
FARM_5607_EXHAUSTED_BACKOFF_SECONDS = 300.0
FARM_5607_MAX_BACKOFF_SECONDS = 1800.0
FARM_REJECTED_LEAD_TTL_SECONDS = 1800.0
FARM_PAIR_MEMORY_FILE = os.path.abspath("./farm_pair_memory.json")
FARM_BAD_PAIR_BASE_TTL_SECONDS = 1800.0
FARM_BAD_PAIR_MAX_TTL_SECONDS = 14400.0
FARM_BAD_PAIR_FAIL_THRESHOLD = 2
FARM_ARMY_BUSY_PAUSE_SECONDS = 180.0
FARM_GENERIC_ERR_PAUSE_SECONDS = 300.0
FARM_GENERIC_ERR_PAUSE_THRESHOLD = 4
FARM_5042_MAX_SWAPS = 2
FARM_5602_MAX_SWAPS = 2
FARM_5602_PAUSE_SECONDS = 300.0
FARM_MIN_TROOPS_HIGH_THRESHOLD = 50000
FARM_MIN_TROOPS_HIGH = 10000
FARM_MIN_TROOPS_LOW = 5000
FARM_REJECT_RECONNECT_THRESHOLD = 6
FARM_REJECT_RECONNECT_MIN_SECONDS = 180.0
HERO_BUSY_COOLDOWN = 300.0
FARM_HERO_BUSY_ESCAPE_SECONDS = 180.0
FARM_HERO_BUSY_ESCAPE_HITS = 4
FARM_HERO_BUSY_PAUSE_SECONDS = 300.0
FARM_HERO_BUSY_PAUSE_COOLDOWN = 180.0
FARM_HERO_BUSY_RECONNECT_SECONDS = 600.0
FARM_HERO_BUSY_RECONNECT_HITS = 10
FARM_TROOP_TRIM_FACTORS = [1.0]
FARM_STATUS_REPEAT_LOG_SECONDS = 120.0
FARM_STARTUP_DELAY = 135.0

# v5 safeguards, Safe Fallback circuit breaker & rate limiting
FARM_USE_SAFE_MODE_DEFAULT = False
FARM_SAFE_MODE_DURATION_SECONDS = 1800.0
FARM_SAFE_MODE_ERROR_THRESHOLD = 2
FARM_SAFE_MODE_EXC_THRESHOLD = 3
FARM_SAFE_MODE_WINDOW_SECONDS = 600.0
FARM_CLI_ERR_RETRY_COOLDOWN = 45.0
FARM_GLOBAL_BLIP_WINDOW_SECONDS = 180.0
FARM_GLOBAL_BLIP_GRACE_SECONDS = 120.0
FARM_GLOBAL_BLIP_MIN_ACCOUNTS = 2
FARM_PLAN_MIN_SEND_GAP_SECONDS = 8.0
FARM_PLAN_DEDUP_SECONDS = 60.0
FARM_SUPERVISOR_VERSION = "v5"
FARM_SUPERVISOR_REV = "rev 11"
FARM_ASSISTANT_MIN_STAR = 3
FARM_TROOP_GROWTH_REPLAN_MIN = 500
FARM_TROOP_GROWTH_REPLAN_COOLDOWN = 60.0
FARM_ARMY_LOG_DELTA_MIN = 500
# Temporary diagnostic: log distinct raw `army` JSON packets (capped per account) so we can inspect server fields.
# Set to False or remove once troop reporting is confirmed.
FARM_LOG_RAW_ARMY = False
FARM_RAW_ARMY_MAX_PER_ACC = 3
# Proven working pairs from logs first: (1015, 1022) and (1005, 1004)
PREFERRED_FARM_HEROES = [1015, 1022, 1005, 1004, 1024, 1025, 1001, 1002]

ENABLE_FARM_TRAIN = True
FARM_TRAIN_ALL_ACCOUNTS = True
FARM_TRAIN_ACCOUNTS = set()
FARM_TRAIN_EXCLUDE_ACCOUNTS = set()
FARM_TRAIN_COUNT = 0

# Secondary tasks (gathering always takes priority; alliance helps stay permanently OFF)
ENABLE_FARM_GIFT_COLLECT = True
ENABLE_FARM_ALLIANCE_TECH = True
ENABLE_FARM_SHOWDOWN = False
FARM_SHOWDOWN_INTERVAL = 30 * 60              # Every 30 mins (auto-skips if event not live)
FARM_SECONDARY_START_DELAY = 30 * 60          # First sweep 30 mins after login
FARM_GIFT_COLLECT_INTERVAL = 6 * 60 * 60      # Every 6 hours (same as healing bots)
FARM_ALLIANCE_TECH_INTERVAL = 20 * 30 * 60    # Every 10 hours / 20x30m (same as healing bots)
FARM_SECONDARY_WINDOW_SECONDS = 300.0         # Max active window per sweep (matches main.py)
FARM_SECONDARY_QUIET_SECONDS = 90.0           # Require quiet farm window before starting sweep
FARM_SECONDARY_LOGIN_GRACE_SECONDS = 120.0    # Require recent login to finish MapData/dispatch
FARM_SECONDARY_RETRY_SECONDS = 120.0          # Defer/retry delay when farming is busy
FARM_SECONDARY_TASK_GAP_SECONDS = 30.0        # Quiet gap between gift sweep and tech sweep
FARM_SECONDARY_DONE_GRACE_SECONDS = 2.0       # Brief grace after last result before turning off
FARM_SECONDARY_POLL_SECONDS = 1.0             # Fast abort check while a secondary sweep runs

farm_zombie_cooldown = [0.0]
farm_log_lock = threading.Lock()
_farm_log_fh = None
_farm_log_writes = 0
farm_config_lock = threading.Lock()
_farm_cfg_cache = None
_farm_cfg_mtime = None
_farm_cfg_err_mtime = None
_farm_cfg_last_stat = 0.0

# ---------------------------------------------------------------------------
# Shared bindings injected by main.py via start(shared, ...)
# (Defaults below keep standalone imports/unit tests working cleanly.)
# ---------------------------------------------------------------------------
active_processes = []
process_labels = {}
_is_shutting_down = lambda: False
safe_print = lambda msg: print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)
scan_json_dir = None
write_accounts_json = None
send_json = None
UniqueQueue = None
reconnect_worker = None
watchdog_worker = None
initial_login_wave = None
restart_after_delay = None
schedule_reconnect = None

NOISY_EVENT_TYPES = {
    "transport_info", "bag_item", "bag_items", "account_stats",
    "alliance_tech_status", "refinery_building", "bounty_tickets",
    "bounty_turntable", "special_vehicles", "heroes", "army", "guild_state",
    "city_queue_state", "gift_collect_state", "alliance_tech_state",
    "alliance_help_state", "alliance_assist_request", "survivor_hire_notice",
    "showdown_state",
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


def _should_stop(stop_flag=None):
    if stop_flag is not None and stop_flag.is_set():
        return True
    try:
        return bool(_is_shutting_down())
    except Exception:
        return False

# ---------------------------------------------------------------------------
# v5: Adaptive per-account hero-pair memory + Safe Mode circuit breaker
# ---------------------------------------------------------------------------
_pair_mem_lock = threading.Lock()
_pair_mem_cache = None
_pair_mem_dirty = False
_pair_mem_last_save = 0.0
_live_status_lock = threading.Lock()
_live_5607_times = {}      # acc_key -> [timestamps within last 3600s]
_live_5602_times = {}      # acc_key -> [timestamps within last 3600s]
_live_paused_slots = {}    # (acc_key, slot_idx) -> {"until": ts, "reason": str, "strikes": int}
_live_safe_mode_lock = threading.Lock()
_safe_mode_until = {}          # acc_key -> expiry ts
_safe_mode_reasons = {}        # acc_key -> reason str
_global_safe_mode_until = [0.0]
_global_safe_mode_reason = [""]
_cli_plan_err_times = {}       # acc_key -> [timestamps]
_supervisor_exc_times = []     # [timestamps]
_supervisor_exc_last_log = {}  # key -> last_ts
_recent_dc_events = []         # [(ts, acc_key)]
_live_secondary_status = {
    "gift_next": 0.0,
    "tech_next": 0.0,
    "active": None,
    "deferred_reason": "",
    "gift_done": 0,
    "tech_done": 0,
    "showdown_next": 0.0,
    "showdown_last": "",
}

_sd_drain_lock = threading.Lock()
_sd_drain_active = False
_sd_acc_states = {}
_sd_last_completed = {"ts": 0.0, "event_active": False, "live": 0, "remaining_silver_total": 0, "remaining_silver_accounts": 0}
_sd_live_handle = None
_sd_drain_hold_logged = False


def is_showdown_drain_active():
    with _sd_drain_lock:
        return _sd_drain_active


def trigger_showdown_drain_now():
    h = _sd_live_handle
    if h is None:
        return False
    proc, send_lock, _ = h.snapshot_process()
    if proc is None or proc.poll() is not None or send_lock is None:
        return False
    send_json(proc, send_lock, {"action": "showdown_auto_set", "enabled": True})
    send_json(proc, send_lock, {"action": "showdown_drain_now"})
    return True


def set_showdown_drain_mode(active):
    global _sd_drain_active, _sd_drain_hold_logged
    flag = bool(active)
    with _sd_drain_lock:
        _sd_drain_active = flag
        if flag:
            _sd_drain_hold_logged = False
    if flag:
        ok = trigger_showdown_drain_now()
        log_farm("[FARM] [SHOWDOWN DRAIN] ACTIVE: new dispatches & secondary sweeps paused; draining silver dice to 0 (alliance_help stays OFF).")
        return ok
    h = _sd_live_handle
    if h is not None:
        proc, send_lock, _ = h.snapshot_process()
        if proc is not None and proc.poll() is None and send_lock is not None:
            send_json(proc, send_lock, {"action": "showdown_auto_set", "enabled": False})  # always off on drain exit
    log_farm("[FARM] [SHOWDOWN DRAIN] ENDED: normal farm dispatches & secondary sweeps resumed (alliance_help stays OFF).")
    return True


def get_showdown_drain_status():
    with _sd_drain_lock:
        accs = dict(_sd_acc_states)
        comp = dict(_sd_last_completed)
        act = _sd_drain_active
    rem_total = sum(int(v.get("silver_count", 0) or 0) for v in accs.values())
    rem_accs = sum(1 for v in accs.values() if int(v.get("silver_count", 0) or 0) > 0)
    ev_any = any(bool(v.get("event_active", False)) for v in accs.values()) or bool(comp.get("event_active", False))
    return {
        "active": act,
        "accounts": accs,
        "account_count": len(accs),
        "remaining_silver_total": rem_total,
        "remaining_silver_accounts": rem_accs,
        "event_active": ev_any,
        "completed": comp,
    }


def _prune_ts_list(arr, cutoff):
    return [t for t in arr if t >= cutoff]


def _record_disconnect_event(acc, now=None):
    ts = now if now is not None else time.time()
    ak = _account_key(acc)
    with _live_safe_mode_lock:
        _recent_dc_events.append((ts, ak))
        cutoff = ts - (FARM_GLOBAL_BLIP_WINDOW_SECONDS + FARM_GLOBAL_BLIP_GRACE_SECONDS)
        _recent_dc_events[:] = [(t, a) for t, a in _recent_dc_events if t >= cutoff]


def _is_global_blip_active(now=None):
    ts = now if now is not None else time.time()
    cutoff = ts - (FARM_GLOBAL_BLIP_WINDOW_SECONDS + FARM_GLOBAL_BLIP_GRACE_SECONDS)
    with _live_safe_mode_lock:
        recent = [(t, a) for t, a in _recent_dc_events if t >= cutoff]
        _recent_dc_events[:] = recent
        accs = {a for t, a in recent if t >= ts - FARM_GLOBAL_BLIP_WINDOW_SECONDS}
        return len(accs) >= FARM_GLOBAL_BLIP_MIN_ACCOUNTS


def _is_safe_mode(acc=None, farm_cfg=None, now=None):
    ts = now if now is not None else time.time()
    if farm_cfg is not None and farm_cfg.get("safe_mode", FARM_USE_SAFE_MODE_DEFAULT):
        return True
    with _live_safe_mode_lock:
        if _global_safe_mode_until[0] > ts:
            return True
        if acc:
            ak = _account_key(acc)
            if _safe_mode_until.get(ak, 0.0) > ts:
                return True
            if ak in _safe_mode_until:
                _safe_mode_until.pop(ak, None)
                _safe_mode_reasons.pop(ak, None)
    return False


def _enter_safe_mode(acc, reason, now=None, duration=FARM_SAFE_MODE_DURATION_SECONDS, is_global=False):
    ts = now if now is not None else time.time()
    if is_global:
        with _live_safe_mode_lock:
            already = _global_safe_mode_until[0] > ts
            _global_safe_mode_until[0] = max(_global_safe_mode_until[0], ts + duration)
            _global_safe_mode_reason[0] = str(reason)[:160]
        if not already:
            log_farm(f"[FARM] SAFE MODE (GLOBAL) enabled for {int(duration)}s: {reason}")
        return
    ak = _account_key(acc)
    acc_short = os.path.basename(str(acc or "")).replace(".json", "") or ak
    with _live_safe_mode_lock:
        already = _safe_mode_until.get(ak, 0.0) > ts
        _safe_mode_until[ak] = max(_safe_mode_until.get(ak, 0.0), ts + duration)
        _safe_mode_reasons[ak] = str(reason)[:160]
    if not already:
        log_farm(f"[FARM] [{acc_short}] SAFE MODE enabled for {int(duration)}s: {reason}")


def _exit_safe_mode(acc, reason="healthy dispatch"):
    ak = _account_key(acc)
    acc_short = os.path.basename(str(acc or "")).replace(".json", "") or ak
    exited = False
    with _live_safe_mode_lock:
        if ak in _safe_mode_until:
            _safe_mode_until.pop(ak, None)
            _safe_mode_reasons.pop(ak, None)
            _cli_plan_err_times.pop(ak, None)
            exited = True
    if exited:
        log_farm(f"[FARM] [{acc_short}] Exited Safe Mode ({reason}); resuming adaptive v5.")


def _record_cli_plan_error(acc, message, now=None):
    ts = now if now is not None else time.time()
    ak = _account_key(acc)
    with _live_safe_mode_lock:
        arr = _cli_plan_err_times.setdefault(ak, [])
        arr.append(ts)
        arr = _prune_ts_list(arr, ts - FARM_SAFE_MODE_WINDOW_SECONDS)
        _cli_plan_err_times[ak] = arr
        hit_count = len(arr)
    if hit_count >= FARM_SAFE_MODE_ERROR_THRESHOLD:
        _enter_safe_mode(acc, f"{hit_count} CLI farm_plan errors: {str(message)[:80]}", now=ts)
    return hit_count


def _record_supervisor_exception(context, exc, acc=None, now=None):
    ts = now if now is not None else time.time()
    key = (context, _account_key(acc) if acc else "")
    should_log = False
    with _live_safe_mode_lock:
        _supervisor_exc_times.append(ts)
        _supervisor_exc_times[:] = _prune_ts_list(_supervisor_exc_times, ts - FARM_SAFE_MODE_WINDOW_SECONDS)
        exc_count = len(_supervisor_exc_times)
        if ts - _supervisor_exc_last_log.get(key, 0.0) >= 60.0:
            _supervisor_exc_last_log[key] = ts
            should_log = True
    if should_log:
        lbl = f"[{os.path.basename(str(acc)).replace('.json', '')}] " if acc else ""
        log_farm(f"[FARM] {lbl}Guard caught exception in {context}: {type(exc).__name__}: {exc}")
    if acc:
        _enter_safe_mode(acc, f"exception in {context}: {type(exc).__name__}", now=ts)
    if exc_count >= FARM_SAFE_MODE_EXC_THRESHOLD:
        _enter_safe_mode(None, f"{exc_count} exceptions in {int(FARM_SAFE_MODE_WINDOW_SECONDS)}s (last: {context})", now=ts, is_global=True)


def _reset_safe_mode_state():
    with _live_safe_mode_lock:
        _safe_mode_until.clear()
        _safe_mode_reasons.clear()
        _global_safe_mode_until[0] = 0.0
        _global_safe_mode_reason[0] = ""
        _cli_plan_err_times.clear()
        _supervisor_exc_times.clear()
        _supervisor_exc_last_log.clear()
        _recent_dc_events.clear()


def _pair_key(h1, h2):
    return f"{int(h1)},{int(h2)}"


def _load_pair_memory():
    global _pair_mem_cache
    with _pair_mem_lock:
        if _pair_mem_cache is not None:
            return _pair_mem_cache
        data = {}
        try:
            if os.path.exists(FARM_PAIR_MEMORY_FILE):
                with open(FARM_PAIR_MEMORY_FILE, "r", encoding="utf-8") as fh:
                    loaded = json.load(fh)
                if isinstance(loaded, dict):
                    data = {
                        str(ak).strip().lower(): {
                            "good": ent.get("good", {}) if isinstance(ent.get("good"), dict) else {},
                            "bad": ent.get("bad", {}) if isinstance(ent.get("bad"), dict) else {},
                        }
                        for ak, ent in loaded.items()
                        if isinstance(ent, dict)
                    }
        except Exception as exc:
            try:
                if os.path.exists(FARM_PAIR_MEMORY_FILE):
                    bak = f"{FARM_PAIR_MEMORY_FILE}.corrupt.{int(time.time())}"
                    os.replace(FARM_PAIR_MEMORY_FILE, bak)
                    safe_print(f"[FARM] Corrupt pair memory backed up to {os.path.basename(bak)} ({exc}); starting fresh.")
            except Exception:
                pass
            data = {}
        _pair_mem_cache = data
        return _pair_mem_cache


def _save_pair_memory(force=False):
    global _pair_mem_dirty, _pair_mem_last_save
    with _pair_mem_lock:
        if _pair_mem_cache is None:
            return
        now = time.time()
        if not force and (not _pair_mem_dirty or (now - _pair_mem_last_save) < 15.0):
            return
        try:
            for ak_ent in _pair_mem_cache.values():
                bad_map = ak_ent.get("bad")
                if isinstance(bad_map, dict):
                    exp_keys = [
                        pk for pk, info in bad_map.items()
                        if isinstance(info, dict) and float(info.get("until", 0.0)) > 0.0 and float(info.get("until", 0.0)) <= now
                    ]
                    for pk in exp_keys:
                        del bad_map[pk]
            tmp = FARM_PAIR_MEMORY_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(_pair_mem_cache, fh, indent=2, sort_keys=True)
            os.replace(tmp, FARM_PAIR_MEMORY_FILE)
            _pair_mem_dirty = False
            _pair_mem_last_save = now
        except Exception:
            pass


def _acct_pair_entry(acc):
    mem = _load_pair_memory()
    ak = _account_key(acc)
    with _pair_mem_lock:
        ent = mem.setdefault(ak, {"good": {}, "bad": {}})
        ent.setdefault("good", {})
        ent.setdefault("bad", {})
        return ent


def _record_good_pair(acc, h1, h2, now=None, troop_count=0):
    global _pair_mem_dirty
    h1, h2 = _parse_int(h1), _parse_int(h2)
    if h1 <= 0 or h2 <= 0:
        return
    ts = now if now is not None else time.time()
    tc = max(0, _parse_int(troop_count))
    ent = _acct_pair_entry(acc)
    pk = _pair_key(h1, h2)
    with _pair_mem_lock:
        g = ent["good"].setdefault(pk, {"wins": 0, "last_ok": 0.0})
        g["wins"] = int(g.get("wins", 0)) + 1
        g["last_ok"] = ts
        if tc > int(g.get("max_troops", 0)):
            g["max_troops"] = tc
        ent["bad"].pop(pk, None)
        _pair_mem_dirty = True
    _save_pair_memory()


def _record_bad_pair(acc, h1, h2, now=None, force_ban=False):
    global _pair_mem_dirty
    h1, h2 = _parse_int(h1), _parse_int(h2)
    if h1 <= 0 or h2 <= 0:
        return False
    ts = now if now is not None else time.time()
    ent = _acct_pair_entry(acc)
    pk = _pair_key(h1, h2)
    # v5: Do not poison previously proven-good pairs during a multi-account network blip
    if _is_global_blip_active(ts):
        with _pair_mem_lock:
            good_info = ent["good"].get(pk)
            if isinstance(good_info, dict) and int(good_info.get("wins", 0)) >= 2:
                return False
    banned_now = False
    with _pair_mem_lock:
        b = ent["bad"].setdefault(pk, {"fails": 0, "strikes": 0, "until": 0.0})
        b["fails"] = int(b.get("fails", 0)) + 1
        if force_ban or b["fails"] >= FARM_BAD_PAIR_FAIL_THRESHOLD:
            strikes = int(b.get("strikes", 0)) + 1
            b["strikes"] = strikes
            b["fails"] = 0
            ttl = min(FARM_BAD_PAIR_MAX_TTL_SECONDS, FARM_BAD_PAIR_BASE_TTL_SECONDS * (2 ** max(0, strikes - 1)))
            b["until"] = ts + ttl
            banned_now = True
        _pair_mem_dirty = True
    if banned_now:
        _save_pair_memory(force=True)
    return banned_now


def _get_pair_hints(acc, now=None, hero_meta=None):
    ts = now if now is not None else time.time()
    ent = _acct_pair_entry(acc)
    meta = hero_meta if isinstance(hero_meta, dict) else {}
    good_list = []
    bad_set = set()
    dirty = False
    global _pair_mem_dirty
    with _pair_mem_lock:
        for pk, info in ent["good"].items():
            parts = pk.split(",")
            if len(parts) == 2:
                h1, h2 = _parse_int(parts[0]), _parse_int(parts[1])
                if h1 > 0 and h2 > 0:
                    m1 = meta.get(h1) or {}
                    m2 = meta.get(h2) or {}
                    l1 = _parse_int(m1.get("level"), 0)
                    l2 = _parse_int(m2.get("level"), 0)
                    s1 = _parse_int(m1.get("star"), 0)
                    s2 = _parse_int(m2.get("star"), 0)
                    good_list.append((
                        h1, h2,
                        int(info.get("max_troops", 0)),
                        l1 + l2,
                        l1,
                        s1,
                        s1 + s2,
                        int(info.get("wins", 0)),
                        float(info.get("last_ok", 0.0)),
                    ))
        expired = []
        for pk, info in ent["bad"].items():
            until = float(info.get("until", 0.0))
            if until > ts:
                parts = pk.split(",")
                if len(parts) == 2:
                    h1, h2 = _parse_int(parts[0]), _parse_int(parts[1])
                    if h1 > 0 and h2 > 0:
                        bad_set.add((h1, h2))
            elif until > 0.0 and until <= ts:
                expired.append(pk)
        for pk in expired:
            del ent["bad"][pk]
            dirty = True
        if dirty:
            _pair_mem_dirty = True
    # Prefer highest proven march capacity, then strongest heroes (level/stars), then wins/recency.
    good_list.sort(key=lambda x: (-x[2], -x[3], -x[4], -x[5], -x[6], -x[7], -x[8]))
    good_pairs = [(h1, h2) for h1, h2, *_ in good_list if (h1, h2) not in bad_set]
    return good_pairs, bad_set


def _record_5607_hit(acc, now=None):
    ts = now if now is not None else time.time()
    ak = _account_key(acc)
    with _live_status_lock:
        arr = _live_5607_times.setdefault(ak, [])
        arr.append(ts)
        cutoff = ts - 3600.0
        _live_5607_times[ak] = [t for t in arr if t >= cutoff]


def _record_5602_hit(acc, now=None):
    ts = now if now is not None else time.time()
    ak = _account_key(acc)
    with _live_status_lock:
        arr = _live_5602_times.setdefault(ak, [])
        arr.append(ts)
        cutoff = ts - 3600.0
        _live_5602_times[ak] = [t for t in arr if t >= cutoff]


def _set_live_paused(acc, s_idx, entry):
    ak = _account_key(acc)
    with _live_status_lock:
        if entry is None:
            _live_paused_slots.pop((ak, s_idx), None)
        else:
            _live_paused_slots[(ak, s_idx)] = dict(entry)


def reset_pair_memory():
    global _pair_mem_cache, _pair_mem_dirty
    with _pair_mem_lock:
        _pair_mem_cache = {}
        _pair_mem_dirty = True
    _save_pair_memory(force=True)
    _reset_safe_mode_state()
    return "[FARM] Cleared learned hero-pair memory (farm_pair_memory.json) & reset Safe Mode state."


def get_status_summary():
    now = time.time()
    lines = [f"[FARM] Status summary ({FARM_SUPERVISOR_VERSION} {FARM_SUPERVISOR_REV}):"]
    with _live_safe_mode_lock:
        if _global_safe_mode_until[0] > now:
            rem_g = max(0, int(_global_safe_mode_until[0] - now))
            lines.append(f"  - SAFE MODE (GLOBAL): {rem_g}s left ({_global_safe_mode_reason[0]})")
        for ak, until_ts in sorted(_safe_mode_until.items()):
            if until_ts > now:
                rem_a = max(0, int(until_ts - now))
                lines.append(f"  - SAFE MODE {ak}: {rem_a}s left ({_safe_mode_reasons.get(ak, '')})")
        cutoff_b = now - (FARM_GLOBAL_BLIP_WINDOW_SECONDS + FARM_GLOBAL_BLIP_GRACE_SECONDS)
        blip_accs = {a for t, a in _recent_dc_events if t >= cutoff_b}
        if len(blip_accs) >= FARM_GLOBAL_BLIP_MIN_ACCOUNTS:
            lines.append(f"  - Network blip guard ACTIVE ({len(blip_accs)} accounts recently dropped; proven pairs protected)")
    with _live_status_lock:
        cutoff = now - 3600.0
        for ak, arr in sorted(_live_5607_times.items()):
            recent = [t for t in arr if t >= cutoff]
            lines.append(f"  - {ak}: error_5607 last 1h = {len(recent)}")
        if not _live_5607_times:
            lines.append("  - error_5607 last 1h = 0")
        for ak, arr in sorted(_live_5602_times.items()):
            recent = [t for t in arr if t >= cutoff]
            if recent:
                lines.append(f"  - {ak}: error_5602 last 1h = {len(recent)}")
        paused_items = [(k, v) for k, v in sorted(_live_paused_slots.items()) if v.get("until", 0.0) > now]
        if paused_items:
            for (ak, s_idx), v in paused_items:
                rem = max(0, int(v["until"] - now))
                lines.append(f"  - PAUSED {ak} S{s_idx + 1}: {rem}s left ({v.get('reason', 'backoff')}, strike {v.get('strikes', 1)})")
        else:
            lines.append("  - Paused slots: none")
    mem = _load_pair_memory()
    with _pair_mem_lock:
        for ak, ent in sorted(mem.items()):
            goods = sorted(ent.get("good", {}).items(), key=lambda kv: -kv[1].get("wins", 0))[:4]
            bads = [(k, max(0, int(v.get("until", 0.0) - now))) for k, v in ent.get("bad", {}).items() if v.get("until", 0.0) > now]
            g_str = ", ".join(f"({k})x{v.get('wins', 0)}" for k, v in goods) or "none"
            b_str = ", ".join(f"({k})[{rem}s]" for k, rem in bads) or "none"
            lines.append(f"  - {ak} pairs | good: {g_str} | bad: {b_str}")
    try:
        cfg_sec = load_farm_config()
    except Exception:
        cfg_sec = {}
    g_on = cfg_sec.get("enable_gift_collect", ENABLE_FARM_GIFT_COLLECT)
    t_on = cfg_sec.get("enable_alliance_tech", ENABLE_FARM_ALLIANCE_TECH)
    s_on = cfg_sec.get("enable_showdown", ENABLE_FARM_SHOWDOWN)
    with _live_status_lock:
        g_next = _live_secondary_status.get("gift_next", 0.0)
        t_next = _live_secondary_status.get("tech_next", 0.0)
        s_next = _live_secondary_status.get("showdown_next", 0.0)
        s_last = _live_secondary_status.get("showdown_last") or ""
        sec_act = _live_secondary_status.get("active")
        sec_def = _live_secondary_status.get("deferred_reason") or ""
    def _fmt_due(enabled, nxt):
        if not enabled:
            return "off"
        if nxt <= 0.0:
            return "waiting_login"
        rem_s = int(max(0.0, nxt - now))
        if rem_s <= 0:
            return "due"
        if rem_s >= 3600:
            return f"in {rem_s // 3600}h{(rem_s % 3600) // 60:02d}m"
        return f"in {max(1, (rem_s + 59) // 60)}m"
    sec_line = f"  - Secondary: gifts={_fmt_due(g_on, g_next)} | tech={_fmt_due(t_on, t_next)} | showdown={_fmt_due(s_on, s_next)} | alliance_help=OFF"
    if is_showdown_drain_active():
        sec_line += " [DRAIN ACTIVE]"
    if sec_act:
        sec_line += f" (running {sec_act})"
    elif sec_def:
        sec_line += f" (deferred: {sec_def})"
    if s_last:
        sec_line += f" [last showdown: {s_last}]"
    lines.append(sec_line)
    return "\n".join(lines)



def _bind_shared(shared):
    global active_processes, process_labels, _is_shutting_down
    global safe_print, scan_json_dir, write_accounts_json, send_json
    global UniqueQueue, reconnect_worker, watchdog_worker
    global initial_login_wave, restart_after_delay, schedule_reconnect
    active_processes = shared["active_processes"]
    process_labels = shared["process_labels"]
    _is_shutting_down = shared["is_shutting_down"]
    safe_print = shared["safe_print"]
    scan_json_dir = shared["scan_json_dir"]
    write_accounts_json = shared["write_accounts_json"]
    send_json = shared["send_json"]
    UniqueQueue = shared["UniqueQueue"]
    reconnect_worker = shared["reconnect_worker"]
    watchdog_worker = shared["watchdog_worker"]
    initial_login_wave = shared["initial_login_wave"]
    restart_after_delay = shared["restart_after_delay"]
    schedule_reconnect = shared["schedule_reconnect"]


def _close_farm_log():
    global _farm_log_fh
    with farm_log_lock:
        if _farm_log_fh is not None:
            try:
                _farm_log_fh.close()
            except OSError:
                pass
            _farm_log_fh = None


def _terminate_proc_clean(proc, send_lock, wait_shutdown=10, wait_term=5):
    if proc is None or proc.poll() is not None:
        return
    if send_json is not None and send_lock is not None:
        send_json(proc, send_lock, {"action": "shutdown"})
    try:
        proc.wait(timeout=wait_shutdown)
        return
    except Exception:
        pass
    try:
        proc.terminate()
        proc.wait(timeout=wait_term)
        return
    except Exception:
        pass
    try:
        proc.kill()
        proc.wait(timeout=3)
    except Exception:
        pass


class FarmHandle:
    """Lifecycle handle returned to main.py for isolated restart and hot reload."""

    def __init__(self):
        self.stop_event = threading.Event()
        self._lock = threading.Lock()
        self._proc = None
        self._send_lock = None
        self._proc_stop = None
        self.thread = None

    def set_process(self, proc, send_lock, proc_stop):
        with self._lock:
            self._proc = proc
            self._send_lock = send_lock
            self._proc_stop = proc_stop

    def clear_process(self, proc):
        with self._lock:
            if self._proc is proc:
                self._proc = None
                self._send_lock = None
                self._proc_stop = None

    def snapshot_process(self):
        with self._lock:
            return self._proc, self._send_lock, self._proc_stop

    def restart_cli(self, reason="Manual restart"):
        proc, send_lock, proc_stop = self.snapshot_process()
        if proc is None or proc.poll() is not None:
            safe_print(f"[FARM] {reason}: Farm CLI is not currently running.")
            return False
        safe_print(f"[FARM] {reason}: restarting Farm CLI only (Healing stays online)...")
        if proc_stop is not None:
            proc_stop.set()
        _terminate_proc_clean(proc, send_lock)
        return True

    def stop(self, reason="Reload", timeout=20.0):
        self.stop_event.set()
        proc, send_lock, proc_stop = self.snapshot_process()
        if proc_stop is not None:
            proc_stop.set()
        if proc is not None and proc.poll() is None:
            safe_print(f"[FARM] {reason}: stopping Farm CLI cleanly (Healing stays online)...")
            _terminate_proc_clean(proc, send_lock)
        t = self.thread
        if t is not None and t.is_alive() and t is not threading.current_thread():
            t.join(timeout=timeout)
        _close_farm_log()


def _account_key(acc_path):
    return os.path.basename(str(acc_path or "")).strip().lower()


def is_farm_train_account(acc_path, farm_cfg=None):
    base = _account_key(acc_path)
    if not base:
        return False
    stem = base[:-5] if base.endswith(".json") else base

    cfg = farm_cfg if farm_cfg is not None else load_farm_config()
    train_all = cfg.get("train_all_accounts", FARM_TRAIN_ALL_ACCOUNTS)

    if train_all:
        excluded = set()
        for entry in FARM_TRAIN_EXCLUDE_ACCOUNTS:
            e = str(entry).strip().lower()
            if e:
                excluded.add(e)
                excluded.add(e[:-5] if e.endswith(".json") else e)
        return base not in excluded and stem not in excluded

    allowed = set()
    for entry in FARM_TRAIN_ACCOUNTS:
        e = str(entry).strip().lower()
        if e:
            allowed.add(e)
            allowed.add(e[:-5] if e.endswith(".json") else e)
    return base in allowed or stem in allowed


def _popen_farm_low_prio(cmd, env):
    env = dict(env)
    env["FESTICALDOOMSDAY_SHOWDOWN_ROB"] = "1"
    env["FESTICALDOOMSDAY_SHOWDOWN_ROB_MAX"] = "100"
    nice_path = shutil.which("nice")
    full_cmd = [nice_path, "-n", "19", *cmd] if nice_path else list(cmd)
    return subprocess.Popen(
        full_cmd,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )


def log_farm(msg_out, console_msg=None):
    global _farm_log_fh, _farm_log_writes
    if console_msg is None:
        safe_print(msg_out)
    elif console_msg:
        safe_print(console_msg)
    ts = datetime.now().strftime("%H:%M:%S")
    with farm_log_lock:
        try:
            _farm_log_writes += 1
            if _farm_log_writes >= 50:
                _farm_log_writes = 0
                if os.path.exists(FARM_LOG_FILE) and os.path.getsize(FARM_LOG_FILE) >= FARM_LOG_MAX_BYTES:
                    if _farm_log_fh is not None:
                        _farm_log_fh.close()
                        _farm_log_fh = None
                    backup = FARM_LOG_FILE + ".1"
                    if os.path.exists(backup):
                        os.remove(backup)
                    os.replace(FARM_LOG_FILE, backup)
            if _farm_log_fh is None or _farm_log_fh.closed:
                _farm_log_fh = open(FARM_LOG_FILE, "a", encoding="utf-8", buffering=1)
            _farm_log_fh.write(f"[{ts}] {msg_out}\n")
        except OSError:
            if _farm_log_fh is not None:
                try:
                    _farm_log_fh.close()
                except OSError:
                    pass
                _farm_log_fh = None


def _extract_list(evt, keys):
    for k in keys:
        val = evt.get(k)
        if isinstance(val, list):
            return val
    return []


def _parse_int(val, default=0):
    try:
        return int(val)
    except (TypeError, ValueError):
        return default


def _parse_bool(val, default):
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return bool(val)
    if isinstance(val, str):
        low = val.strip().lower()
        if low in ("true", "1", "yes", "on"):
            return True
        if low in ("false", "0", "no", "off"):
            return False
    return default


def _troop_total(troops_list):
    total = 0
    for t in (troops_list or []):
        if isinstance(t, dict):
            total += max(0, _parse_int(t.get("count") or t.get("Count") or t.get("num") or t.get("amount")))
    return total


def _extract_primary_troop_count(troops_list):
    valid = []
    for t in (troops_list or []):
        if not isinstance(t, dict):
            continue
        tid = _parse_int(t.get("id") or t.get("Id") or t.get("troop_id") or t.get("troopId"))
        cnt = max(0, _parse_int(t.get("count") or t.get("Count") or t.get("num") or t.get("amount")))
        ld = max(1, _parse_int(t.get("load") or t.get("Load"), 1))
        if tid > 0 and cnt > 0:
            valid.append((tid, cnt, ld))
    if not valid:
        return PREFERRED_ENGINE_TROOP_ID, 0
    for tid, cnt, _ in valid:
        if tid == PREFERRED_ENGINE_TROOP_ID:
            return tid, cnt
    valid.sort(key=lambda x: x[1] * x[2], reverse=True)
    return valid[0][0], valid[0][1]


def _summarize_farm_state_marches(evt):
    marches = evt.get("marches") or []
    entries = []
    engine_total = 0
    all_total = 0
    sig_parts = []
    for m in marches:
        if not isinstance(m, dict):
            continue
        m_troops = m.get("troops") or []
        m_eng = 0
        m_all = 0
        for t in m_troops:
            if not isinstance(t, dict):
                continue
            tid = _parse_int(t.get("troop_id") or t.get("troopId") or t.get("id") or t.get("Id"))
            cnt = max(0, _parse_int(t.get("count") or t.get("Count") or t.get("num") or t.get("amount")))
            m_all += cnt
            if tid == PREFERRED_ENGINE_TROOP_ID:
                m_eng += cnt
        engine_total += m_eng
        all_total += m_all
        mi = _parse_int(m.get("march_index"), -1)
        st = str(m.get("state") or "").lower()
        h1 = _parse_int(m.get("hero1"))
        h2 = _parse_int(m.get("hero2"))
        entries.append({
            "march_index": mi,
            "state": st,
            "hero1": h1,
            "hero2": h2,
            "engine_count": m_eng,
            "all_count": m_all,
            "x": m.get("x"),
            "y": m.get("y"),
        })
        sig_parts.append((mi, st, h1, h2, m_eng, m_all))
    sig_parts.sort()
    slots = evt.get("slots") or []
    enabled_slots = sum(1 for s in slots if isinstance(s, dict) and str(s.get("state") or "").lower() not in ("", "off"))
    return {
        "count": len(entries),
        "engine_total": engine_total,
        "all_total": all_total,
        "enabled_slots": enabled_slots,
        "marches": entries,
        "sig": tuple(sig_parts),
    }


def _default_farm_config():
    return {
        "min_slots": MIN_FARM_SLOTS,
        "max_slots": MAX_FARM_SLOTS,
        "troops_per_march": MAX_TROOPS_PER_MARCH,
        "resources": list(FARM_RESOURCES),
        "node_level": FARM_NODE_LEVEL,
        "stagger_resource_order": FARM_STAGGER_RESOURCE_ORDER,
        "train_all_accounts": FARM_TRAIN_ALL_ACCOUNTS,
        "train_count": FARM_TRAIN_COUNT,
        "safe_mode": FARM_USE_SAFE_MODE_DEFAULT,
        "enable_gift_collect": ENABLE_FARM_GIFT_COLLECT,
        "enable_alliance_tech": ENABLE_FARM_ALLIANCE_TECH,
        "enable_showdown": ENABLE_FARM_SHOWDOWN,
    }


def _farm_config_sig(cfg):
    return (
        cfg["min_slots"],
        cfg["max_slots"],
        cfg["troops_per_march"],
        tuple(cfg["resources"]),
        cfg["node_level"],
        cfg["stagger_resource_order"],
        cfg["train_all_accounts"],
        cfg["train_count"],
        cfg.get("safe_mode", FARM_USE_SAFE_MODE_DEFAULT),
        cfg.get("enable_gift_collect", ENABLE_FARM_GIFT_COLLECT),
        cfg.get("enable_alliance_tech", ENABLE_FARM_ALLIANCE_TECH),
        cfg.get("enable_showdown", ENABLE_FARM_SHOWDOWN),
    )


def load_farm_config(force=False):
    global _farm_cfg_cache, _farm_cfg_mtime, _farm_cfg_err_mtime, _farm_cfg_last_stat
    now = time.time()
    with farm_config_lock:
        if _farm_cfg_cache is None:
            _farm_cfg_cache = _default_farm_config()
        if not force and _farm_cfg_mtime is not None and (now - _farm_cfg_last_stat) < FARM_CONFIG_STAT_INTERVAL:
            return dict(_farm_cfg_cache, resources=list(_farm_cfg_cache["resources"]))
        _farm_cfg_last_stat = now
        try:
            if not os.path.exists(FARM_CONFIG_FILE):
                with open(FARM_CONFIG_FILE, "w", encoding="utf-8") as fh:
                    json.dump(_farm_cfg_cache, fh, indent=2)
                    fh.write("\n")
                _farm_cfg_mtime = os.path.getmtime(FARM_CONFIG_FILE)
                return dict(_farm_cfg_cache, resources=list(_farm_cfg_cache["resources"]))
            mtime = os.path.getmtime(FARM_CONFIG_FILE)
            if _farm_cfg_mtime == mtime:
                return dict(_farm_cfg_cache, resources=list(_farm_cfg_cache["resources"]))
            with open(FARM_CONFIG_FILE, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
            if not isinstance(raw, dict):
                raise ValueError("farm_config.json root must be a JSON object")
            min_s = max(0, min(6, _parse_int(raw.get("min_slots"), _farm_cfg_cache["min_slots"])))
            max_s = max(max(1, min_s), min(6, _parse_int(raw.get("max_slots"), _farm_cfg_cache["max_slots"])))
            cap = max(1, min(500000, _parse_int(raw.get("troops_per_march"), _farm_cfg_cache["troops_per_march"])))
            raw_res = raw.get("resources")
            parsed_res = [
                _parse_int(r, -1) for r in raw_res
            ] if isinstance(raw_res, list) else []
            parsed_res = [r for r in parsed_res if 1 <= r <= 4]
            if not parsed_res:
                parsed_res = list(_farm_cfg_cache["resources"])
            node_lvl = max(0, min(8, _parse_int(raw.get("node_level"), _farm_cfg_cache["node_level"])))
            stagger_res = _parse_bool(raw.get("stagger_resource_order"), _farm_cfg_cache["stagger_resource_order"])
            train_all = _parse_bool(raw.get("train_all_accounts"), _farm_cfg_cache["train_all_accounts"])
            train_cnt = max(0, min(500000, _parse_int(raw.get("train_count"), _farm_cfg_cache["train_count"])))
            safe_mode_flag = _parse_bool(raw.get("safe_mode"), _farm_cfg_cache.get("safe_mode", FARM_USE_SAFE_MODE_DEFAULT))
            gift_flag = _parse_bool(raw.get("enable_gift_collect"), _farm_cfg_cache.get("enable_gift_collect", ENABLE_FARM_GIFT_COLLECT))
            tech_flag = _parse_bool(raw.get("enable_alliance_tech"), _farm_cfg_cache.get("enable_alliance_tech", ENABLE_FARM_ALLIANCE_TECH))
            showdown_flag = _parse_bool(raw.get("enable_showdown"), _farm_cfg_cache.get("enable_showdown", ENABLE_FARM_SHOWDOWN))
            _farm_cfg_cache = {
                "min_slots": min_s,
                "max_slots": max_s,
                "troops_per_march": cap,
                "resources": parsed_res,
                "node_level": node_lvl,
                "stagger_resource_order": stagger_res,
                "train_all_accounts": train_all,
                "train_count": train_cnt,
                "safe_mode": safe_mode_flag,
                "enable_gift_collect": gift_flag,
                "enable_alliance_tech": tech_flag,
                "enable_showdown": showdown_flag,
            }
            _farm_cfg_mtime = mtime
            _farm_cfg_err_mtime = None
        except Exception as exc:
            try:
                err_mt = os.path.getmtime(FARM_CONFIG_FILE) if os.path.exists(FARM_CONFIG_FILE) else -1
            except OSError:
                err_mt = -1
            if _farm_cfg_err_mtime != err_mt:
                _farm_cfg_err_mtime = err_mt
                log_farm(f"[FARM] Invalid farm_config.json ({exc}); keeping previous settings.")
        return dict(_farm_cfg_cache, resources=list(_farm_cfg_cache["resources"]))


FARM_SKIP_BEFORE_JSON = (
    '"type": "bag_item"', '"type":"bag_item"',
    '"type": "bag_items"', '"type":"bag_items"',
    '"type": "transport_info"', '"type":"transport_info"',
    '"type": "alliance_tech_status"', '"type":"alliance_tech_status"',
    '"type": "refinery_building"', '"type":"refinery_building"',
    '"type": "bounty_tickets"', '"type":"bounty_tickets"',
    '"type": "bounty_turntable"', '"type":"bounty_turntable"',
    '"type": "city_queue_state"', '"type":"city_queue_state"',
    '"type": "gift_collect_state"', '"type":"gift_collect_state"',
    '"type": "alliance_tech_state"', '"type":"alliance_tech_state"',
    '"type": "alliance_help_state"', '"type":"alliance_help_state"',
    '"type": "alliance_assist_request"', '"type":"alliance_assist_request"',
    '"type": "survivor_hire_notice"', '"type":"survivor_hire_notice"',
)

FARM_ROSTER_SKIP_AFTER_PLAN = (
    '"type": "heroes"', '"type":"heroes"',
    '"type": "special_vehicles"', '"type":"special_vehicles"',
    '"type": "account_stats"', '"type":"account_stats"',
)

_RES_NAMES = {1: "food", 2: "wood", 3: "steel", 4: "oil"}


def _format_plan_short(plan):
    parts = []
    for s in plan.get("slots") or []:
        if not s.get("enabled", True):
            parts.append(f"S{s['index']+1}:off")
            continue
        rname = _RES_NAMES.get(s.get("resource"), str(s.get("resource")))
        parts.append(
            f"S{s['index']+1}:{rname} L{s.get('node_level')} "
            f"{s.get('troop_count')}x{s.get('troop_id')} H({s.get('hero1')},{s.get('hero2')})"
        )
    return " | ".join(parts)


def _hero_can_carry_assistant(hero_star_map, hero_id):
    if not hero_star_map or hero_id not in hero_star_map:
        return True
    st = hero_star_map[hero_id]
    if st is None or st <= 0 or st > 6:
        return True
    return st >= FARM_ASSISTANT_MIN_STAR


def _roster_hero_stars(roster):
    stars = {}
    if not isinstance(roster, dict):
        return stars
    for h in (roster.get("heroes") or []):
        if not isinstance(h, dict):
            continue
        hid = _parse_int(h.get("id") or h.get("Id") or h.get("hero_id") or h.get("heroId"))
        raw_s = h.get("star") if "star" in h else h.get("Star")
        if hid > 0 and raw_s is not None:
            stars[hid] = _parse_int(raw_s, 0)
    return stars


def _roster_hero_meta(roster):
    meta = {}
    if not isinstance(roster, dict):
        return meta
    for h in (roster.get("heroes") or []):
        if not isinstance(h, dict):
            continue
        hid = _parse_int(h.get("id") or h.get("Id") or h.get("hero_id") or h.get("heroId"))
        if hid <= 0:
            continue
        lvl = _parse_int(h.get("level") or h.get("Level"), 1)
        raw_s = h.get("star") if "star" in h else h.get("Star")
        st = _parse_int(raw_s, 0) if raw_s is not None else 0
        meta[hid] = {"level": lvl, "star": st}
    return meta


def _min_troops_for_account(total_primary_troops):
    total = max(0, _parse_int(total_primary_troops))
    if total >= FARM_MIN_TROOPS_HIGH_THRESHOLD:
        return FARM_MIN_TROOPS_HIGH
    return FARM_MIN_TROOPS_LOW


def build_farm_plan_from_roster(
    roster,
    exclude_heroes=None,
    active_slot_count=0,
    locked_slots=None,
    slot_resource_override=None,
    slot_exclude_heroes=None,
    slot_trim_level=None,
    locked_resources=None,
    pre_existing_slots=None,
    farm_cfg=None,
    slot_single_hero=None,
    slot_exclude_h2=None,
    rejected_lead_heroes=None,
    account_index=0,
    locked_troops=None,
    paused_slots=None,
    preferred_pairs=None,
    bad_pairs=None,
    allow_busy_fallback=True,
):
    cfg = farm_cfg if farm_cfg is not None else load_farm_config()
    min_slots = cfg["min_slots"]
    max_slots = cfg["max_slots"]
    cap_limit = cfg["troops_per_march"]
    res_list = cfg["resources"] or FARM_RESOURCES
    node_level = cfg.get("node_level", FARM_NODE_LEVEL)
    stagger_res = cfg.get("stagger_resource_order", FARM_STAGGER_RESOURCE_ORDER)

    if isinstance(exclude_heroes, dict):
        now_ts = time.time()
        rejected = {hid for hid, exp in exclude_heroes.items() if exp > now_ts}
    else:
        rejected = set(exclude_heroes or [])
    pre_existing = set(pre_existing_slots or ())
    locked = {
        int(k): v for k, v in (locked_slots or {}).items()
        if isinstance(v, (tuple, list)) and len(v) == 2
    }
    res_overrides = {int(k): int(v) for k, v in (slot_resource_override or {}).items()}
    per_slot_excl = {int(k): set(v) for k, v in (slot_exclude_heroes or {}).items()}
    per_slot_excl_h2 = {int(k): set(v) for k, v in (slot_exclude_h2 or {}).items()}
    trim_levels = {int(k): int(v) for k, v in (slot_trim_level or {}).items()}
    single_h_slots = set(slot_single_hero or ())
    bad_lead_heroes = set(rejected_lead_heroes or ())
    paused_set = {int(k) for k in (paused_slots or ())}
    good_pairs_list = [(int(a), int(b)) for a, b in (preferred_pairs or ())]
    bad_pairs_set = {(int(a), int(b)) for a, b in (bad_pairs or ())}
    used_resources = {}
    for k, v in (locked_resources or {}).items():
        if v is not None:
            used_resources[int(k)] = int(v)

    used_heroes = set()
    for lh1, lh2 in locked.values():
        if lh1 > 0:
            used_heroes.add(lh1)
        if lh2 > 0:
            used_heroes.add(lh2)

    raw_limit = _parse_int(roster.get("slot_limit") or roster.get("slotLimit"), min_slots)
    slot_limit = max(min_slots, min(max_slots, raw_limit))
    castle_level = _parse_int(roster.get("castle_level") or roster.get("castleLevel"), 15)
    reported_cap = _parse_int(roster.get("march_capacity") or roster.get("marchCapacity"), 0)
    march_cap = min(reported_cap, cap_limit) if reported_cap > 0 else cap_limit

    raw_heroes = []
    hero_stars = {}
    for h in (roster.get("heroes") or []):
        if not isinstance(h, dict):
            continue
        hid = _parse_int(h.get("id") or h.get("Id") or h.get("hero_id") or h.get("heroId"))
        if hid <= 0:
            continue
        if h.get("garrison") or h.get("is_garrison") or h.get("isGarrison"):
            continue
        if h.get("busy") or h.get("is_busy") or h.get("in_march") or h.get("status") not in (None, 0, "idle", "Idle"):
            continue
        lvl = _parse_int(h.get("level") or h.get("Level"), 1)
        raw_s = h.get("star") if "star" in h else h.get("Star")
        st_val = _parse_int(raw_s, 0) if raw_s is not None else 0
        if raw_s is not None:
            hero_stars[hid] = st_val
        raw_heroes.append({"id": hid, "level": lvl, "star": st_val})

    pref_rank = {hid: idx for idx, hid in enumerate(PREFERRED_FARM_HEROES)}
    # Rank unproven heroes by strength first (level, then star) so Level 1 heroes never preempt strong heroes.
    raw_heroes.sort(key=lambda x: (-x["level"], -x["star"], pref_rank.get(x["id"], 999)))
    all_hero_ids = [h["id"] for h in raw_heroes]
    hero_ids = [hid for hid in all_hero_ids if hid not in rejected]

    troops_valid = []
    for t in (roster.get("troops") or []):
        if not isinstance(t, dict):
            continue
        tid = _parse_int(t.get("id") or t.get("Id") or t.get("troop_id") or t.get("troopId"))
        cnt = _parse_int(t.get("count") or t.get("Count") or t.get("num") or t.get("amount"))
        ld = max(1, _parse_int(t.get("load") or t.get("Load"), 1))
        if tid > 0 and cnt > 0:
            troops_valid.append({"id": tid, "count": cnt, "load": ld})
    troops_valid.sort(key=lambda x: x["count"] * x["load"], reverse=True)

    vehicle_ids = []
    for v in (roster.get("special_vehicles") or roster.get("specialVehicles") or []):
        if not isinstance(v, dict):
            continue
        vid = _parse_int(v.get("id") or v.get("Id") or v.get("vehicle_id") or v.get("vehicleId"))
        if vid > 0:
            vehicle_ids.append(vid)

    slots = []
    if troops_valid and slot_limit > 0:
        engine_match = [t for t in troops_valid if t["id"] == PREFERRED_ENGINE_TROOP_ID]
        primary = engine_match[0] if engine_match else troops_valid[0]
        total_primary = primary["count"]
        min_slot_troops = _min_troops_for_account(total_primary)
        remaining_engines = total_primary
        assigned_res = dict(used_resources) if FARM_ROTATE_RESOURCES_ON_REJECT else {}

        locked_t_map = {
            int(k): max(0, _parse_int(v))
            for k, v in (locked_troops or {}).items()
            if _parse_int(v) > 0
        }
        slot_shares = [None] * slot_limit
        # Pass 1a: preserve true restart pre_existing marches (unchanged) and reserve
        # locked/returning slot shares out of remaining_engines so we never over-allocate.
        for i in range(slot_limit):
            if i in pre_existing:
                share = min(march_cap, cap_limit)
                slot_enabled = True
                slot_shares[i] = (share, slot_enabled)
            elif i in locked_t_map:
                if remaining_engines > 0:
                    share = min(locked_t_map[i], march_cap, cap_limit, remaining_engines)
                    remaining_engines -= share
                    slot_enabled = share > 0
                else:
                    share = 0
                    slot_enabled = False
                slot_shares[i] = (share, slot_enabled)
        # Pass 1b: reserve paused slots' shares so pausing S1 on a 1-march account
        # never spills its troops into S2/S3 and keeps hammering rejections.
        for i in range(slot_limit):
            if slot_shares[i] is not None:
                continue
            if i in paused_set:
                reserve = min(march_cap, cap_limit, remaining_engines)
                remaining_engines = max(0, remaining_engines - reserve)
                slot_shares[i] = (0, False)
        # Pass 2: assign remaining engines to unlocked slots, enforcing min_slot_troops
        # (10k if account has 50k+ total primary troops, 5k if <50k) so tiny leftover
        # micro-marches never tie up extra slots or skew hero pair memory.
        any_already_active = any(
            (sh is not None and en) for sh, en in (slot_shares[j] for j in range(slot_limit) if slot_shares[j] is not None)
        )
        for i in range(slot_limit):
            if slot_shares[i] is not None:
                continue
            if remaining_engines > 0:
                share = min(remaining_engines, march_cap, cap_limit)
                below_min = share < min_slot_troops
                allow_tiny_starter = (i == 0 and not any_already_active and not paused_set and share > 0)
                if below_min and not allow_tiny_starter:
                    share = 0
                    slot_enabled = False
                else:
                    remaining_engines -= share
                    slot_enabled = share > 0
                    if slot_enabled:
                        any_already_active = True
            else:
                share = 0
                slot_enabled = False
            slot_shares[i] = (share, slot_enabled)
        for i in range(slot_limit):
            share, slot_enabled = slot_shares[i]
            trim_idx = max(0, min(trim_levels.get(i, 0), len(FARM_TROOP_TRIM_FACTORS) - 1))
            factor = FARM_TROOP_TRIM_FACTORS[trim_idx]
            if slot_enabled and factor < 1.0 and share > 1:
                share = max(1, int(share * factor))
            slot_shares[i] = (share, slot_enabled)

        enabled_count = sum(1 for _, en in slot_shares if en)
        res_offset = account_index if (stagger_res and enabled_count >= 2) else 0

        for i in range(slot_limit):
            tid = primary["id"]
            share, slot_enabled = slot_shares[i]

            if (i in paused_set or not slot_enabled) and i not in locked:
                h1, h2 = 0, 0
                slot_enabled = False
            elif i in locked:
                h1, h2 = locked[i]
            else:
                slot_rej = per_slot_excl.get(i, set()) | bad_lead_heroes
                h2_rej = slot_rej | per_slot_excl_h2.get(i, set())
                # v5 FIX: exclude `rejected` (busy_heroes TTL) from proven-good & idle pools
                idle_set = set(all_hero_ids) - used_heroes - rejected
                chosen_pair = None
                # 1. Prefer proven-good idle (non-busy) pairs for this account first
                if i not in single_h_slots and good_pairs_list:
                    for gp1, gp2 in good_pairs_list:
                        if not _hero_can_carry_assistant(hero_stars, gp1):
                            continue
                        if gp1 in idle_set and gp2 in idle_set and gp1 != gp2:
                            if (
                                gp1 not in rejected and gp2 not in rejected
                                and gp1 not in slot_rej and gp2 not in h2_rej
                                and (gp1, gp2) not in bad_pairs_set
                            ):
                                chosen_pair = (gp1, gp2)
                                break
                if chosen_pair is not None:
                    h1, h2 = chosen_pair
                else:
                    avail_h = [
                        hid for hid in hero_ids
                        if hid not in used_heroes and hid not in slot_rej and hid not in rejected
                    ]
                    if len(avail_h) < 1:
                        avail_h = [
                            hid for hid in all_hero_ids
                            if hid not in used_heroes and hid not in slot_rej and hid not in rejected
                        ]
                    if len(avail_h) < 1:
                        avail_h = [hid for hid in all_hero_ids if hid not in used_heroes and hid not in rejected]
                    if len(avail_h) < 1 and allow_busy_fallback:
                        avail_h = [hid for hid in hero_ids if hid not in used_heroes]
                    if len(avail_h) < 1 and allow_busy_fallback:
                        avail_h = [hid for hid in all_hero_ids if hid not in used_heroes]
                    picked_lead = 0
                    picked_h2 = 0
                    if i in single_h_slots:
                        picked_lead = avail_h[0] if avail_h else 0
                    else:
                        lead_cands = [hid for hid in avail_h if _hero_can_carry_assistant(hero_stars, hid)]
                        for cand_h1 in lead_cands:
                            h2_cands = [
                                hid for hid in hero_ids
                                if hid not in used_heroes and hid != cand_h1
                                and hid not in h2_rej and hid not in rejected
                                and (cand_h1, hid) not in bad_pairs_set
                            ]
                            if not h2_cands and not per_slot_excl_h2.get(i):
                                h2_cands = [
                                    hid for hid in all_hero_ids
                                    if hid not in used_heroes and hid != cand_h1
                                    and hid not in h2_rej and hid not in rejected
                                    and (cand_h1, hid) not in bad_pairs_set
                                ]
                            if not h2_cands and allow_busy_fallback and not per_slot_excl_h2.get(i):
                                h2_cands = [
                                    hid for hid in all_hero_ids
                                    if hid not in used_heroes and hid != cand_h1
                                    and hid not in h2_rej
                                    and (cand_h1, hid) not in bad_pairs_set
                                ]
                            if h2_cands:
                                # Save 3-star+ heroes for lead slots by picking non-assistant-leads as hero2 first.
                                h2_cands.sort(key=lambda hid: 1 if _hero_can_carry_assistant(hero_stars, hid) else 0)
                                picked_lead = cand_h1
                                picked_h2 = h2_cands[0]
                                break
                        if picked_lead == 0 and avail_h:
                            if not lead_cands:
                                # No assistant-capable lead remains -> send solo cleanly instead of forcing 2 heroes.
                                picked_lead = avail_h[0]
                                picked_h2 = 0
                            elif not per_slot_excl_h2.get(i) and bad_pairs_set:
                                picked_lead = 0
                                picked_h2 = 0
                                slot_enabled = False
                            else:
                                picked_lead = avail_h[0]
                                picked_h2 = 0
                        elif picked_lead == 0 and not avail_h and not allow_busy_fallback:
                            slot_enabled = False
                    h1, h2 = picked_lead, picked_h2
                if h1 > 0:
                    used_heroes.add(h1)
                if h2 > 0:
                    used_heroes.add(h2)

            slot_idx = i
            veh = vehicle_ids[i] if i < len(vehicle_ids) else 0
            if FARM_ROTATE_RESOURCES_ON_REJECT:
                if slot_idx in assigned_res:
                    res = assigned_res[slot_idx]
                elif slot_idx in res_overrides:
                    res = res_overrides[slot_idx]
                else:
                    res = res_list[(slot_idx + res_offset) % len(res_list)]
                if slot_idx not in assigned_res:
                    assigned_res[slot_idx] = res
            else:
                res = res_list[(slot_idx + res_offset) % len(res_list)]

            slots.append({
                "index": slot_idx,
                "enabled": slot_enabled,
                "resource": res,
                "node_level": node_level,
                "hero1": h1,
                "hero2": h2,
                "vehicle_id": veh,
                "troop_id": tid,
                "troop_count": share,
                "target_percent": 100,
            })

    min_note = _min_troops_for_account(troops_valid[0]["count"]) if troops_valid else FARM_MIN_TROOPS_LOW
    if troops_valid:
        eng_m = [t for t in troops_valid if t["id"] == PREFERRED_ENGINE_TROOP_ID]
        min_note = _min_troops_for_account((eng_m[0] if eng_m else troops_valid[0])["count"])
    summary = (
        f"slots={len(slots)}/{slot_limit} (active={active_slot_count}, reported={raw_limit}), cap={march_cap}, min_slot={min_note}, "
        f"marches={[(s['resource'], s['hero1'], s['hero2'], s['troop_id'], s['troop_count']) for s in slots]}, "
        f"troops={[(t['id'], t['count']) for t in troops_valid[:3]]}"
    )
    return {
        "enabled": any(s.get("enabled") for s in slots),
        "slot_limit": max(1, slot_limit),
        "castle_level": castle_level,
        "human_simulate": FARM_HUMAN_SIMULATE,
        "developer_mode": False,
        "auto_disconnect_next_farm": FARM_AUTO_DISCONNECT,
        "slots": slots,
    }, summary


def _validate_and_sanitize_plan(plan, fallback_troop_id=PREFERRED_ENGINE_TROOP_ID, allow_all_disabled=False):
    """Ensure a farm_plan never contains invalid resource/troop_id/troop_count/hero1 on enabled slots."""
    if not isinstance(plan, dict):
        return {"enabled": False, "slot_limit": 1, "castle_level": 15, "slots": []}, False, ["plan not a dict"]
    clean = dict(plan)
    raw_slots = clean.get("slots")
    if not isinstance(raw_slots, list):
        clean["slots"] = []
        clean["enabled"] = False
        return clean, allow_all_disabled, ["slots missing"]
    issues = []
    fixed_slots = []
    for idx_pos, s in enumerate(raw_slots):
        if not isinstance(s, dict):
            continue
        sc = dict(s)
        sc["index"] = _parse_int(sc.get("index"), idx_pos)
        if sc.get("enabled", True):
            res = _parse_int(sc.get("resource"), 0)
            tid = _parse_int(sc.get("troop_id"), 0)
            tc = _parse_int(sc.get("troop_count"), 0)
            h1 = _parse_int(sc.get("hero1"), 0)
            h2 = _parse_int(sc.get("hero2"), 0)
            if tid <= 0 and fallback_troop_id > 0:
                tid = int(fallback_troop_id)
                sc["troop_id"] = tid
                issues.append(f"S{sc['index']+1}: repaired troop_id 0->{tid}")
            if not (1 <= res <= 4):
                sc["enabled"] = False
                issues.append(f"S{sc['index']+1}: disabled invalid resource={res}")
            elif tid <= 0:
                sc["enabled"] = False
                issues.append(f"S{sc['index']+1}: disabled troop_id=0")
            elif tc <= 0:
                sc["enabled"] = False
                issues.append(f"S{sc['index']+1}: disabled troop_count={tc}")
            elif h1 <= 0:
                sc["enabled"] = False
                issues.append(f"S{sc['index']+1}: disabled hero1=0")
            elif h1 == h2:
                sc["hero2"] = 0
                issues.append(f"S{sc['index']+1}: cleared duplicate hero2={h2}")
        fixed_slots.append(sc)
    clean["slots"] = fixed_slots
    clean["enabled"] = any(sl.get("enabled", True) for sl in fixed_slots)
    clean["slot_limit"] = max(1, _parse_int(clean.get("slot_limit"), len(fixed_slots) or 1))
    ok = bool(clean["enabled"]) or allow_all_disabled
    return clean, ok, issues


def _send_validated_farm_plan(proc, send_lock, acc, acc_short, plan, allow_all_disabled=False, last_send_meta=None, force=False, now=None):
    """Single chokepoint for sending farm_plan: validates, sanitizes, and rate-limits."""
    ts = now if now is not None else time.time()
    clean_plan = {k: v for k, v in (plan or {}).items() if not str(k).startswith("_")}
    sanitized, ok, issues = _validate_and_sanitize_plan(
        clean_plan, fallback_troop_id=PREFERRED_ENGINE_TROOP_ID, allow_all_disabled=allow_all_disabled
    )
    if issues:
        log_farm(f"[FARM] [{acc_short}] Plan sanitizer adjusted: {'; '.join(issues)}")
    if not ok:
        log_farm(f"[FARM] [{acc_short}] Skipped invalid farm_plan (no valid enabled slots).")
        return False
    if is_showdown_drain_active() and sanitized.get("enabled"):
        global _sd_drain_hold_logged
        should_log_hold = False
        with _sd_drain_lock:
            if not _sd_drain_hold_logged:
                _sd_drain_hold_logged = True
                should_log_hold = True
        if should_log_hold:
            log_farm(f"[FARM] [{acc_short}] Holding new gathering dispatches during Showdown drain (active marches continue).")
        return False
    p_json = json.dumps(sanitized, sort_keys=True)
    if last_send_meta is not None and not force:
        prev_json, prev_ts = last_send_meta.get(acc, ("", 0.0))
        if p_json == prev_json and (ts - prev_ts) < FARM_PLAN_DEDUP_SECONDS:
            return False
        if (ts - prev_ts) < FARM_PLAN_MIN_SEND_GAP_SECONDS and sanitized.get("enabled"):
            return False
    if last_send_meta is not None:
        last_send_meta[acc] = (p_json, ts)
    log_farm(
        f"[FARM] [{acc_short}] Sending Plan: {json.dumps(sanitized)}",
        console_msg=f"[FARM] [{acc_short}] Plan: {_format_plan_short(sanitized)}",
    )
    send_json(proc, send_lock, {"action": "farm_plan", "account": acc, "plan": sanitized})
    return True


def _pick_fallback_troop_id(roster=None):
    if isinstance(roster, dict):
        troops = roster.get("troops") or []
        best_id = 0
        best_cnt = 0
        for t in troops:
            if not isinstance(t, dict):
                continue
            tid = _parse_int(t.get("id") or t.get("Id") or t.get("troop_id") or t.get("troopId"))
            cnt = _parse_int(t.get("count") or t.get("Count") or t.get("num") or t.get("amount"))
            if tid == PREFERRED_ENGINE_TROOP_ID and cnt > 0:
                return tid
            if tid > 0 and cnt > best_cnt:
                best_id, best_cnt = tid, cnt
        if best_id > 0:
            return best_id
    return PREFERRED_ENGINE_TROOP_ID


def build_fallback_farm_plan(farm_cfg=None, account_index=0, roster=None):
    cfg = farm_cfg if farm_cfg is not None else load_farm_config()
    fb_slots = max(1, cfg["min_slots"])
    cap_limit = cfg["troops_per_march"]
    res_list = [r for r in (cfg["resources"] or FARM_RESOURCES) if 1 <= _parse_int(r, 0) <= 4] or [1, 2]
    node_level = cfg.get("node_level", FARM_NODE_LEVEL)
    stagger_res = cfg.get("stagger_resource_order", FARM_STAGGER_RESOURCE_ORDER)
    res_offset = account_index if (stagger_res and fb_slots >= 2) else 0
    troop_id = _pick_fallback_troop_id(roster)
    raw_heroes = []
    if isinstance(roster, dict):
        for h in (roster.get("heroes") or []):
            if isinstance(h, dict):
                hid = _parse_int(h.get("id") or h.get("Id") or h.get("hero_id") or h.get("heroId"))
                if hid > 0 and hid not in raw_heroes:
                    raw_heroes.append(hid)
    hero_pool = list(PREFERRED_FARM_HEROES)
    for hid in raw_heroes:
        if hid not in hero_pool:
            hero_pool.append(hid)
    slots = []
    for i in range(fb_slots):
        h1 = hero_pool[i * 2] if (i * 2) < len(hero_pool) else 0
        h2 = hero_pool[i * 2 + 1] if (i * 2 + 1) < len(hero_pool) else 0
        slots.append({
            "index": i,
            "enabled": h1 > 0 and troop_id > 0,
            "resource": res_list[(i + res_offset) % len(res_list)],
            "node_level": node_level,
            "hero1": h1,
            "hero2": h2,
            "vehicle_id": 0,
            "troop_id": troop_id,
            "troop_count": cap_limit,
            "target_percent": 100,
        })
    plan = {
        "enabled": any(s.get("enabled") for s in slots),
        "slot_limit": fb_slots,
        "castle_level": _parse_int((roster or {}).get("castle_level") or (roster or {}).get("castleLevel"), 15),
        "human_simulate": FARM_HUMAN_SIMULATE,
        "developer_mode": False,
        "auto_disconnect_next_farm": FARM_AUTO_DISCONNECT,
        "slots": slots,
    }
    sanitized, _, _ = _validate_and_sanitize_plan(plan, fallback_troop_id=PREFERRED_ENGINE_TROOP_ID)
    return sanitized


def _build_safe_fallback_plan(
    acc, r, act_set, busy_h, slot_heroes, slot_resources,
    pre_existing=None, farm_cfg=None, returning_set=None,
    account_index=0, slot_troops=None, extra_locked_slots=None,
):
    """Conservative v3-style fallback plan used automatically only when Safe Mode triggers."""
    cfg = farm_cfg if farm_cfg is not None else load_farm_config()
    try:
        if isinstance(r, dict) and r.get("troops"):
            sh = slot_heroes.get(acc, {})
            sr = slot_resources.get(acc, {})
            st = (slot_troops or {}).get(acc, {})
            lock_set = set(act_set or ()) | set(returning_set or ()) | set(extra_locked_slots or ())
            locked_h = {idx: sh[idx] for idx in lock_set if idx in sh}
            locked_r = {idx: sr[idx] for idx in lock_set if idx in sr}
            locked_t = {}
            pre_ex = set(pre_existing or ())
            for idx in lock_set:
                if idx in pre_ex:
                    continue
                if st.get(idx, 0) > 0:
                    locked_t[idx] = st[idx]
                elif idx in (returning_set or ()) or idx in (act_set or ()):
                    locked_t[idx] = cfg["troops_per_march"]
            built, summary = build_farm_plan_from_roster(
                r, busy_h, len(act_set or ()), locked_h, {}, {}, {}, locked_r, pre_ex,
                farm_cfg=cfg, account_index=account_index, locked_troops=locked_t,
                preferred_pairs=(), bad_pairs=(), allow_busy_fallback=True,
            )
            sanitized, ok, _ = _validate_and_sanitize_plan(built, fallback_troop_id=PREFERRED_ENGINE_TROOP_ID)
            if ok:
                return sanitized, f"[SAFE MODE] {summary}"
    except Exception as exc:
        log_farm(f"[FARM] [{os.path.basename(str(acc)).replace('.json', '')}] Safe roster fallback error: {exc}")
    fb = build_fallback_farm_plan(cfg, account_index=account_index, roster=r)
    return fb, "[SAFE MODE] emergency fallback plan"


def disable_non_farm_actions(proc, send_lock, acc=None):
    send_json(proc, send_lock, {"action": "gift_collect_set", "enabled": False})
    send_json(proc, send_lock, {"action": "alliance_tech_set", "enabled": False})
    if not is_showdown_drain_active():
        send_json(proc, send_lock, {"action": "showdown_auto_set", "enabled": False})
    if acc:
        send_json(proc, send_lock, {"action": "alliance_auto_help", "account": acc, "enabled": False})


def _farm_secondary_busy_reason(
    now,
    farm_connected,
    farm_in_flight,
    login_time,
    dispatch_turn,
    pending_plans,
    waiting_formation_since,
    human_wait_slots,
    returning_slots,
    pending_troop_replan,
    army_busy_slots,
    slot_paused_until,
    march_mismatch_since,
    last_farm_activity_ts,
    farm_cfg=None,
):
    """Return a short reason string if gathering/dispatching needs priority, else ''."""
    if not farm_connected:
        return "no_connected_farms"
    if farm_in_flight:
        return "reconnect_in_flight"
    if _is_global_blip_active(now):
        return "network_blip_guard"
    if _is_safe_mode(None, farm_cfg=farm_cfg, now=now):
        return "safe_mode_global"
    for acc in farm_connected:
        if _is_safe_mode(acc, farm_cfg=farm_cfg, now=now):
            return "safe_mode_account"
        lt = float(login_time.get(acc, 0.0) or 0.0)
        if lt > 0.0 and (now - lt) < FARM_SECONDARY_LOGIN_GRACE_SECONDS:
            return "recent_login_grace"
    if dispatch_turn and (dispatch_turn.get("acc") or now < float(dispatch_turn.get("cooldown_until", 0.0) or 0.0)):
        return "dispatch_turn"
    if pending_plans:
        return "pending_plan"
    if waiting_formation_since:
        return "waiting_formation"
    if human_wait_slots:
        for hw_map in human_wait_slots.values():
            if isinstance(hw_map, dict) and any(now < float(exp or 0.0) for exp in hw_map.values()):
                return "human_wait"
    if returning_slots:
        for ret_map in returning_slots.values():
            if isinstance(ret_map, dict) and any(
                float(ts or 0.0) > 0.0 and (now - float(ts or 0.0)) < FARM_RETURN_LOCK_SECONDS
                for ts in ret_map.values()
            ):
                return "troops_returning"
    if pending_troop_replan:
        return "pending_troop_replan"
    if army_busy_slots:
        if any(bool(v) for v in army_busy_slots.values()):
            return "army_busy_recovery"
    if slot_paused_until:
        for ent in slot_paused_until.values():
            exp = float(ent.get("until", 0.0) or 0.0) if isinstance(ent, dict) else float(ent or 0.0)
            if now < exp:
                return "slot_backoff_recovery"
    if march_mismatch_since:
        return "march_mismatch_check"
    last_act = float(last_farm_activity_ts[0] if isinstance(last_farm_activity_ts, list) else last_farm_activity_ts or 0.0)
    if last_act > 0.0 and (now - last_act) < FARM_SECONDARY_QUIET_SECONDS:
        return "recent_farm_activity"
    return ""


def _set_secondary_live_status(**updates):
    with _live_status_lock:
        _live_secondary_status.update(updates)


def farm_secondary_worker(
    proc, send_lock, state_lock, stop_event,
    farm_connected, farm_in_flight, login_time,
    dispatch_turn, pending_plans, waiting_formation_since,
    human_wait_slots, returning_slots, pending_troop_replan,
    army_busy_slots, slot_paused_until, march_mismatch_since,
    last_farm_activity_ts, secondary_state,
):
    """Run Gift Collection (6h) and Alliance Tech (10h) starting 30m after login.

    Gathering always takes priority: sweeps wait for a quiet farm window and
    immediately disable themselves if any dispatch, return, collect, or recovery
    event starts mid-sweep. Alliance helps are never enabled here.
    """
    _set_secondary_live_status(gift_next=0.0, tech_next=0.0, showdown_next=0.0, active=None, deferred_reason="")
    tasks = {
        "gift": {
            "action": "gift_collect_set",
            "label": "Gift Collection",
            "cfg_key": "enable_gift_collect",
            "default_on": ENABLE_FARM_GIFT_COLLECT,
            "interval": FARM_GIFT_COLLECT_INTERVAL,
            "next_due": 0.0,
            "deferred_logged": "",
        },
        "tech": {
            "action": "alliance_tech_set",
            "label": "Alliance Tech",
            "cfg_key": "enable_alliance_tech",
            "default_on": ENABLE_FARM_ALLIANCE_TECH,
            "interval": FARM_ALLIANCE_TECH_INTERVAL,
            "next_due": 0.0,
            "deferred_logged": "",
        },
        "showdown": {
            "action": "showdown_auto_set",
            "label": "District Showdown",
            "cfg_key": "enable_showdown",
            "default_on": ENABLE_FARM_SHOWDOWN,
            "interval": FARM_SHOWDOWN_INTERVAL,
            "next_due": 0.0,
            "deferred_logged": "",
        },
    }
    first_login_seen = False
    prev_showdown_enabled = bool(load_farm_config().get("enable_showdown", ENABLE_FARM_SHOWDOWN))

    def _run_sweep(task_key, cfg_now):
        info = tasks[task_key]
        now_s = time.time()
        with state_lock:
            expected = set(farm_connected)
            reason = _farm_secondary_busy_reason(
                now_s, farm_connected, farm_in_flight, login_time,
                dispatch_turn, pending_plans, waiting_formation_since,
                human_wait_slots, returning_slots, pending_troop_replan,
                army_busy_slots, slot_paused_until, march_mismatch_since,
                last_farm_activity_ts, farm_cfg=cfg_now,
            )
        if reason:
            info["next_due"] = now_s + FARM_SECONDARY_RETRY_SECONDS
            if info["deferred_logged"] != reason:
                info["deferred_logged"] = reason
                log_farm(f"[FARM] Secondary {info['label']} deferred ({reason}); retrying in {int(FARM_SECONDARY_RETRY_SECONDS)}s.")
            _set_secondary_live_status(deferred_reason=reason)
            return False

        info["deferred_logged"] = ""
        with state_lock:
            secondary_state["active"] = task_key
            secondary_state["results"] = set()
            secondary_state["done"] = False
            secondary_state["started_at"] = now_s
        _set_secondary_live_status(active=task_key, deferred_reason="")
        next_s = int(info["interval"])
        next_lbl = f"{next_s // 3600}h" if next_s % 3600 == 0 else f"{next_s // 60}m"
        log_farm(f"[FARM] Running secondary {info['label']} sweep on {len(expected)} farm(s) (next in {next_lbl})...")
        if not send_json(proc, send_lock, {"action": info["action"], "enabled": True}):
            with state_lock:
                secondary_state["active"] = None
                secondary_state["results"] = set()
                secondary_state["done"] = False
            _set_secondary_live_status(active=None)
            info["next_due"] = now_s + FARM_SECONDARY_RETRY_SECONDS
            return False

        deadline = now_s + FARM_SECONDARY_WINDOW_SECONDS
        all_done_at = 0.0
        aborted_reason = ""
        try:
            while not stop_event.is_set() and proc.poll() is None:
                if stop_event.wait(FARM_SECONDARY_POLL_SECONDS):
                    aborted_reason = "stopping"
                    break
                cur_t = time.time()
                cur_cfg = load_farm_config()
                if not cur_cfg.get(info["cfg_key"], info["default_on"]):
                    aborted_reason = "disabled_in_config"
                    break
                with state_lock:
                    busy_now = _farm_secondary_busy_reason(
                        cur_t, farm_connected, farm_in_flight, login_time,
                        dispatch_turn, pending_plans, waiting_formation_since,
                        human_wait_slots, returning_slots, pending_troop_replan,
                        army_busy_slots, slot_paused_until, march_mismatch_since,
                        last_farm_activity_ts, farm_cfg=cur_cfg,
                    )
                    got_results = set(secondary_state["results"])
                    sd_done = bool(secondary_state.get("done"))
                if busy_now:
                    aborted_reason = busy_now
                    break
                if sd_done or (expected and expected <= got_results):
                    if all_done_at == 0.0:
                        all_done_at = cur_t
                    if (cur_t - all_done_at) >= FARM_SECONDARY_DONE_GRACE_SECONDS:
                        break
                if cur_t >= deadline:
                    break
        finally:
            if not (info["action"] == "showdown_auto_set" and is_showdown_drain_active()):
                send_json(proc, send_lock, {"action": info["action"], "enabled": False})
            with state_lock:
                secondary_state["active"] = None
                secondary_state["results"] = set()
                secondary_state["done"] = False
            _set_secondary_live_status(active=None)

        done_t = time.time()
        if aborted_reason == "stopping":
            return False
        if aborted_reason == "disabled_in_config":
            info["next_due"] = done_t + info["interval"]
            log_farm(f"[FARM] Secondary {info['label']} turned off via farm_config.json.")
            return False
        if aborted_reason:
            info["next_due"] = done_t + FARM_SECONDARY_RETRY_SECONDS
            info["deferred_logged"] = aborted_reason
            _set_secondary_live_status(deferred_reason=aborted_reason)
            log_farm(
                f"[FARM] Paused secondary {info['label']} immediately ({aborted_reason}); "
                f"gathering takes priority, retrying in {int(FARM_SECONDARY_RETRY_SECONDS)}s."
            )
            return False

        info["next_due"] = done_t + info["interval"]
        _set_secondary_live_status(deferred_reason="")
        with _live_status_lock:
            done_key = f"{task_key}_done"
            _live_secondary_status[done_key] = int(_live_secondary_status.get(done_key, 0)) + 1
        return True

    try:
        while not stop_event.is_set() and proc.poll() is None:
            now = time.time()
            if not first_login_seen:
                with state_lock:
                    connected_now = bool(farm_connected)
                if connected_now:
                    first_login_seen = True
                    tasks["gift"]["next_due"] = now + FARM_SECONDARY_START_DELAY
                    tasks["tech"]["next_due"] = now + FARM_SECONDARY_START_DELAY + FARM_SECONDARY_TASK_GAP_SECONDS
                    tasks["showdown"]["next_due"] = now + FARM_SECONDARY_START_DELAY + (2 * FARM_SECONDARY_TASK_GAP_SECONDS)
                    _set_secondary_live_status(gift_next=tasks["gift"]["next_due"], tech_next=tasks["tech"]["next_due"], showdown_next=tasks["showdown"]["next_due"])
                else:
                    if stop_event.wait(5.0):
                        break
                    continue

            cfg = load_farm_config()
            sd_on_now = bool(cfg.get("enable_showdown", ENABLE_FARM_SHOWDOWN))
            if sd_on_now and not prev_showdown_enabled:
                tasks["showdown"]["next_due"] = now
                tasks["showdown"]["deferred_logged"] = ""
                log_farm("[FARM] District Showdown enabled via farm_config.json; queuing sweep on next quiet window.")
            prev_showdown_enabled = sd_on_now
            _set_secondary_live_status(gift_next=tasks["gift"]["next_due"], tech_next=tasks["tech"]["next_due"], showdown_next=tasks["showdown"]["next_due"])

            ran_any = False
            for task_key in ("gift", "tech", "showdown"):
                if stop_event.is_set() or proc.poll() is not None:
                    break
                info = tasks[task_key]
                if is_showdown_drain_active():
                    continue
                if not cfg.get(info["cfg_key"], info["default_on"]):
                    continue
                if now >= info["next_due"]:
                    ok = _run_sweep(task_key, cfg)
                    _set_secondary_live_status(gift_next=tasks["gift"]["next_due"], tech_next=tasks["tech"]["next_due"], showdown_next=tasks["showdown"]["next_due"])
                    if ok:
                        ran_any = True
                        if stop_event.wait(FARM_SECONDARY_TASK_GAP_SECONDS):
                            break
                    now = time.time()

            if stop_event.is_set() or proc.poll() is not None:
                break
            if not ran_any and stop_event.wait(5.0):
                break
    finally:
        send_json(proc, send_lock, {"action": "gift_collect_set", "enabled": False})
        send_json(proc, send_lock, {"action": "alliance_tech_set", "enabled": False})
        if not is_showdown_drain_active():
            send_json(proc, send_lock, {"action": "showdown_auto_set", "enabled": False})
        _set_secondary_live_status(active=None)


def _reset_farm_account_state(
    acc, last_plans, last_progress, last_replan, last_reconnect,
    busy_heroes, active_slots, returning_slots, pre_existing_slots,
    slot_heroes, slot_resources, slot_reject_state, account_reject_state,
    army_busy_state=None, slot_error_counts=None, pending_plans=None,
    dispatch_turn=None, slot_troops=None, army_busy_slots=None,
    human_wait_slots=None, waiting_formation_since=None, last_sent_plans=None,
    slot_paused_until=None, hero_busy_streak=None,
):
    last_plans.pop(acc, None)
    if last_sent_plans is not None:
        last_sent_plans.pop(acc, None)
    last_progress.pop(acc, None)
    last_replan.pop(acc, None)
    last_reconnect.pop(acc, None)
    busy_heroes.pop(acc, None)
    active_slots.pop(acc, None)
    if returning_slots is not None:
        returning_slots.pop(acc, None)
    if human_wait_slots is not None:
        human_wait_slots.pop(acc, None)
    pre_existing_slots.pop(acc, None)
    slot_heroes.pop(acc, None)
    slot_resources.pop(acc, None)
    if slot_troops is not None:
        slot_troops.pop(acc, None)
    if army_busy_slots is not None:
        army_busy_slots.pop(acc, None)
    slot_reject_state.pop(acc, None)
    account_reject_state.pop(acc, None)
    if army_busy_state is not None:
        army_busy_state.pop(acc, None)
    if slot_error_counts is not None:
        for k in [k for k in slot_error_counts if k[0] == acc]:
            del slot_error_counts[k]
    if waiting_formation_since is not None:
        for k in [k for k in waiting_formation_since if k[0] == acc]:
            del waiting_formation_since[k]
    if slot_paused_until is not None:
        for k in [k for k in list(slot_paused_until.keys()) if k[0] == acc]:
            del slot_paused_until[k]
            _set_live_paused(acc, k[1], None)
    if hero_busy_streak is not None:
        for k in [k for k in list(hero_busy_streak.keys()) if k[0] == acc]:
            del hero_busy_streak[k]
    if pending_plans is not None:
        pending_plans.pop(acc, None)
    if dispatch_turn is not None and dispatch_turn.get("acc") == acc:
        dispatch_turn["acc"] = None
        dispatch_turn["expected_slots"] = set()
        dispatch_turn["cooldown_until"] = time.time() + 1.0


def _prune_returning_slots(returning_slots, acc, now):
    ret_map = returning_slots.get(acc)
    if not ret_map:
        return set()
    expired = [idx for idx, ts in ret_map.items() if (now - ts) >= FARM_RETURN_LOCK_SECONDS]
    for idx in expired:
        del ret_map[idx]
    if not ret_map:
        returning_slots.pop(acc, None)
        return set()
    return set(ret_map.keys())


def _prune_rejected_leads(rejected_lead_by_acc, acc, now):
    if rejected_lead_by_acc is None:
        return None
    rmap = rejected_lead_by_acc.get(acc)
    if not rmap:
        return set()
    if isinstance(rmap, set):
        return set(rmap)
    expired = [hid for hid, exp in rmap.items() if exp <= now]
    for hid in expired:
        del rmap[hid]
    if not rmap:
        rejected_lead_by_acc.pop(acc, None)
        return set()
    return set(rmap.keys())


def _ban_rejected_lead(rejected_lead_by_acc, acc, hid, now, ttl=FARM_REJECTED_LEAD_TTL_SECONDS):
    if rejected_lead_by_acc is None or hid <= 0:
        return
    rmap = rejected_lead_by_acc.get(acc)
    if isinstance(rmap, set):
        rmap.add(hid)
        return
    if rmap is None:
        rmap = {}
        rejected_lead_by_acc[acc] = rmap
    rmap[hid] = max(rmap.get(hid, 0.0), now + ttl)


def _unban_rejected_lead(rejected_lead_by_acc, acc, hid):
    if rejected_lead_by_acc is None or hid <= 0:
        return
    rmap = rejected_lead_by_acc.get(acc)
    if isinstance(rmap, dict):
        rmap.pop(hid, None)
        if not rmap:
            rejected_lead_by_acc.pop(acc, None)
    elif isinstance(rmap, set):
        rmap.discard(hid)


def _prune_human_wait_slots(human_wait_slots, acc, now):
    if human_wait_slots is None:
        return set()
    hw_map = human_wait_slots.get(acc)
    if not hw_map:
        return set()
    expired = [idx for idx, exp in hw_map.items() if now >= exp]
    for idx in expired:
        del hw_map[idx]
    if not hw_map:
        human_wait_slots.pop(acc, None)
        return set()
    return set(hw_map.keys())


def _recompute_settled_flag(farm_set, farm_connected, has_final_plan, all_farms_settled_flag):
    all_farms_settled_flag[0] = bool(farm_set) and all(
        (a in farm_connected and a in has_final_plan) for a in farm_set
    )


def _slot_dispatch_sig(slot):
    return (
        bool(slot.get("enabled", True)),
        slot.get("resource"),
        slot.get("node_level"),
        slot.get("hero1"),
        slot.get("hero2"),
        slot.get("troop_id"),
        slot.get("troop_count"),
    )


def _start_dispatch_turn(dispatch_turn, acc, plan, now, prev_plan=None):
    enabled_new = [s for s in (plan.get("slots") or []) if s.get("enabled", True)]
    if prev_plan and isinstance(prev_plan, dict):
        prev_map = {
            s.get("index"): _slot_dispatch_sig(s)
            for s in (prev_plan.get("slots") or [])
        }
        expected = {
            s["index"]
            for s in enabled_new
            if prev_map.get(s.get("index")) != _slot_dispatch_sig(s)
        }
        if not expected:
            expected = {s["index"] for s in enabled_new}
    else:
        expected = {s["index"] for s in enabled_new}
    dispatch_turn["acc"] = acc
    dispatch_turn["started_at"] = now
    dispatch_turn["expected_slots"] = expected


def _maybe_release_dispatch_turn(dispatch_turn, acc, s_idx, status_low, now):
    if dispatch_turn.get("acc") != acc:
        return
    expected = dispatch_turn.get("expected_slots")
    if expected and s_idx >= 0 and status_low in (
        "active", "gathering", "marching", "sent", "pending_confirm", "dispatched", "blocked", "stopped"
    ):
        expected.discard(s_idx)
    if not expected or (now - dispatch_turn.get("started_at", now)) >= FARM_DISPATCH_TURN_TIMEOUT:
        dispatch_turn["acc"] = None
        dispatch_turn["expected_slots"] = set()
        dispatch_turn["cooldown_until"] = now + FARM_DISPATCH_GAP_SECONDS


def farm_folder_watcher(
    proc, send_lock, state_lock, farm_set, manual_dc,
    last_plans, last_progress, last_replan, last_reconnect,
    busy_heroes, active_slots, returning_slots, pre_existing_slots,
    slot_heroes, slot_resources, slot_reject_state, account_reject_state,
    stop_event, army_busy_state=None, farm_connect_started=None,
    farm_last_seen=None, farm_failures=None, has_final_plan=None,
    all_farms_settled_flag=None, slot_error_counts=None, pending_plans=None,
    dispatch_turn=None, slot_troops=None, army_busy_slots=None,
    human_wait_slots=None, waiting_formation_since=None, last_sent_plans=None,
    slot_paused_until=None, hero_busy_streak=None,
):
    while not stop_event.is_set() and proc.poll() is None:
        if stop_event.wait(FARM_SCAN_INTERVAL):
            break
        current_disk = set(scan_json_dir(FARM_ACCOUNTS_DIR))
        now = time.time()
        cur_cfg = load_farm_config()
        with state_lock:
            added = sorted(current_disk - farm_set)
            removed = sorted(farm_set - current_disk)
            for acc in added:
                farm_set.add(acc)
                manual_dc.discard(acc)
                if farm_connect_started is not None:
                    farm_connect_started[acc] = now
                if farm_last_seen is not None:
                    farm_last_seen[acc] = now
                if farm_failures is not None:
                    farm_failures.pop(acc, None)
                if has_final_plan is not None:
                    has_final_plan.discard(acc)
            for acc in removed:
                farm_set.discard(acc)
                manual_dc.add(acc)
                if has_final_plan is not None:
                    has_final_plan.discard(acc)
                _reset_farm_account_state(
                    acc, last_plans, last_progress, last_replan, last_reconnect,
                    busy_heroes, active_slots, returning_slots, pre_existing_slots,
                    slot_heroes, slot_resources, slot_reject_state, account_reject_state,
                    army_busy_state, slot_error_counts, pending_plans, dispatch_turn,
                    slot_troops, army_busy_slots, human_wait_slots, waiting_formation_since,
                    last_sent_plans, slot_paused_until, hero_busy_streak,
                )
            if (added or removed) and all_farms_settled_flag is not None and has_final_plan is not None:
                all_farms_settled_flag[0] = False

        if added or removed:
            with state_lock:
                write_accounts_json(FARM_DATA_DIR, sorted(farm_set))

        for i, acc in enumerate(added):
            log_farm(f"[FARM] Detected new farm account: {os.path.basename(acc)}. Connecting...")
            if i > 0 and stop_event.wait(random.uniform(FARM_LOGIN_DELAY_MIN, FARM_LOGIN_DELAY_MAX)):
                return
            with state_lock:
                if farm_connect_started is not None:
                    farm_connect_started[acc] = time.time()
                if farm_last_seen is not None:
                    farm_last_seen[acc] = time.time()
            send_json(proc, send_lock, {"action": "connect", "account": acc, "capture_path": acc})

        for acc in removed:
            log_farm(f"[FARM] Farm account removed/paused: {os.path.basename(acc)}. Stopping & disconnecting...")
            if is_farm_train_account(acc, cur_cfg):
                send_json(proc, send_lock, {"action": "training_stop", "account": acc})
            send_json(proc, send_lock, {"action": "farm_plan", "account": acc, "plan": {"enabled": False, "slots": []}})
            if stop_event.wait(0.5):
                return
            send_json(proc, send_lock, {"action": "disconnect", "account": acc})


def _check_march_mismatch(
    acc, plan, live_marches_by_acc, paused_set, hw_set, ret_set, ab_set,
    waiting_formation_since, dispatch_turn, pending_plans,
    login_time, last_slot_dispatch_ts, last_reconnect,
    march_mismatch_since, cur_cfg, now,
):
    """Detect when live marches from farm_state stay below enabled plan slots (ghost march)."""
    if (
        march_mismatch_since is None
        or live_marches_by_acc is None
        or not plan
        or not plan.get("enabled")
        or not plan.get("_is_final")
        or plan.get("_no_troops")
        or plan.get("_is_fallback")
    ):
        if march_mismatch_since is not None:
            march_mismatch_since.pop(acc, None)
        return False, 0, 0, 0

    expected = sum(
        1 for s in (plan.get("slots") or [])
        if s.get("enabled", True) and s.get("index", -1) not in paused_set
    )
    live_info = live_marches_by_acc.get(acc)
    if expected <= 0 or live_info is None:
        march_mismatch_since.pop(acc, None)
        return False, 0, expected, 0

    live_count = int(live_info.get("count", 0))
    if live_count >= expected:
        march_mismatch_since.pop(acc, None)
        return False, live_count, expected, 0

    lt = login_time.get(acc, 0.0) if login_time is not None else 0.0
    has_wf = bool(waiting_formation_since and any(k[0] == acc for k in waiting_formation_since))
    is_turn = bool(dispatch_turn and dispatch_turn.get("acc") == acc)
    is_pending = bool(pending_plans and acc in pending_plans)
    last_disp = last_slot_dispatch_ts.get(acc, 0.0) if last_slot_dispatch_ts is not None else 0.0
    if (
        paused_set or hw_set or ret_set or ab_set or has_wf or is_turn or is_pending
        or (lt > 0.0 and (now - lt) < FARM_MARCH_MISMATCH_LOGIN_GRACE_SECONDS)
        or (last_disp > 0.0 and (now - last_disp) < FARM_MARCH_MISMATCH_QUIET_SECONDS)
        or _is_safe_mode(acc, cur_cfg, now=now)
        or _is_global_blip_active(now)
    ):
        march_mismatch_since.pop(acc, None)
        return False, live_count, expected, 0

    first_seen = march_mismatch_since.get(acc)
    if first_seen is None:
        march_mismatch_since[acc] = now
        return False, live_count, expected, 0

    mismatch_for = now - first_seen
    if (
        mismatch_for >= FARM_MARCH_MISMATCH_RECONNECT_SECONDS
        and (now - last_reconnect.get(acc, 0.0)) >= FARM_MARCH_MISMATCH_COOLDOWN_SECONDS
    ):
        return True, live_count, expected, int(mismatch_for)
    return False, live_count, expected, int(mismatch_for)


def farm_stall_watchdog(
    proc, send_lock, state_lock, farm_set, farm_connected, rosters,
    last_plans, last_progress, last_replan, last_reconnect, login_time,
    busy_heroes, active_slots, returning_slots, pre_existing_slots,
    slot_heroes, slot_resources, slot_reject_state, stop_event,
    army_busy_state=None, rejected_lead_by_acc=None,
    has_final_plan=None, all_farms_settled_flag=None, pending_plans=None,
    dispatch_turn=None, slot_troops=None, army_busy_slots=None,
    human_wait_slots=None, waiting_formation_since=None, last_sent_plans=None,
    slot_paused_until=None, pending_troop_replan=None, last_planned_troops=None,
    last_growth_replan=None, live_marches_by_acc=None,
    march_mismatch_since=None, last_slot_dispatch_ts=None, manual_dc=None,
):
    if stop_event.wait(FARM_WATCHDOG_FAST_SECONDS):
        return
    last_cfg_sig = _farm_config_sig(load_farm_config(force=True))
    rr_cursor = 0
    last_send_meta = {}

    while not stop_event.is_set() and proc.poll() is None:
        with state_lock:
            has_pending = bool(pending_plans)
            turn_active = bool(dispatch_turn and dispatch_turn.get("acc"))
            needs_fast = has_pending or turn_active or any(
                acc in farm_connected and not (last_plans.get(acc) or {}).get("_is_final")
                for acc in farm_set
            )
        sleep_s = FARM_WATCHDOG_FAST_SECONDS if needs_fast else FARM_WATCHDOG_IDLE_SECONDS
        if stop_event.wait(sleep_s):
            break

        now = time.time()
        cur_cfg = load_farm_config()
        cur_cfg_sig = _farm_config_sig(cur_cfg)
        cfg_changed = cur_cfg_sig != last_cfg_sig
        res_changed = cfg_changed and (cur_cfg_sig[3] != last_cfg_sig[3] or cur_cfg_sig[5] != last_cfg_sig[5])
        if cfg_changed:
            last_cfg_sig = cur_cfg_sig
            log_farm(
                f"[FARM] Reloaded farm_config.json: min_slots={cur_cfg['min_slots']}, "
                f"max_slots={cur_cfg['max_slots']}, troops_per_march={cur_cfg['troops_per_march']}, "
                f"resources={cur_cfg['resources']}, node_level={cur_cfg['node_level']}, "
                f"train_all={cur_cfg['train_all_accounts']}"
            )

        dispatch_targets = []
        replan_targets = []
        reconnect_targets = []

        with state_lock:
            if dispatch_turn is not None and dispatch_turn.get("acc"):
                if (now - dispatch_turn.get("started_at", now)) >= FARM_DISPATCH_TURN_TIMEOUT or dispatch_turn["acc"] not in farm_connected:
                    timed_out_acc = dispatch_turn["acc"]
                    dispatch_turn["acc"] = None
                    dispatch_turn["expected_slots"] = set()
                    dispatch_turn["cooldown_until"] = now + FARM_DISPATCH_GAP_SECONDS
                    log_farm(
                        f"[FARM] [{os.path.basename(timed_out_acc).replace('.json', '')}] "
                        f"Dispatch turn timeout ({int(FARM_DISPATCH_TURN_TIMEOUT)}s); advancing queue.",
                        console_msg="",
                    )

            sorted_farms = sorted(farm_set)
            acct_idx_map = {a: idx for idx, a in enumerate(sorted_farms)}

            for acc in sorted_farms:
                if acc not in farm_connected:
                    continue
                acc_short = os.path.basename(acc).replace(".json", "")
                plan = last_plans.get(acc)
                act_set = active_slots.get(acc, set())
                ret_set = _prune_returning_slots(returning_slots, acc, now) if returning_slots is not None else set()
                hw_set = _prune_human_wait_slots(human_wait_slots, acc, now)
                ab_set = (army_busy_slots or {}).get(acc, set())
                extra_locked = ab_set | hw_set
                paused_set, resumed_slots = _prune_paused_slots(slot_paused_until, acc, now)
                if resumed_slots and plan and not plan.get("_no_troops"):
                    r_res = rosters.get(acc, {})
                    if r_res.get("troops"):
                        for rs in resumed_slots:
                            acct_ss = slot_reject_state.get(acc, {})
                            if rs in acct_ss:
                                acct_ss[rs]["lead_rotations"] = 0
                                acct_ss[rs]["backoff_until"] = 0.0
                                acct_ss[rs]["count"] = 0
                                acct_ss[rs].get("excl_h2", set()).clear()
                                acct_ss[rs].get("excl_heroes", set()).clear()
                        b_res, s_res = _build_locked_plan(
                            acc, r_res, act_set, busy_heroes.get(acc),
                            slot_heroes, slot_resources, slot_reject_state, pre_existing_slots.get(acc),
                            farm_cfg=cur_cfg,
                            rejected_lead_heroes=_prune_rejected_leads(rejected_lead_by_acc, acc, now),
                            returning_set=ret_set,
                            account_index=acct_idx_map.get(acc, 0),
                            slot_troops=slot_troops,
                            extra_locked_slots=extra_locked,
                            paused_slots=paused_set,
                        )
                        new_json_r = json.dumps(b_res, sort_keys=True)
                        if new_json_r != plan.get("_json"):
                            last_plans[acc] = {"_json": new_json_r, "_is_final": True, **b_res}
                            if has_final_plan is not None:
                                has_final_plan.add(acc)
                            slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in b_res["slots"]}
                            slot_resources[acc] = {s["index"]: s["resource"] for s in b_res["slots"]}
                            if slot_troops is not None:
                                slot_troops[acc] = {s["index"]: s["troop_count"] for s in b_res["slots"] if s.get("enabled", True)}
                            last_progress[acc] = now
                            rs_lbl = ",".join(f"S{i + 1}" for i in resumed_slots)
                            if pending_plans is not None:
                                pending_plans[acc] = (b_res, s_res, f"Resumed paused slot(s) {rs_lbl} after backoff")
                            else:
                                dispatch_targets.append((acc, acc_short, b_res, s_res))
                            continue
                rej_leads = _prune_rejected_leads(rejected_lead_by_acc, acc, now)
                acc_idx = acct_idx_map.get(acc, 0)

                # Periodically expire temporary last-resort single_hero flags so 2-hero attempts stay the norm
                acct_s_state = slot_reject_state.get(acc, {})
                for st in acct_s_state.values():
                    sh_until = st.get("single_hero_until", 0.0)
                    if st.get("single_hero") and sh_until > 0.0 and now >= sh_until:
                        st["single_hero"] = False
                        st["single_hero_until"] = 0.0
                        st.get("excl_h2", set()).clear()

                # Recover any slot stuck in waiting_formation past timeout even if the CLI stops repeating status
                if waiting_formation_since is not None and plan and not plan.get("_no_troops"):
                    r_wf = rosters.get(acc, {})
                    if r_wf.get("troops"):
                        wf_keys = [k for k in waiting_formation_since if k[0] == acc]
                        for wf_key in wf_keys:
                            wf_entry = waiting_formation_since.get(wf_key)
                            if not wf_entry or (now - wf_entry.get("since", now)) < FARM_WAITING_FORMATION_TIMEOUT_SECONDS:
                                continue
                            wf_s_idx = wf_key[1]
                            wf_built, wf_summary, wf_reason = _recover_waiting_formation_slot(
                                acc, wf_s_idx, wf_entry, r_wf, act_set, ret_set, ab_set, hw_set,
                                busy_heroes.get(acc), slot_heroes, slot_resources, slot_reject_state,
                                pre_existing_slots.get(acc), cur_cfg, rejected_lead_by_acc, acc_idx,
                                slot_troops=slot_troops, last_plans=last_plans,
                                has_final_plan=has_final_plan, last_progress=last_progress,
                                now_e=now, waiting_formation_since=waiting_formation_since,
                                slot_paused_until=slot_paused_until,
                            )
                            if wf_built:
                                if pending_plans is not None:
                                    pending_plans[acc] = (wf_built, wf_summary, wf_reason)
                                else:
                                    dispatch_targets.append((acc, acc_short, wf_built, wf_summary))
                                break
                            elif wf_reason:
                                log_farm(f"[FARM] [{acc_short}] {wf_reason}")

                if cfg_changed and plan and not plan.get("_no_troops"):
                    r = rosters.get(acc, {})
                    if r.get("troops"):
                        sr_arg = {} if res_changed else slot_resources
                        built, summary = _build_locked_plan(
                            acc, r, act_set, busy_heroes.get(acc),
                            slot_heroes, sr_arg, slot_reject_state, pre_existing_slots.get(acc),
                            farm_cfg=cur_cfg,
                            rejected_lead_heroes=rej_leads,
                            returning_set=ret_set,
                            account_index=acc_idx,
                            slot_troops=slot_troops,
                            extra_locked_slots=extra_locked,
                            paused_slots=paused_set,
                        )
                        if built["enabled"]:
                            new_json = json.dumps(built, sort_keys=True)
                            if new_json != plan.get("_json"):
                                last_plans[acc] = {"_json": new_json, "_is_final": True, **built}
                                if has_final_plan is not None:
                                    has_final_plan.add(acc)
                                slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in built["slots"]}
                                slot_resources[acc] = {s["index"]: s["resource"] for s in built["slots"]}
                                if slot_troops is not None:
                                    slot_troops[acc] = {s["index"]: s["troop_count"] for s in built["slots"] if s.get("enabled", True)}
                                if last_planned_troops is not None:
                                    last_planned_troops[acc] = _extract_primary_troop_count(r.get("troops"))[1]
                                last_progress[acc] = now
                                if pending_plans is not None:
                                    pending_plans[acc] = (built, summary, "Updated plan (config change)")
                                else:
                                    dispatch_targets.append((acc, acc_short, built, summary))
                                continue
                    elif plan.get("_is_fallback"):
                        fb = build_fallback_farm_plan(cur_cfg, account_index=acc_idx, roster=r)
                        new_json = json.dumps(fb, sort_keys=True)
                        if new_json != plan.get("_json"):
                            last_plans[acc] = {"_json": new_json, "_is_fallback": True, "_is_final": False, **fb}
                            slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in fb["slots"]}
                            slot_resources[acc] = {s["index"]: s["resource"] for s in fb["slots"]}
                            last_progress[acc] = now
                            if pending_plans is not None:
                                pending_plans[acc] = (fb, "Updated fallback plan", "Updated fallback plan")
                            else:
                                dispatch_targets.append((acc, acc_short, fb, "Updated fallback plan"))
                            continue

                if not plan:
                    lt = login_time.get(acc, 0.0)
                    r = rosters.get(acc, {})
                    elapsed = (now - lt) if lt > 0.0 else 0.0
                    has_full_roster = bool(r.get("troops") and r.get("heroes"))
                    if r.get("troops") and ((has_full_roster and elapsed >= FARM_ROSTER_SETTLE_SECONDS) or elapsed >= FARM_ROSTER_SETTLE_SECONDS + 1.0):
                        built, summary = _build_locked_plan(
                            acc, r, act_set, busy_heroes.get(acc),
                            slot_heroes, slot_resources, slot_reject_state, pre_existing_slots.get(acc),
                            farm_cfg=cur_cfg,
                            rejected_lead_heroes=rej_leads,
                            returning_set=ret_set,
                            account_index=acc_idx,
                            slot_troops=slot_troops,
                            extra_locked_slots=extra_locked,
                            paused_slots=paused_set,
                        )
                        if built["enabled"]:
                            last_plans[acc] = {"_json": json.dumps(built, sort_keys=True), "_is_final": True, **built}
                            if has_final_plan is not None:
                                has_final_plan.add(acc)
                            slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in built["slots"]}
                            slot_resources[acc] = {s["index"]: s["resource"] for s in built["slots"]}
                            if slot_troops is not None:
                                slot_troops[acc] = {s["index"]: s["troop_count"] for s in built["slots"] if s.get("enabled", True)}
                            if last_planned_troops is not None:
                                last_planned_troops[acc] = _extract_primary_troop_count(r.get("troops"))[1]
                            last_progress[acc] = now
                            if pending_plans is not None:
                                pending_plans[acc] = (built, summary, "Initial plan")
                            else:
                                dispatch_targets.append((acc, acc_short, built, summary))
                            continue
                        elif elapsed >= FARM_ROSTER_FALLBACK_SECONDS:
                            last_plans[acc] = {"_json": "{}", "_is_final": True, "_no_troops": True, "enabled": False, "slots": []}
                            if has_final_plan is not None:
                                has_final_plan.add(acc)
                            log_farm(f"[FARM] [{acc_short}] Roster settled with 0 deployable troops; waiting for training/troops.")
                            continue
                    if lt > 0.0 and elapsed >= FARM_ROSTER_FALLBACK_SECONDS:
                        if "troops" in r and _troop_total(r.get("troops")) == 0:
                            last_plans[acc] = {"_json": "{}", "_is_final": True, "_no_troops": True, "enabled": False, "slots": []}
                            if has_final_plan is not None:
                                has_final_plan.add(acc)
                            log_farm(f"[FARM] [{acc_short}] Empty troop roster detected; skipping fallback kickstarter.")
                            continue
                        fb = build_fallback_farm_plan(cur_cfg, account_index=acc_idx, roster=r)
                        last_plans[acc] = {"_json": json.dumps(fb, sort_keys=True), "_is_fallback": True, "_is_final": False, **fb}
                        slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in fb["slots"]}
                        slot_resources[acc] = {s["index"]: s["resource"] for s in fb["slots"]}
                        last_progress[acc] = now
                        if pending_plans is not None:
                            pending_plans[acc] = (fb, "Fallback kickstarter plan", "Fallback kickstarter plan")
                        else:
                            dispatch_targets.append((acc, acc_short, fb, "Fallback kickstarter plan"))
                    continue

                if pending_troop_replan is not None and acc in pending_troop_replan:
                    pending_troop_replan.discard(acc)
                    r_tr = rosters.get(acc, {})
                    if r_tr.get("troops"):
                        prev_enabled = sum(1 for s in (plan.get("slots") or []) if s.get("enabled", True))
                        tr_built, tr_summary = _build_locked_plan(
                            acc, r_tr, act_set, busy_heroes.get(acc),
                            slot_heroes, slot_resources, slot_reject_state, pre_existing_slots.get(acc),
                            farm_cfg=cur_cfg,
                            rejected_lead_heroes=rej_leads,
                            returning_set=ret_set,
                            account_index=acc_idx,
                            slot_troops=slot_troops,
                            extra_locked_slots=extra_locked,
                            paused_slots=paused_set,
                        )
                        new_enabled = sum(1 for s in (tr_built.get("slots") or []) if s.get("enabled", True))
                        if tr_built.get("enabled") and (plan.get("_no_troops") or new_enabled > prev_enabled):
                            new_json = json.dumps(tr_built, sort_keys=True)
                            if new_json != plan.get("_json"):
                                last_plans[acc] = {"_json": new_json, "_is_final": True, **tr_built}
                                if has_final_plan is not None:
                                    has_final_plan.add(acc)
                                slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in tr_built["slots"]}
                                slot_resources[acc] = {s["index"]: s["resource"] for s in tr_built["slots"]}
                                if slot_troops is not None:
                                    slot_troops[acc] = {s["index"]: s["troop_count"] for s in tr_built["slots"] if s.get("enabled", True)}
                                if last_planned_troops is not None:
                                    last_planned_troops[acc] = _extract_primary_troop_count(r_tr.get("troops"))[1]
                                if last_growth_replan is not None:
                                    last_growth_replan[acc] = now
                                last_progress[acc] = now
                                reason_tr = (
                                    f"Troops returned/grew; enabling slot(s) {prev_enabled}->{new_enabled}"
                                    if not plan.get("_no_troops")
                                    else "Troops now available; enabling auto-farm"
                                )
                                if pending_plans is not None:
                                    pending_plans[acc] = (tr_built, tr_summary, reason_tr)
                                else:
                                    dispatch_targets.append((acc, acc_short, tr_built, tr_summary))
                                continue

                if paused_set:
                    last_progress[acc] = max(last_progress.get(acc, 0.0), now)
                if not plan.get("enabled"):
                    continue
                prog = last_progress.get(acc, 0.0)
                if prog <= 0.0:
                    continue

                has_active_marches = bool(act_set)
                has_returning_marches = bool(ret_set)

                if army_busy_state is not None:
                    ab = army_busy_state.get(acc)
                    if ab and (now - ab["last_at"]) <= FARM_ARMY_BUSY_FRESH_SECONDS:
                        hold_limit = (
                            FARM_ARMY_BUSY_MAX_HOLD_SECONDS
                            if (has_active_marches or has_returning_marches)
                            else FARM_ARMY_BUSY_EMPTY_HOLD_SECONDS
                        )
                        if (now - ab["first_at"]) < hold_limit:
                            continue
                        army_busy_state.pop(acc, None)

                mm_trigger, mm_live, mm_expected, mm_for = _check_march_mismatch(
                    acc, plan, live_marches_by_acc, paused_set, hw_set, ret_set, ab_set,
                    waiting_formation_since, dispatch_turn, pending_plans,
                    login_time, last_slot_dispatch_ts, last_reconnect,
                    march_mismatch_since, cur_cfg, now,
                )
                if mm_trigger:
                    last_reconnect[acc] = now
                    last_replan[acc] = now
                    if march_mismatch_since is not None:
                        march_mismatch_since.pop(acc, None)
                    reconnect_targets.append((
                        acc,
                        acc_short,
                        f"March mismatch ({mm_live}/{mm_expected} live for {mm_for}s); cycling connection to re-sync...",
                    ))
                    continue

                idle_for = now - prog
                if has_active_marches:
                    if idle_for >= FARM_ACTIVE_STALL_RECONNECT_SECONDS and (now - last_reconnect.get(acc, 0.0)) >= FARM_STALL_RECONNECT_SECONDS:
                        last_reconnect[acc] = now
                        last_replan[acc] = now
                        reconnect_targets.append((
                            acc,
                            acc_short,
                            f"Stalled for {int(idle_for)}s with no march progress; cycling connection...",
                        ))
                    continue

                if has_returning_marches:
                    continue

                if idle_for >= FARM_STALL_RECONNECT_SECONDS and (now - last_reconnect.get(acc, 0.0)) >= FARM_STALL_RECONNECT_SECONDS:
                    last_reconnect[acc] = now
                    last_replan[acc] = now
                    reconnect_targets.append((
                        acc,
                        acc_short,
                        f"Stalled for {int(idle_for)}s with no march progress; cycling connection...",
                    ))
                elif idle_for >= FARM_STALL_REPLAN_SECONDS and (now - last_replan.get(acc, 0.0)) >= FARM_STALL_REPLAN_SECONDS:
                    last_replan[acc] = now
                    r_st = rosters.get(acc, {})
                    if r_st.get("troops"):
                        bh_st = busy_heroes.get(acc) or {}
                        active_bh = {k: exp for k, exp in bh_st.items() if exp > now}
                        if active_bh and len(active_bh) >= len(r_st.get("heroes") or []) and not act_set and not ret_set:
                            busy_heroes.pop(acc, None)
                            active_bh = {}
                            _enter_safe_mode(acc, f"stalled {int(idle_for)}s with all heroes busy", now=now)
                        st_built, st_summary = _build_locked_plan(
                            acc, r_st, act_set, active_bh,
                            slot_heroes, slot_resources, slot_reject_state, pre_existing_slots.get(acc),
                            farm_cfg=cur_cfg, rejected_lead_heroes=rej_leads, returning_set=ret_set,
                            account_index=acc_idx, slot_troops=slot_troops,
                            extra_locked_slots=extra_locked, paused_slots=paused_set,
                        )
                        clean_plan = {k: v for k, v in st_built.items() if not k.startswith("_")}
                        st_reason = f"Stalled for {int(idle_for)}s; rebuilt fresh farm_plan ({st_summary})"
                    else:
                        clean_plan = {k: v for k, v in plan.items() if not k.startswith("_")}
                        st_reason = f"Stalled for {int(idle_for)}s; re-sending farm_plan..."
                    if pending_plans is not None:
                        pending_plans.setdefault(acc, (clean_plan, "", st_reason))
                    else:
                        replan_targets.append((acc, acc_short, int(idle_for), clean_plan))

            if pending_plans is not None and dispatch_turn is not None and sorted_farms:
                if dispatch_turn.get("acc") is None and now >= dispatch_turn.get("cooldown_until", 0.0):
                    n_farms = len(sorted_farms)
                    for step_i in range(n_farms):
                        pick_i = (rr_cursor + step_i) % n_farms
                        acc = sorted_farms[pick_i]
                        if acc in pending_plans and acc in farm_connected:
                            rr_cursor = (pick_i + 1) % n_farms
                            built, summary, reason = pending_plans.pop(acc)
                            acc_short = os.path.basename(acc).replace(".json", "")
                            prev_sent = last_sent_plans.get(acc) if last_sent_plans is not None else None
                            _start_dispatch_turn(dispatch_turn, acc, built, now, prev_plan=prev_sent)
                            if last_sent_plans is not None:
                                last_sent_plans[acc] = built
                            dispatch_targets.append((acc, acc_short, built, summary or reason))
                            break

            if all_farms_settled_flag is not None and has_final_plan is not None:
                _recompute_settled_flag(farm_set, farm_connected, has_final_plan, all_farms_settled_flag)

        for acc, acc_short, built, summary in dispatch_targets:
            if summary:
                log_farm(f"[FARM] [{acc_short}] Roster Summary: {summary}", console_msg="")
            _send_validated_farm_plan(
                proc, send_lock, acc, acc_short, built,
                allow_all_disabled=True, last_send_meta=last_send_meta, now=now,
            )

        for acc, acc_short, rc_reason in reconnect_targets:
            log_farm(f"[FARM] [{acc_short}] {rc_reason}")
            if manual_dc is not None:
                with state_lock:
                    manual_dc.add(acc)
            send_json(proc, send_lock, {"action": "disconnect", "account": acc})
            if stop_event.wait(2.0):
                return
            send_json(proc, send_lock, {"action": "connect", "account": acc, "capture_path": acc})

        for acc, acc_short, idle_for, clean_plan in replan_targets:
            log_farm(f"[FARM] [{acc_short}] Stalled for {idle_for}s; re-sending validated farm_plan...")
            _send_validated_farm_plan(
                proc, send_lock, acc, acc_short, clean_plan,
                allow_all_disabled=False, last_send_meta=last_send_meta, force=True, now=now,
            )


def _farm_evt_has_progress(evt):
    for key in ("active_marches", "marches", "busy_slots", "active_targets"):
        val = evt.get(key)
        if isinstance(val, (list, tuple, dict)) and len(val) > 0:
            return True
        if isinstance(val, (int, float)) and val > 0:
            return True
    status = str(evt.get("status") or "").lower()
    if status in (
        "sent", "pending_confirm", "dispatched", "marching",
        "gathering", "returning", "returned", "home", "completed", "active",
    ):
        return True
    reason = str(evt.get("reason") or "").lower()
    if "no_node_passed_selector" in reason:
        return False
    return False



def _prune_paused_slots(slot_paused_until, acc, now):
    if slot_paused_until is None:
        return set(), []
    active = set()
    resumed = []
    for k in [k for k in list(slot_paused_until.keys()) if k[0] == acc]:
        ent = slot_paused_until.get(k) or {}
        if now < float(ent.get("until", 0.0)):
            active.add(k[1])
        else:
            resumed.append(k[1])
            slot_paused_until.pop(k, None)
            _set_live_paused(acc, k[1], None)
    return active, resumed


def _enter_slot_pause(slot_paused_until, acc, s_idx, now, base_seconds, reason):
    if slot_paused_until is None:
        return base_seconds, 1
    prev = slot_paused_until.get((acc, s_idx)) or {}
    strikes = int(prev.get("strikes", 0)) + 1
    dur = min(FARM_5607_MAX_BACKOFF_SECONDS, base_seconds * (2 ** max(0, strikes - 1)))
    entry = {"until": now + dur, "strikes": strikes, "reason": reason}
    slot_paused_until[(acc, s_idx)] = entry
    _set_live_paused(acc, s_idx, entry)
    return dur, strikes


def _clear_slot_pause(slot_paused_until, acc, s_idx):
    if slot_paused_until is not None:
        slot_paused_until.pop((acc, s_idx), None)
    _set_live_paused(acc, s_idx, None)


def _build_locked_plan(
    acc, r, act_set, busy_h, slot_heroes, slot_resources, slot_reject_state,
    pre_existing=None, farm_cfg=None, rejected_lead_heroes=None,
    returning_set=None, account_index=0, slot_troops=None,
    extra_locked_slots=None,
    paused_slots=None,
    allow_busy_fallback=True,
):
    cfg = farm_cfg if farm_cfg is not None else load_farm_config()
    if _is_safe_mode(acc, cfg):
        return _build_safe_fallback_plan(
            acc, r, act_set, busy_h, slot_heroes, slot_resources,
            pre_existing=pre_existing, farm_cfg=cfg, returning_set=returning_set,
            account_index=account_index, slot_troops=slot_troops,
            extra_locked_slots=extra_locked_slots,
        )
    try:
        sh = slot_heroes.get(acc, {})
        sr = slot_resources.get(acc, {})
        st = (slot_troops or {}).get(acc, {})
        cap_limit = cfg["troops_per_march"]
        pre_ex = set(pre_existing or ())
        lock_set = set(act_set or ()) | set(returning_set or ()) | set(extra_locked_slots or ())
        locked_h = {idx: sh[idx] for idx in lock_set if idx in sh}
        locked_r = {idx: sr[idx] for idx in lock_set if idx in sr}
        locked_t = {}
        for idx in lock_set:
            if idx in pre_ex:
                continue
            if st.get(idx, 0) > 0:
                locked_t[idx] = st[idx]
            elif idx in (returning_set or ()) or idx in (act_set or ()):
                locked_t[idx] = cap_limit
        s_state = slot_reject_state.get(acc, {})
        res_ov = {idx: st_s["res"] for idx, st_s in s_state.items() if "res" in st_s}
        excl_h = {idx: st_s["excl_heroes"] for idx, st_s in s_state.items() if st_s.get("excl_heroes")}
        excl_h2 = {idx: st_s["excl_h2"] for idx, st_s in s_state.items() if st_s.get("excl_h2")}
        trim_l = {idx: st_s["trim"] for idx, st_s in s_state.items() if st_s.get("trim", 0) > 0}
        single_h = {idx for idx, st_s in s_state.items() if st_s.get("single_hero")}
        good_pairs, bad_pairs = _get_pair_hints(acc, hero_meta=_roster_hero_meta(r))
        built, summary = build_farm_plan_from_roster(
            r, busy_h, len(act_set or ()), locked_h, res_ov, excl_h, trim_l, locked_r, pre_ex,
            farm_cfg=cfg,
            slot_single_hero=single_h,
            slot_exclude_h2=excl_h2,
            rejected_lead_heroes=rejected_lead_heroes,
            account_index=account_index,
            locked_troops=locked_t,
            paused_slots=paused_slots,
            preferred_pairs=good_pairs,
            bad_pairs=bad_pairs,
            allow_busy_fallback=allow_busy_fallback,
        )
        sanitized, _, issues = _validate_and_sanitize_plan(
            built, fallback_troop_id=PREFERRED_ENGINE_TROOP_ID, allow_all_disabled=True
        )
        if issues:
            summary = f"{summary} [sanitized: {len(issues)}]"
        return sanitized, summary
    except Exception as exc:
        _record_supervisor_exception("_build_locked_plan", exc, acc=acc)
        return _build_safe_fallback_plan(
            acc, r, act_set, busy_h, slot_heroes, slot_resources,
            pre_existing=pre_existing, farm_cfg=cfg, returning_set=returning_set,
            account_index=account_index, slot_troops=slot_troops,
            extra_locked_slots=extra_locked_slots,
        )


def _advance_slot_on_reject(acc, s_idx, cur_res, eh1, eh2, act_set, slot_resources, slot_reject_state, now):
    acct_slots = slot_reject_state.setdefault(acc, {})
    st = acct_slots.setdefault(
        s_idx,
        {"count": 0, "last_replan": 0.0, "excl_heroes": set(), "excl_h2": set(), "trim": 0, "tried_res": set(), "single_hero": False, "single_hero_until": 0.0},
    )
    st["count"] += 1
    if now - st["last_replan"] < FARM_REJECT_REPLAN_COOLDOWN:
        return None
    st["last_replan"] = now

    sr = slot_resources.get(acc, {})
    other_res = {sr[idx] for idx in act_set if idx != s_idx and idx in sr}
    if cur_res >= 0:
        st["tried_res"].add(cur_res)

    step = st["count"]
    reason_parts = []

    if FARM_ROTATE_RESOURCES_ON_REJECT and step in (1, 2, 4, 5):
        base_idx = FARM_RESOURCE_CYCLE.index(cur_res) if cur_res in FARM_RESOURCE_CYCLE else 0
        next_res = None
        for offset in range(1, len(FARM_RESOURCE_CYCLE) + 1):
            cand = FARM_RESOURCE_CYCLE[(base_idx + offset) % len(FARM_RESOURCE_CYCLE)]
            if cand not in other_res and cand not in st["tried_res"]:
                next_res = cand
                break
        if next_res is None:
            for offset in range(1, len(FARM_RESOURCE_CYCLE) + 1):
                cand = FARM_RESOURCE_CYCLE[(base_idx + offset) % len(FARM_RESOURCE_CYCLE)]
                if cand not in other_res:
                    next_res = cand
                    break
        if next_res is not None:
            st["res"] = next_res
            reason_parts.append(f"resource {cur_res}->{next_res}")

    if eh1 > 0 or eh2 > 0:
        if eh1 > 0:
            st["excl_heroes"].add(eh1)
        if eh2 > 0:
            st["excl_heroes"].add(eh2)
        reason_parts.append(f"swap heroes ({eh1},{eh2})")

    if len(FARM_TROOP_TRIM_FACTORS) > 1 and step >= 3 and st["trim"] < len(FARM_TROOP_TRIM_FACTORS) - 1:
        st["trim"] += 1
        pct = int(FARM_TROOP_TRIM_FACTORS[st["trim"]] * 100)
        reason_parts.append(f"troops={pct}%")

    return ", ".join(reason_parts) or "retry"


def _apply_5607_step(acc, s_idx, eh1, eh2, r, act_set, ret_set, busy_h, slot_heroes, slot_resources, slot_reject_state, pre_existing, farm_cfg, rejected_lead_by_acc, account_index, now_e, slot_troops=None, extra_locked_slots=None, slot_paused_until=None):
    acct_slots = slot_reject_state.setdefault(acc, {})
    st = acct_slots.setdefault(
        s_idx,
        {"count": 0, "last_replan": 0.0, "excl_heroes": set(), "excl_h2": set(), "trim": 0, "tried_res": set(), "single_hero": False, "single_hero_until": 0.0, "lead_rotations": 0, "backoff_until": 0.0},
    )
    if now_e < st.get("backoff_until", 0.0):
        return None, "", ""
    st["count"] += 1
    if st["count"] < 2 or (now_e - st["last_replan"]) < FARM_5607_REPLAN_COOLDOWN:
        return None, "", ""

    st["last_replan"] = now_e
    st["count"] = 0
    _record_bad_pair(acc, eh1, eh2, now_e, force_ban=True)
    other_act = {idx for idx in act_set if idx != s_idx}
    other_ret = {idx for idx in ret_set if idx != s_idx}
    other_extra = {idx for idx in (extra_locked_slots or ()) if idx != s_idx}
    rej_leads = _prune_rejected_leads(rejected_lead_by_acc, acc, now_e)

    def _slot_pair(plan_obj):
        for sl in (plan_obj.get("slots") or []):
            if sl.get("index") == s_idx:
                return (sl.get("hero1", 0), sl.get("hero2", 0))
        return None

    def _enter_exhausted_backoff():
        rots = st.get("lead_rotations", 0)
        st["lead_rotations"] = 0
        st.get("excl_h2", set()).clear()
        st.get("excl_heroes", set()).clear()
        dur, strikes = _enter_slot_pause(slot_paused_until, acc, s_idx, now_e, FARM_5607_EXHAUSTED_BACKOFF_SECONDS, "error_5607")
        st["backoff_until"] = now_e + dur
        paused_now, _ = _prune_paused_slots(slot_paused_until, acc, now_e)
        paused_now.add(s_idx)
        b_pause, s_pause = _build_locked_plan(
            acc, r, other_act, busy_h, slot_heroes, slot_resources,
            slot_reject_state, pre_existing, farm_cfg=farm_cfg,
            rejected_lead_heroes=rej_leads, returning_set=other_ret,
            account_index=account_index, slot_troops=slot_troops,
            extra_locked_slots=other_extra, paused_slots=paused_now,
        )
        return b_pause, s_pause, f"rotation cap reached ({rots} lead rotation(s)); pausing slot in CLI for {int(dur)}s (strike {strikes})"

    def _try_rotate_lead_keep_two():
        old_excl_h = set(st["excl_heroes"])
        old_excl_h2 = set(st.get("excl_h2", set()))
        had_rej = (rej_leads is not None and eh1 in rej_leads)
        if eh1 > 0:
            st["excl_heroes"].add(eh1)
            _ban_rejected_lead(rejected_lead_by_acc, acc, eh1, now_e)
        st.get("excl_h2", set()).clear()
        st["single_hero"] = False
        st["single_hero_until"] = 0.0
        cur_rej = _prune_rejected_leads(rejected_lead_by_acc, acc, now_e)
        cur_paused_5607, _ = _prune_paused_slots(slot_paused_until, acc, now_e)
        b_rot, s_rot = _build_locked_plan(
            acc, r, other_act, busy_h, slot_heroes, slot_resources,
            slot_reject_state, pre_existing, farm_cfg=farm_cfg,
            rejected_lead_heroes=cur_rej, returning_set=other_ret,
            account_index=account_index, slot_troops=slot_troops,
            extra_locked_slots=other_extra, paused_slots=cur_paused_5607,
        )
        rot_pair = _slot_pair(b_rot)
        if rot_pair and rot_pair[0] > 0 and rot_pair[0] != eh1 and rot_pair[1] > 0:
            st["lead_rotations"] = st.get("lead_rotations", 0) + 1
            return b_rot, s_rot, f"rotate lead hero {eh1}->{rot_pair[0]} after {len(old_excl_h2)} failed h2 try(s) (keep 2 heroes)"
        st["excl_heroes"] = old_excl_h
        st["excl_h2"] = old_excl_h2
        if eh1 > 0 and not had_rej:
            _unban_rejected_lead(rejected_lead_by_acc, acc, eh1)
        return None, "", ""

    if eh2 > 0:
        if not _hero_can_carry_assistant(_roster_hero_stars(r), eh1):
            st["single_hero"] = True
            st["single_hero_until"] = now_e + FARM_SINGLE_HERO_RETRY_SECONDS
            cur_paused_star, _ = _prune_paused_slots(slot_paused_until, acc, now_e)
            built, summary = _build_locked_plan(
                acc, r, other_act, busy_h, slot_heroes, slot_resources,
                slot_reject_state, pre_existing, farm_cfg=farm_cfg,
                rejected_lead_heroes=rej_leads, returning_set=other_ret,
                account_index=account_index, slot_troops=slot_troops,
                extra_locked_slots=other_extra, paused_slots=cur_paused_star,
            )
            return built, summary, f"drop assistant {eh2} (lead {eh1} under {FARM_ASSISTANT_MIN_STAR} stars)"
        excl_h2 = st.setdefault("excl_h2", set())
        excl_h2.add(eh2)
        if len(excl_h2) <= FARM_5607_MAX_H2_SWAPS:
            # First try up to FARM_5607_MAX_H2_SWAPS alternate 2nd heroes with the same lead
            st["single_hero"] = False
            cur_paused_h2, _ = _prune_paused_slots(slot_paused_until, acc, now_e)
            built, summary = _build_locked_plan(
                acc, r, other_act, busy_h, slot_heroes, slot_resources,
                slot_reject_state, pre_existing, farm_cfg=farm_cfg,
                rejected_lead_heroes=rej_leads, returning_set=other_ret,
                account_index=account_index, slot_troops=slot_troops,
                extra_locked_slots=other_extra, paused_slots=cur_paused_h2,
            )
            new_pair = _slot_pair(built)
            if new_pair and new_pair[1] > 0:
                return built, summary, f"swap 2nd hero {eh2}->{new_pair[1]} (keep 2 heroes)"

        # Stop churning the whole roster once a slot already rotated leads FARM_5607_MAX_LEAD_ROTATIONS times
        if st.get("lead_rotations", 0) >= FARM_5607_MAX_LEAD_ROTATIONS:
            return _enter_exhausted_backoff()

        # Capped out alternate 2nd heroes (or none left) -> rotate lead hero while keeping 2-hero priority
        b_rot, s_rot, r_rot = _try_rotate_lead_keep_two()
        if b_rot:
            return b_rot, s_rot, r_rot

        # Last resort: no alternate 2-hero lead pair exists -> drop to solo for TTL
        st["single_hero"] = True
        st["single_hero_until"] = now_e + FARM_SINGLE_HERO_RETRY_SECONDS
        cur_paused_solo, _ = _prune_paused_slots(slot_paused_until, acc, now_e)
        built, summary = _build_locked_plan(
            acc, r, other_act, busy_h, slot_heroes, slot_resources,
            slot_reject_state, pre_existing, farm_cfg=farm_cfg,
            rejected_lead_heroes=_prune_rejected_leads(rejected_lead_by_acc, acc, now_e),
            returning_set=other_ret,
            account_index=account_index, slot_troops=slot_troops,
            extra_locked_slots=other_extra, paused_slots=cur_paused_solo,
        )
        return built, summary, f"last resort drop 2nd hero {eh2} (try solo {eh1})"

    # Solo lead failed 5607 too -> cap lead rotations, otherwise rotate and re-enable 2-hero pair
    if st.get("lead_rotations", 0) >= FARM_5607_MAX_LEAD_ROTATIONS:
        return _enter_exhausted_backoff()
    st["single_hero"] = False
    st["single_hero_until"] = 0.0
    st.get("excl_h2", set()).clear()
    if eh1 > 0:
        st["excl_heroes"].add(eh1)
        _ban_rejected_lead(rejected_lead_by_acc, acc, eh1, now_e)
    st["lead_rotations"] = st.get("lead_rotations", 0) + 1
    cur_paused_sl, _ = _prune_paused_slots(slot_paused_until, acc, now_e)
    built, summary = _build_locked_plan(
        acc, r, other_act, busy_h, slot_heroes, slot_resources,
        slot_reject_state, pre_existing, farm_cfg=farm_cfg,
        rejected_lead_heroes=_prune_rejected_leads(rejected_lead_by_acc, acc, now_e),
        returning_set=other_ret,
        account_index=account_index, slot_troops=slot_troops,
        extra_locked_slots=other_extra, paused_slots=cur_paused_sl,
    )
    return built, summary, f"swap lead hero {eh1}"


def _recover_waiting_formation_slot(
    acc, s_idx, wf_entry, r, act_set, ret_set, ab_set, hw_set,
    busy_h, slot_heroes, slot_resources, slot_reject_state,
    pre_existing, farm_cfg, rejected_lead_by_acc, account_index,
    slot_troops, last_plans, has_final_plan, last_progress,
    now_e, waiting_formation_since, slot_paused_until=None,
):
    acct_slots = slot_reject_state.setdefault(acc, {})
    st = acct_slots.setdefault(
        s_idx,
        {"count": 0, "last_replan": 0.0, "excl_heroes": set(), "excl_h2": set(), "trim": 0, "tried_res": set(), "single_hero": False, "single_hero_until": 0.0, "lead_rotations": 0, "backoff_until": 0.0},
    )
    eh1 = _parse_int((wf_entry or {}).get("hero1"))
    if eh1 <= 0:
        eh1 = (slot_heroes.get(acc, {}).get(s_idx) or (0, 0))[0]
    st["single_hero"] = False
    st["single_hero_until"] = 0.0
    st.get("excl_h2", set()).clear()
    st["count"] = 0
    if eh1 > 0:
        st["excl_heroes"].add(eh1)
        _ban_rejected_lead(rejected_lead_by_acc, acc, eh1, now_e)
    other_act = {idx for idx in act_set if idx != s_idx}
    other_ret = {idx for idx in ret_set if idx != s_idx}
    other_extra = {idx for idx in (set(ab_set or ()) | set(hw_set or ())) if idx != s_idx}
    cur_rej = _prune_rejected_leads(rejected_lead_by_acc, acc, now_e)
    old_json = (last_plans.get(acc) or {}).get("_json")

    def _try_commit(built_obj, summary_obj, reason_suffix=""):
        if not built_obj or not built_obj.get("enabled"):
            return None
        new_json = json.dumps(built_obj, sort_keys=True)
        if new_json == old_json:
            return None
        if eh1 > 0:
            new_slot = next((sl for sl in (built_obj.get("slots") or []) if sl.get("index") == s_idx), None)
            if not new_slot or _parse_int(new_slot.get("hero1")) == eh1:
                return None
        if waiting_formation_since is not None:
            waiting_formation_since.pop((acc, s_idx), None)
        last_plans[acc] = {"_json": new_json, "_is_final": True, **built_obj}
        if has_final_plan is not None:
            has_final_plan.add(acc)
        slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in built_obj["slots"]}
        slot_resources[acc] = {s["index"]: s["resource"] for s in built_obj["slots"]}
        if slot_troops is not None:
            slot_troops[acc] = {s["index"]: s["troop_count"] for s in built_obj["slots"] if s.get("enabled", True)}
        last_progress[acc] = now_e
        return built_obj, summary_obj, f"Slot {s_idx + 1} waiting_formation timeout ({int(FARM_WAITING_FORMATION_TIMEOUT_SECONDS)}s); rotated lead hero {eh1}{reason_suffix}"

    cur_paused, _ = _prune_paused_slots(slot_paused_until, acc, now_e)
    built, summary = _build_locked_plan(
        acc, r, other_act, busy_h, slot_heroes, slot_resources,
        slot_reject_state, pre_existing, farm_cfg=farm_cfg,
        rejected_lead_heroes=cur_rej, returning_set=other_ret,
        account_index=account_index, slot_troops=slot_troops,
        extra_locked_slots=other_extra, paused_slots=cur_paused,
    )
    committed = _try_commit(built, summary)
    if committed:
        return committed

    # Pool may be exhausted only by stale per-slot/global lead rejections; retry excluding ONLY eh1
    # while keeping all active/returning/army_busy/human_wait slots locked so we never steal heroes.
    if eh1 > 0:
        old_excl_h = set(st["excl_heroes"])
        st["excl_heroes"] = {eh1}
        built_reused, summary_reused = _build_locked_plan(
            acc, r, other_act, busy_h, slot_heroes, slot_resources,
            slot_reject_state, pre_existing, farm_cfg=farm_cfg,
            rejected_lead_heroes=None, returning_set=other_ret,
            account_index=account_index, slot_troops=slot_troops,
            extra_locked_slots=other_extra, paused_slots=cur_paused,
        )
        committed_reused = _try_commit(built_reused, summary_reused, " (reused idle hero pool)")
        if committed_reused:
            return committed_reused
        st["excl_heroes"] = old_excl_h

    # Genuinely no alternate idle hero left (other heroes are locked on active slots); bump timer to retry calmly
    if waiting_formation_since is not None and (acc, s_idx) in waiting_formation_since:
        waiting_formation_since[(acc, s_idx)]["since"] = now_e
    return None, "", f"Slot {s_idx + 1} waiting_formation timeout ({int(FARM_WAITING_FORMATION_TIMEOUT_SECONDS)}s); no alternate idle hero available, keeping lead {eh1} (retrying in {int(FARM_WAITING_FORMATION_TIMEOUT_SECONDS)}s)"


def farm_cli_supervisor(farm_env, handle=None, skip_startup_delay=False):
    if not ENABLE_AUTO_FARM:
        return
    stop_flag = handle.stop_event if handle is not None else threading.Event()
    if (not skip_startup_delay) and FARM_STARTUP_DELAY > 0 and scan_json_dir(FARM_ACCOUNTS_DIR):
        log_farm(f"[FARM] Waiting {int(FARM_STARTUP_DELAY)}s for healing login wave to finish before starting farm CLI...")
        deadline = time.time() + FARM_STARTUP_DELAY
        while not _should_stop(stop_flag) and time.time() < deadline:
            stop_flag.wait(1.0)
    while not _should_stop(stop_flag):
        farm_files = scan_json_dir(FARM_ACCOUNTS_DIR)
        if not farm_files:
            stop_flag.wait(FARM_SCAN_INTERVAL)
            continue

        farm_bin = FARM_BINARY_NAME if os.path.exists(FARM_BINARY_NAME) else BINARY_NAME
        try:
            os.chmod(farm_bin, 0o755)
        except OSError as exc:
            log_farm(f"[FARM] Warning: could not chmod +x {farm_bin}: {exc}")
        write_accounts_json(FARM_DATA_DIR, farm_files)
        log_farm(f"[FARM] Loaded {len(farm_files)} farm account(s) in isolated CLI ({os.path.basename(farm_bin)}, supervisor {FARM_SUPERVISOR_VERSION})...")

        proc = _popen_farm_low_prio([farm_bin], farm_env)
        active_processes.append(proc)
        process_labels[proc.pid] = "Farm CLI"
        f_send_lock = threading.Lock()
        f_state_lock = threading.Lock()
        f_stop = threading.Event()
        if handle is not None:
            handle.set_process(proc, f_send_lock, f_stop)
        f_reconnect_q = UniqueQueue()

        farm_set = set(farm_files)
        farm_connected = set()
        farm_in_flight = set()
        farm_zombies = set()
        manual_dc = set()
        last_plans = {}
        last_sent_plans = {}
        last_progress = {}
        last_replan = {}
        last_reconnect = {}
        farm_connect_started = {}
        farm_failures = {}
        farm_last_seen = {}
        farm_last_retry = {}
        rosters = {}
        busy_heroes = {}
        active_slots = {}
        returning_slots = {}
        human_wait_slots = {}
        waiting_formation_since = {}
        slot_paused_until = {}
        hero_busy_streak = {}
        last_send_meta = {}
        last_cli_err_recovery = {}
        pre_existing_slots = {}
        slot_heroes = {}
        slot_resources = {}
        slot_troops = {}
        slot_reject_state = {}
        account_reject_state = {}
        army_busy_state = {}
        army_busy_slots = {}
        slot_error_counts = {}
        pending_plans = {}
        dispatch_turn = {"acc": None, "started_at": 0.0, "expected_slots": set(), "cooldown_until": 0.0}
        rejected_lead_by_acc = {}
        disabled_once = set()
        trained_once = set()
        login_time = {}
        last_backoff_log = {}
        last_status_sig = {}
        has_final_plan = set()
        all_farms_settled_flag = [False]
        live_marches_by_acc = {}
        march_mismatch_since = {}
        last_slot_dispatch_ts = {}
        last_army_by_acc = {}
        raw_army_logged = {}
        hero_summary_logged = {}
        last_farm_state_sig = {}
        last_planned_troops = {}
        last_growth_replan = {}
        pending_troop_replan = set()
        last_farm_activity_ts = [0.0]
        secondary_state = {"active": None, "results": set(), "done": False, "started_at": 0.0}
        sent_wave = False

        threading.Thread(target=restart_after_delay, args=(proc, f_send_lock, FARM_RESTART_INTERVAL, f_stop, "[FARM] "), daemon=True).start()
        threading.Thread(
            target=reconnect_worker,
            args=(proc, f_send_lock, f_reconnect_q, farm_connected, farm_in_flight, manual_dc, farm_connect_started, farm_failures, farm_last_retry, farm_last_seen, f_state_lock, f_stop, "[FARM] "),
            daemon=True,
        ).start()
        threading.Thread(
            target=watchdog_worker,
            args=(proc, farm_set, f_reconnect_q, farm_connected, farm_in_flight, farm_zombies, farm_connect_started, farm_failures, farm_last_seen, farm_last_retry, f_state_lock, f_send_lock, f_stop, False, "[FARM] ", farm_zombie_cooldown, FARM_LOGIN_DELAY_MAX),
            daemon=True,
        ).start()
        threading.Thread(
            target=farm_folder_watcher,
            args=(
                proc, f_send_lock, f_state_lock, farm_set, manual_dc,
                last_plans, last_progress, last_replan, last_reconnect,
                busy_heroes, active_slots, returning_slots, pre_existing_slots,
                slot_heroes, slot_resources, slot_reject_state, account_reject_state,
                f_stop, army_busy_state, farm_connect_started, farm_last_seen,
                farm_failures, has_final_plan, all_farms_settled_flag,
                slot_error_counts, pending_plans, dispatch_turn, slot_troops, army_busy_slots,
                human_wait_slots, waiting_formation_since, last_sent_plans,
                slot_paused_until, hero_busy_streak,
            ),
            daemon=True,
        ).start()
        threading.Thread(
            target=farm_stall_watchdog,
            args=(
                proc, f_send_lock, f_state_lock, farm_set, farm_connected, rosters,
                last_plans, last_progress, last_replan, last_reconnect, login_time,
                busy_heroes, active_slots, returning_slots, pre_existing_slots,
                slot_heroes, slot_resources, slot_reject_state, f_stop,
                army_busy_state, rejected_lead_by_acc,
                has_final_plan, all_farms_settled_flag, pending_plans, dispatch_turn,
                slot_troops, army_busy_slots, human_wait_slots, waiting_formation_since,
                last_sent_plans, slot_paused_until, pending_troop_replan,
                last_planned_troops, last_growth_replan, live_marches_by_acc,
                march_mismatch_since, last_slot_dispatch_ts, manual_dc,
            ),
            daemon=True,
        ).start()
        threading.Thread(
            target=farm_secondary_worker,
            args=(
                proc, f_send_lock, f_state_lock, f_stop,
                farm_connected, farm_in_flight, login_time,
                dispatch_turn, pending_plans, waiting_formation_since,
                human_wait_slots, returning_slots, pending_troop_replan,
                army_busy_slots, slot_paused_until, march_mismatch_since,
                last_farm_activity_ts, secondary_state,
            ),
            daemon=True,
        ).start()

        try:
            for line in proc.stdout:
                line = line.strip()
                if not line:
                    continue
                if any(tok in line for tok in FARM_SKIP_BEFORE_JSON):
                    continue
                if all_farms_settled_flag[0] and any(tok in line for tok in FARM_ROSTER_SKIP_AFTER_PLAN):
                    continue
                try:
                    evt = json.loads(line)
                except Exception:
                    if "player_id" not in line:
                        log_farm(f"[FARM] {line[:130]}")
                    continue

                evt_type = evt.get("type", "")
                evt_msg = str(evt.get("message", ""))
                evt_msg_low = evt_msg.lower()
                acc = evt.get("account", "")
                acc_short = os.path.basename(acc).replace(".json", "") if acc else ""

                if not sent_wave and evt_type == "ready":
                    sent_wave = True
                    disable_non_farm_actions(proc, f_send_lock)
                    threading.Thread(
                        target=initial_login_wave,
                        args=(proc, farm_files, f_send_lock, farm_connect_started, farm_last_seen, f_state_lock, f_stop, "[FARM] ", FARM_LOGIN_DELAY_MIN, FARM_LOGIN_DELAY_MAX),
                        daemon=True,
                    ).start()
                    continue

                if acc and (evt_type == "disconnected" or (evt_type == "connection" and evt.get("connected") is False) or (evt_type == "log" and any(w in evt_msg_low for w in ("disconnected", "connection closed", "socket closed")))):
                    with f_state_lock:
                        farm_connected.discard(acc)
                        farm_zombies.discard(acc)
                        _reset_farm_account_state(
                            acc, last_plans, last_progress, last_replan, last_reconnect,
                            busy_heroes, active_slots, returning_slots, pre_existing_slots,
                            slot_heroes, slot_resources, slot_reject_state, account_reject_state,
                            army_busy_state, slot_error_counts, pending_plans, dispatch_turn,
                            slot_troops, army_busy_slots, human_wait_slots, waiting_formation_since,
                            last_sent_plans, slot_paused_until, hero_busy_streak,
                        )
                        rosters.pop(acc, None)
                        last_send_meta.pop(acc, None)
                        live_marches_by_acc.pop(acc, None)
                        march_mismatch_since.pop(acc, None)
                        last_slot_dispatch_ts.pop(acc, None)
                        last_army_by_acc.pop(acc, None)
                        raw_army_logged.pop(acc, None)
                        hero_summary_logged.pop(acc, None)
                        last_farm_state_sig.pop(acc, None)
                        last_planned_troops.pop(acc, None)
                        last_growth_replan.pop(acc, None)
                        pending_troop_replan.discard(acc)
                        disabled_once.discard(acc)
                        trained_once.discard(acc)
                        login_time.pop(acc, None)
                        with _sd_drain_lock:
                            _sd_acc_states.pop(acc, None)
                        has_final_plan.discard(acc)
                        all_farms_settled_flag[0] = False
                        if acc in manual_dc:
                            manual_dc.discard(acc)
                            continue
                    _record_disconnect_event(acc)
                    log_farm(f"[FARM] [{acc_short}] connection lost: {json.dumps(evt)}")
                    schedule_reconnect(acc, f_reconnect_q, farm_connected, farm_in_flight, farm_connect_started, farm_failures, farm_last_retry, f_state_lock)
                    continue

                if acc and evt_type == "log" and "already connected" in evt_msg_low:
                    with f_state_lock:
                        farm_connected.discard(acc)
                        farm_zombies.add(acc)
                        farm_in_flight.discard(acc)
                        manual_dc.discard(acc)
                        all_farms_settled_flag[0] = False
                    schedule_reconnect(acc, f_reconnect_q, farm_connected, farm_in_flight, farm_connect_started, farm_failures, farm_last_retry, f_state_lock)
                    continue

                if ((evt_type == "connection" and evt.get("connected") is True) or (evt_type == "log" and "connected and ready" in evt_msg_low)) and acc:
                    now = time.time()
                    should_disable = False
                    should_train = False
                    cur_cfg = load_farm_config()
                    with f_state_lock:
                        farm_connected.add(acc)
                        farm_zombies.discard(acc)
                        farm_in_flight.discard(acc)
                        manual_dc.discard(acc)
                        farm_connect_started.pop(acc, None)
                        farm_failures.pop(acc, None)
                        farm_last_seen[acc] = now
                        login_time.setdefault(acc, now)
                        last_farm_activity_ts[0] = now
                        if acc not in disabled_once:
                            disabled_once.add(acc)
                            should_disable = True
                        if ENABLE_FARM_TRAIN and is_farm_train_account(acc, cur_cfg) and acc not in trained_once:
                            trained_once.add(acc)
                            should_train = True
                    if should_disable:
                        disable_non_farm_actions(proc, f_send_lock, acc)
                    if should_train:
                        send_json(proc, f_send_lock, {
                            "action": "training_start",
                            "account": acc,
                            "count": cur_cfg.get("train_count", FARM_TRAIN_COUNT),
                        })
                    continue

                if evt_type in ("farm_roster", "heroes", "army", "special_vehicles", "account_stats") and acc:
                    troop_check_log = None
                    raw_army_log = None
                    with f_state_lock:
                        now_r = time.time()
                        farm_connected.add(acc)
                        farm_last_seen[acc] = now_r
                        login_time.setdefault(acc, now_r)
                        existing_plan = last_plans.get(acc)
                        r = rosters.setdefault(acc, {})
                        if evt_type == "army":
                            if FARM_LOG_RAW_ARMY:
                                raw_payload = json.dumps(evt, separators=(",", ":"), ensure_ascii=True)
                                seen_info = raw_army_logged.get(acc)
                                if seen_info is None:
                                    seen_info = {"count": 0, "last": None}
                                    raw_army_logged[acc] = seen_info
                                if seen_info["count"] < FARM_RAW_ARMY_MAX_PER_ACC and raw_payload != seen_info["last"]:
                                    seen_info["count"] += 1
                                    seen_info["last"] = raw_payload
                                    raw_clip = raw_payload[:1200] + ("..." if len(raw_payload) > 1200 else "")
                                    raw_army_log = f"[FARM] [{acc_short}] Raw army #{seen_info['count']}: {raw_clip}"
                            troops_list = _extract_list(evt, ("troops", "army", "units", "items", "list"))
                            if troops_list:
                                new_tid, new_cnt = _extract_primary_troop_count(troops_list)
                                prev_army = last_army_by_acc.get(acc)
                                prev_cnt = prev_army[1] if prev_army else None
                                last_army_by_acc[acc] = (new_tid, new_cnt, now_r)
                                lm = live_marches_by_acc.get(acc) or {"count": 0, "engine_total": 0}
                                if prev_cnt is None or abs(new_cnt - prev_cnt) >= FARM_ARMY_LOG_DELTA_MIN:
                                    delta_str = "" if prev_cnt is None else f" ({new_cnt - prev_cnt:+,})"
                                    m_cnt = lm.get("count", 0)
                                    m_eng = lm.get("engine_total", 0)
                                    if m_cnt > 0:
                                        troop_check_log = (
                                            f"[FARM] [{acc_short}] Troop check: army {new_tid}={new_cnt:,}{delta_str} | "
                                            f"marching {PREFERRED_ENGINE_TROOP_ID}={m_eng:,} ({m_cnt} march(es)) | "
                                            f"sum_if_idle={new_cnt + m_eng:,}"
                                        )
                                    else:
                                        troop_check_log = (
                                            f"[FARM] [{acc_short}] Troop check: army {new_tid}={new_cnt:,}{delta_str} | "
                                            f"marching=0 (all home)"
                                        )
                        if existing_plan and not existing_plan.get("_is_fallback"):
                            if evt_type == "army":
                                troops_list = _extract_list(evt, ("troops", "army", "units", "items", "list"))
                                if troops_list and _troop_total(troops_list) > _troop_total(r.get("troops")):
                                    r["troops"] = troops_list
                                    new_tid, new_cnt = _extract_primary_troop_count(troops_list)
                                    paused_now, _ = _prune_paused_slots(slot_paused_until, acc, now_r)
                                    has_disabled_slot = any(
                                        not s.get("enabled", True) and s.get("index", -1) not in paused_now
                                        for s in (existing_plan.get("slots") or [])
                                    )
                                    base_cnt = last_planned_troops.get(acc, 0)
                                    grown_enough = (new_cnt - base_cnt) >= FARM_TROOP_GROWTH_REPLAN_MIN
                                    cd_ok = (now_r - last_growth_replan.get(acc, 0.0)) >= FARM_TROOP_GROWTH_REPLAN_COOLDOWN
                                    if existing_plan.get("_no_troops") or (has_disabled_slot and grown_enough and cd_ok):
                                        pending_troop_replan.add(acc)
                                        all_farms_settled_flag[0] = False
                            already_handled_plan = True
                        else:
                            already_handled_plan = False

                        if not already_handled_plan:
                            if evt_type == "farm_roster":
                                for k, v in evt.items():
                                    if isinstance(v, list):
                                        if v or not r.get(k):
                                            r[k] = v
                                    elif v is not None:
                                        r[k] = v
                            elif evt_type == "heroes":
                                heroes_list = _extract_list(evt, ("heroes", "items", "list"))
                                if heroes_list or not r.get("heroes"):
                                    r["heroes"] = heroes_list
                                if heroes_list:
                                    parts = []
                                    can_assist = 0
                                    for _h in heroes_list:
                                        if not isinstance(_h, dict):
                                            continue
                                        _hid = _parse_int(_h.get("id") or _h.get("Id") or _h.get("hero_id") or _h.get("heroId"))
                                        if _hid <= 0:
                                            continue
                                        _lvl = _parse_int(_h.get("level") or _h.get("Level"), 0)
                                        _rs = _h.get("star") if "star" in _h else _h.get("Star")
                                        _st = _parse_int(_rs, 0) if _rs is not None else -1
                                        if _st >= FARM_ASSISTANT_MIN_STAR or _st <= 0 or _st > 6:
                                            can_assist += 1
                                        parts.append(f"{_hid}(L{_lvl},S{_st})" if _st >= 0 else f"{_hid}(L{_lvl})")
                                    if parts:
                                        _hsig = ", ".join(parts)
                                        _hinfo = hero_summary_logged.setdefault(acc, {"count": 0, "last": None})
                                        if _hinfo["count"] < 2 and _hsig != _hinfo["last"]:
                                            _hinfo["count"] += 1
                                            _hinfo["last"] = _hsig
                                            log_farm(
                                                f"[FARM] [{acc_short}] Heroes: {_hsig} | "
                                                f"assistant_leads(S>={FARM_ASSISTANT_MIN_STAR})={can_assist}/{len(parts)}"
                                            )
                            elif evt_type == "army":
                                troops_list = _extract_list(evt, ("troops", "army", "units", "items", "list"))
                                if troops_list or not r.get("troops"):
                                    r["troops"] = troops_list
                            elif evt_type == "special_vehicles":
                                veh_list = _extract_list(evt, ("special_vehicles", "vehicles", "items", "list"))
                                if veh_list or not r.get("special_vehicles"):
                                    r["special_vehicles"] = veh_list
                            elif evt_type == "account_stats":
                                for k in ("slot_limit", "slotLimit", "castle_level", "castleLevel", "march_capacity", "marchCapacity"):
                                    if evt.get(k) is not None:
                                        r[k] = evt[k]
                            if existing_plan and existing_plan.get("_is_fallback") and r.get("troops"):
                                last_plans.pop(acc, None)
                                has_final_plan.discard(acc)
                                all_farms_settled_flag[0] = False
                    if raw_army_log:
                        log_farm(raw_army_log)
                    if troop_check_log:
                        log_farm(troop_check_log)
                    continue

                if evt_type == "farm_state":
                    now_fs = time.time()
                    fs_log = None
                    with f_state_lock:
                        if acc:
                            farm_last_seen[acc] = now_fs
                            if _farm_evt_has_progress(evt):
                                last_progress[acc] = now_fs
                            fs_info = _summarize_farm_state_marches(evt)
                            live_marches_by_acc[acc] = fs_info
                            prev_sig = last_farm_state_sig.get(acc)
                            if fs_info["sig"] != prev_sig:
                                last_farm_state_sig[acc] = fs_info["sig"]
                                if prev_sig is not None:
                                    last_farm_activity_ts[0] = now_fs
                                m_cnt = fs_info["count"]
                                m_eng = fs_info["engine_total"]
                                en_s = fs_info["enabled_slots"]
                                label = f"[{acc_short}] " if acc_short else ""
                                fs_log = f"[FARM] {label}farm_state: {m_cnt} march(es) live ({m_eng:,}x{PREFERRED_ENGINE_TROOP_ID}) | slots active={en_s}"
                    if fs_log:
                        log_farm(fs_log)
                    continue

                if evt_type == "farm_status":
                    rebuilt_plan = None
                    rebuilt_summary = ""
                    rebuilt_reason = ""
                    reconnect_err_code = ""
                    send_now = False
                    status_low = str(evt.get("status") or "").lower()
                    detail_low = str(evt.get("detail") or "").lower()
                    err_kind_low = str(evt.get("error_kind") or "").lower()
                    now_e = time.time()
                    should_log = status_low not in ("started", "waiting_march_home")
                    if (status_low == "search_pending") or (
                        status_low == "blocked" and (
                            "backing off" in detail_low
                            or "waiting for its march" in detail_low
                            or err_kind_low == "army_busy"
                        )
                    ):
                        key_b = (acc, evt.get("slot_index"), status_low, err_kind_low)
                        throttle_s = FARM_STATUS_REPEAT_LOG_SECONDS
                        if now_e - last_backoff_log.get(key_b, 0.0) < throttle_s:
                            should_log = False
                        else:
                            last_backoff_log[key_b] = now_e
                    sig_key = (acc, evt.get("slot_index"))
                    sig_val = (
                        status_low,
                        evt.get("resource"),
                        evt.get("level"),
                        evt.get("hero1_id"),
                        evt.get("hero2_id"),
                        evt.get("troop_id"),
                        evt.get("troop_count"),
                        str(evt.get("detail") or "")[:120],
                    )
                    prev_sig, prev_ts = last_status_sig.get(sig_key, (None, 0.0))
                    is_dup_status = (sig_val == prev_sig) and ((now_e - prev_ts) < FARM_STATUS_REPEAT_LOG_SECONDS)
                    if should_log and is_dup_status:
                        should_log = False
                    elif should_log:
                        last_status_sig[sig_key] = (sig_val, now_e)

                    with f_state_lock:
                        if acc:
                            farm_last_seen[acc] = now_e
                            if _farm_evt_has_progress(evt):
                                last_progress[acc] = now_e
                            if status_low in ("human_wait", "searching", "search_pending", "sent", "pending_confirm", "dispatched"):
                                last_slot_dispatch_ts[acc] = now_e
                            if status_low in (
                                "human_wait", "searching", "search_pending", "sent", "pending_confirm",
                                "dispatched", "home", "returning", "returned", "completed", "collected",
                                "waiting_march_home", "blocked", "error", "failed", "rejected",
                            ):
                                last_farm_activity_ts[0] = now_e
                            if (last_plans.get(acc) or {}).get("_is_final"):
                                has_final_plan.add(acc)
                                _recompute_settled_flag(farm_set, farm_connected, has_final_plan, all_farms_settled_flag)

                            s_idx = _parse_int(evt.get("slot_index"), -1)
                            ret_set = _prune_returning_slots(returning_slots, acc, now_e)
                            hw_set = _prune_human_wait_slots(human_wait_slots, acc, now_e)
                            if s_idx >= 0:
                                _maybe_release_dispatch_turn(dispatch_turn, acc, s_idx, status_low, now_e)
                                if status_low in (
                                    "active", "gathering", "marching", "sent",
                                    "pending_confirm", "dispatched", "returned",
                                    "completed", "home", "stopped", "idle",
                                ):
                                    waiting_formation_since.pop((acc, s_idx), None)
                                if status_low in ("active", "gathering", "marching", "sent", "pending_confirm", "dispatched"):
                                    army_busy_state.pop(acc, None)
                                    army_busy_slots.get(acc, set()).discard(s_idx)
                                    human_wait_slots.get(acc, {}).pop(s_idx, None)
                                    hw_set.discard(s_idx)
                                    slot_error_counts.pop((acc, s_idx), None)
                                    active_slots.setdefault(acc, set()).add(s_idx)
                                    returning_slots.get(acc, {}).pop(s_idx, None)
                                    ret_set.discard(s_idx)
                                    if not last_plans.get(acc):
                                        pre_existing_slots.setdefault(acc, set()).add(s_idx)
                                    eh1 = _parse_int(evt.get("hero1_id"))
                                    eh2 = _parse_int(evt.get("hero2_id"))
                                    if eh1 > 0 or eh2 > 0:
                                        slot_heroes.setdefault(acc, {})[s_idx] = (eh1, eh2)
                                    ev_tc = _parse_int(evt.get("troop_count"))
                                    if ev_tc > 0:
                                        slot_troops.setdefault(acc, {})[s_idx] = ev_tc
                                    ev_res = evt.get("resource")
                                    if ev_res is not None:
                                        slot_resources.setdefault(acc, {})[s_idx] = _parse_int(ev_res)
                                    if status_low in ("active", "gathering", "sent", "pending_confirm"):
                                        slot_reject_state.get(acc, {}).pop(s_idx, None)
                                        account_reject_state.pop(acc, None)
                                        hero_busy_streak.pop((acc, s_idx), None)
                                        _unban_rejected_lead(rejected_lead_by_acc, acc, eh1)
                                        _clear_slot_pause(slot_paused_until, acc, s_idx)
                                        gp_h1, gp_h2 = eh1, eh2
                                        if gp_h1 <= 0 or gp_h2 <= 0:
                                            sh_pair = slot_heroes.get(acc, {}).get(s_idx) or (0, 0)
                                            if gp_h1 <= 0:
                                                gp_h1 = _parse_int(sh_pair[0])
                                            if gp_h2 <= 0:
                                                gp_h2 = _parse_int(sh_pair[1])
                                        if gp_h1 > 0 and gp_h2 > 0:
                                            confirmed_tc = ev_tc if (eh1 > 0 and eh2 > 0 and ev_tc > 0) else 0
                                            _record_good_pair(acc, gp_h1, gp_h2, now_e, troop_count=confirmed_tc)
                                            _exit_safe_mode(acc, f"confirmed {status_low} on S{s_idx + 1}")
                                elif status_low == "human_wait":
                                    active_slots.setdefault(acc, set()).discard(s_idx)
                                    human_wait_slots.setdefault(acc, {})[s_idx] = now_e + FARM_HUMAN_WAIT_LOCK_SECONDS
                                    hw_set.add(s_idx)
                                    eh1 = _parse_int(evt.get("hero1_id"))
                                    eh2 = _parse_int(evt.get("hero2_id"))
                                    if eh1 > 0 or eh2 > 0:
                                        slot_heroes.setdefault(acc, {})[s_idx] = (eh1, eh2)
                                    ev_tc = _parse_int(evt.get("troop_count"))
                                    if ev_tc > 0:
                                        slot_troops.setdefault(acc, {})[s_idx] = ev_tc
                                    ev_res = evt.get("resource")
                                    if ev_res is not None:
                                        slot_resources.setdefault(acc, {})[s_idx] = _parse_int(ev_res)
                                elif status_low == "waiting_formation":
                                    wf_entry = waiting_formation_since.get((acc, s_idx))
                                    eh1_wf = _parse_int(evt.get("hero1_id"))
                                    eh2_wf = _parse_int(evt.get("hero2_id"))
                                    if wf_entry is None:
                                        waiting_formation_since[(acc, s_idx)] = {"since": now_e, "hero1": eh1_wf, "hero2": eh2_wf}
                                    else:
                                        if eh1_wf > 0:
                                            wf_entry["hero1"] = eh1_wf
                                        if eh2_wf > 0:
                                            wf_entry["hero2"] = eh2_wf
                                elif status_low in ("returned", "waiting_march_home"):
                                    active_slots.setdefault(acc, set()).discard(s_idx)
                                    army_busy_slots.get(acc, set()).discard(s_idx)
                                    human_wait_slots.get(acc, {}).pop(s_idx, None)
                                    hw_set.discard(s_idx)
                                    returning_slots.setdefault(acc, {})[s_idx] = now_e
                                    ret_set.add(s_idx)
                                    if not last_plans.get(acc):
                                        pre_existing_slots.setdefault(acc, set()).add(s_idx)
                                    eh1 = _parse_int(evt.get("hero1_id"))
                                    eh2 = _parse_int(evt.get("hero2_id"))
                                    if eh1 > 0 or eh2 > 0:
                                        slot_heroes.setdefault(acc, {})[s_idx] = (eh1, eh2)
                                    ev_tc = _parse_int(evt.get("troop_count"))
                                    if ev_tc > 0:
                                        slot_troops.setdefault(acc, {})[s_idx] = ev_tc
                                elif status_low in ("idle", "completed", "home", "blocked", "stopped"):
                                    active_slots.setdefault(acc, set()).discard(s_idx)
                                    if status_low != "blocked":
                                        returning_slots.get(acc, {}).pop(s_idx, None)
                                        ret_set.discard(s_idx)
                                        human_wait_slots.get(acc, {}).pop(s_idx, None)
                                        hw_set.discard(s_idx)
                                        army_busy_slots.get(acc, set()).discard(s_idx)
                                        pre_existing_slots.get(acc, set()).discard(s_idx)
                                        if status_low in ("completed", "home", "stopped"):
                                            army_busy_state.pop(acc, None)
                                            slot_error_counts.pop((acc, s_idx), None)
                                    elif err_kind_low == "army_busy":
                                        army_busy_slots.setdefault(acc, set()).add(s_idx)
                                        ab = army_busy_state.get(acc)
                                        if ab is None:
                                            army_busy_state[acc] = {"first_at": now_e, "last_at": now_e}
                                        else:
                                            ab["last_at"] = now_e

                            r = rosters.get(acc, {})
                            act_set = active_slots.get(acc, set())
                            sorted_farms = sorted(farm_set)
                            acc_idx = sorted_farms.index(acc) if acc in sorted_farms else 0
                            rej_leads = _prune_rejected_leads(rejected_lead_by_acc, acc, now_e)

                            other_ab = {idx for idx in army_busy_slots.get(acc, ()) if idx != s_idx}
                            other_hw = {idx for idx in hw_set if idx != s_idx}
                            other_locked = other_ab | other_hw
                            try:
                                if err_kind_low == "hero_busy":
                                    bh = busy_heroes.setdefault(acc, {})
                                    for k in [k for k, exp in bh.items() if exp <= now_e]:
                                        del bh[k]
                                    evt_busy_ids = []
                                    for hk in ("hero1_id", "hero2_id"):
                                        hv = _parse_int(evt.get(hk))
                                        if hv > 0:
                                            evt_busy_ids.append(hv)
                                    if not evt_busy_ids and s_idx >= 0:
                                        sh_fb = slot_heroes.get(acc, {}).get(s_idx) or (0, 0)
                                        evt_busy_ids = [hv for hv in sh_fb if _parse_int(hv) > 0]
                                    for hv in evt_busy_ids:
                                        bh[hv] = now_e + HERO_BUSY_COOLDOWN
                                    hb_key = (acc, s_idx)
                                    hb_st = hero_busy_streak.get(hb_key)
                                    if hb_st is None or (now_e - hb_st.get("last_at", 0.0)) > 600.0:
                                        hb_st = {"first_at": now_e, "last_at": now_e, "count": 0}
                                        hero_busy_streak[hb_key] = hb_st
                                    hb_st["last_at"] = now_e
                                    hb_st["count"] += 1
                                    hb_dur = now_e - hb_st["first_at"]
                                    if (
                                        hb_st["count"] >= FARM_HERO_BUSY_RECONNECT_HITS
                                        and hb_dur >= FARM_HERO_BUSY_RECONNECT_SECONDS
                                        and not act_set and not ret_set
                                        and (now_e - last_reconnect.get(acc, 0.0)) >= FARM_HERO_BUSY_RECONNECT_SECONDS
                                    ):
                                        last_reconnect[acc] = now_e
                                        reconnect_err_code = "hero_busy_stale_lock"
                                        hero_busy_streak.pop(hb_key, None)
                                    elif r.get("troops"):
                                        other_act = {idx for idx in act_set if idx != s_idx}
                                        other_ret = {idx for idx in ret_set if idx != s_idx}
                                        cur_paused_hb, _ = _prune_paused_slots(slot_paused_until, acc, now_e)
                                        built, summary = _build_locked_plan(
                                            acc, r, other_act, bh, slot_heroes, slot_resources,
                                            slot_reject_state, pre_existing_slots.get(acc),
                                            farm_cfg=load_farm_config(),
                                            rejected_lead_heroes=rej_leads,
                                            returning_set=other_ret,
                                            account_index=acc_idx,
                                            slot_troops=slot_troops,
                                            extra_locked_slots=other_locked,
                                            paused_slots=cur_paused_hb,
                                            allow_busy_fallback=False,
                                        )
                                        target_slot = next((sl for sl in (built.get("slots") or []) if sl.get("index") == s_idx), None)
                                        if (not built.get("enabled") or (target_slot and not target_slot.get("enabled", True))) and s_idx >= 0:
                                            if hb_dur >= FARM_HERO_BUSY_PAUSE_SECONDS and hb_st["count"] >= FARM_HERO_BUSY_ESCAPE_HITS:
                                                dur_hb, strikes_hb = _enter_slot_pause(
                                                    slot_paused_until, acc, s_idx, now_e, FARM_HERO_BUSY_PAUSE_COOLDOWN, "hero_busy_pool_wait"
                                                )
                                                cur_paused_hb.add(s_idx)
                                                built, summary = _build_locked_plan(
                                                    acc, r, other_act, bh, slot_heroes, slot_resources,
                                                    slot_reject_state, pre_existing_slots.get(acc),
                                                    farm_cfg=load_farm_config(),
                                                    rejected_lead_heroes=rej_leads,
                                                    returning_set=other_ret,
                                                    account_index=acc_idx,
                                                    slot_troops=slot_troops,
                                                    extra_locked_slots=other_locked,
                                                    paused_slots=cur_paused_hb,
                                                    allow_busy_fallback=True,
                                                )
                                                new_json = json.dumps(built, sort_keys=True)
                                                if new_json != (last_plans.get(acc) or {}).get("_json"):
                                                    last_plans[acc] = {"_json": new_json, "_is_final": True, **built}
                                                    has_final_plan.add(acc)
                                                    slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in built["slots"]}
                                                    slot_resources[acc] = {s["index"]: s["resource"] for s in built["slots"]}
                                                    slot_troops[acc] = {s["index"]: s["troop_count"] for s in built["slots"] if s.get("enabled", True)}
                                                    last_progress[acc] = now_e
                                                    rebuilt_plan = built
                                                    rebuilt_summary = summary
                                                    rebuilt_reason = f"Slot {s_idx + 1} hero_busy pause {int(dur_hb)}s (all heroes busy, strike {strikes_hb})"
                                        elif built.get("enabled"):
                                            new_json = json.dumps(built, sort_keys=True)
                                            old_json = (last_plans.get(acc) or {}).get("_json")
                                            if new_json != old_json:
                                                last_plans[acc] = {"_json": new_json, "_is_final": True, **built}
                                                has_final_plan.add(acc)
                                                slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in built["slots"]}
                                                slot_resources[acc] = {s["index"]: s["resource"] for s in built["slots"]}
                                                slot_troops[acc] = {s["index"]: s["troop_count"] for s in built["slots"] if s.get("enabled", True)}
                                                last_progress[acc] = now_e
                                                rebuilt_plan = built
                                                rebuilt_summary = summary
                                                rebuilt_reason = f"Swapping busy heroes {sorted(k for k, exp in bh.items() if exp > now_e)}"
                                elif status_low == "waiting_formation" and s_idx >= 0 and r.get("troops"):
                                    wf_entry = waiting_formation_since.get((acc, s_idx))
                                    if wf_entry and (now_e - wf_entry.get("since", now_e)) >= FARM_WAITING_FORMATION_TIMEOUT_SECONDS:
                                        wf_built, wf_summary, wf_reason = _recover_waiting_formation_slot(
                                            acc, s_idx, wf_entry, r, act_set, ret_set,
                                            army_busy_slots.get(acc, set()), hw_set,
                                            busy_heroes.get(acc), slot_heroes, slot_resources,
                                            slot_reject_state, pre_existing_slots.get(acc),
                                            load_farm_config(), rejected_lead_by_acc, acc_idx,
                                            slot_troops=slot_troops, last_plans=last_plans,
                                            has_final_plan=has_final_plan, last_progress=last_progress,
                                            now_e=now_e, waiting_formation_since=waiting_formation_since,
                                            slot_paused_until=slot_paused_until,
                                        )
                                        if wf_built:
                                            rebuilt_plan = wf_built
                                            rebuilt_summary = wf_summary
                                            rebuilt_reason = wf_reason
                                        elif wf_reason:
                                            log_farm(f"[FARM] [{acc_short}] {wf_reason}")
                                elif "5607" in detail_low and s_idx >= 0 and r.get("troops"):
                                    _record_5607_hit(acc, now_e)
                                    eh1 = _parse_int(evt.get("hero1_id"))
                                    eh2 = _parse_int(evt.get("hero2_id"))
                                    planned_pair = slot_heroes.get(acc, {}).get(s_idx)
                                    if planned_pair is None or planned_pair == (eh1, eh2):
                                        built, summary, adj_desc = _apply_5607_step(
                                            acc, s_idx, eh1, eh2, r, act_set, ret_set,
                                            busy_heroes.get(acc), slot_heroes, slot_resources,
                                            slot_reject_state, pre_existing_slots.get(acc),
                                            load_farm_config(), rejected_lead_by_acc, acc_idx, now_e,
                                            slot_troops=slot_troops, extra_locked_slots=other_locked,
                                            slot_paused_until=slot_paused_until,
                                        )
                                        if built is not None and (built.get("enabled") or (acc, s_idx) in slot_paused_until):
                                            new_json = json.dumps(built, sort_keys=True)
                                            old_json = (last_plans.get(acc) or {}).get("_json")
                                            if new_json != old_json:
                                                last_plans[acc] = {"_json": new_json, "_is_final": True, **built}
                                                has_final_plan.add(acc)
                                                slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in built["slots"]}
                                                slot_resources[acc] = {s["index"]: s["resource"] for s in built["slots"]}
                                                slot_troops[acc] = {s["index"]: s["troop_count"] for s in built["slots"] if s.get("enabled", True)}
                                                last_progress[acc] = now_e
                                                rebuilt_plan = built
                                                rebuilt_summary = summary
                                                rebuilt_reason = f"Slot {s_idx + 1} 5607 ({adj_desc})"
                                        elif adj_desc:
                                            log_farm(f"[FARM] [{acc_short}] Slot {s_idx + 1} 5607 {adj_desc}")
                                elif ("5016" in detail_low or "5042" in detail_low) and s_idx >= 0:
                                    hit_code = "5042" if "5042" in detail_low else "5016"
                                    ec = slot_error_counts.setdefault((acc, s_idx), {"code": hit_code, "count": 0, "swaps": 0, "first_at": now_e, "last_replan": 0.0})
                                    if ec["code"] != hit_code:
                                        ec["code"] = hit_code
                                        ec["count"] = 0
                                        ec["swaps"] = 0
                                        ec["first_at"] = now_e
                                    ec["count"] += 1
                                    err_c = ec["code"]
                                    eh1 = _parse_int(evt.get("hero1_id"))
                                    eh2 = _parse_int(evt.get("hero2_id"))
                                    if eh1 > 0 and eh2 > 0 and ec["count"] >= 2:
                                        _record_bad_pair(acc, eh1, eh2, now_e)
                                    if ec["count"] >= 5 and not act_set and not ret_set and (now_e - last_reconnect.get(acc, 0.0)) >= FARM_REJECT_RECONNECT_MIN_SECONDS:
                                        last_reconnect[acc] = now_e
                                        reconnect_err_code = err_c
                                    elif ec["count"] >= 2 and r.get("troops") and (now_e - ec["last_replan"]) >= FARM_REJECT_REPLAN_COOLDOWN:
                                        ec["last_replan"] = now_e
                                        cur_res = _parse_int(evt.get("resource"), -1)
                                        other_act = {idx for idx in act_set if idx != s_idx}
                                        other_ret = {idx for idx in ret_set if idx != s_idx}
                                        swaps_done = int(ec.get("swaps", 0))
                                        paused_for_cap = False
                                        if swaps_done >= FARM_5042_MAX_SWAPS:
                                            paused_for_cap = True
                                        else:
                                            reason_str = _advance_slot_on_reject(
                                                acc, s_idx, cur_res, eh1, eh2, other_act | other_ret | other_locked,
                                                slot_resources, slot_reject_state, now_e,
                                            )
                                            if reason_str:
                                                built, summary = _build_locked_plan(
                                                    acc, r, other_act, busy_heroes.get(acc), slot_heroes, slot_resources,
                                                    slot_reject_state, pre_existing_slots.get(acc),
                                                    farm_cfg=load_farm_config(),
                                                    rejected_lead_heroes=rej_leads,
                                                    returning_set=other_ret,
                                                    account_index=acc_idx,
                                                    slot_troops=slot_troops,
                                                    extra_locked_slots=other_locked,
                                                    paused_slots=_prune_paused_slots(slot_paused_until, acc, now_e)[0],
                                                )
                                                new_slot_obj = next((sl for sl in (built.get("slots") or []) if sl.get("index") == s_idx), None)
                                                new_json = json.dumps(built, sort_keys=True)
                                                if (
                                                    built["enabled"]
                                                    and new_slot_obj and new_slot_obj.get("enabled", True)
                                                    and (new_slot_obj.get("hero1"), new_slot_obj.get("hero2")) != (eh1, eh2)
                                                    and new_json != (last_plans.get(acc) or {}).get("_json")
                                                ):
                                                    ec["swaps"] = swaps_done + 1
                                                    last_plans[acc] = {"_json": new_json, "_is_final": True, **built}
                                                    has_final_plan.add(acc)
                                                    slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in built["slots"]}
                                                    slot_resources[acc] = {s["index"]: s["resource"] for s in built["slots"]}
                                                    slot_troops[acc] = {s["index"]: s["troop_count"] for s in built["slots"] if s.get("enabled", True)}
                                                    last_progress[acc] = now_e
                                                    rebuilt_plan = built
                                                    rebuilt_summary = summary
                                                    rebuilt_reason = f"Slot {s_idx + 1} error {err_c} recovery ({reason_str}, swap {ec['swaps']}/{FARM_5042_MAX_SWAPS})"
                                                else:
                                                    paused_for_cap = True
                                        if paused_for_cap:
                                            ec["count"] = 0
                                            ec["swaps"] = 0
                                            acct_ss = slot_reject_state.get(acc, {})
                                            if s_idx in acct_ss:
                                                acct_ss[s_idx].get("excl_heroes", set()).clear()
                                                acct_ss[s_idx].get("excl_h2", set()).clear()
                                            dur, strikes = _enter_slot_pause(slot_paused_until, acc, s_idx, now_e, FARM_GENERIC_ERR_PAUSE_SECONDS, f"error_{err_c}")
                                            paused_now, _ = _prune_paused_slots(slot_paused_until, acc, now_e)
                                            paused_now.add(s_idx)
                                            built, summary = _build_locked_plan(
                                                acc, r, other_act, busy_heroes.get(acc), slot_heroes, slot_resources,
                                                slot_reject_state, pre_existing_slots.get(acc),
                                                farm_cfg=load_farm_config(),
                                                rejected_lead_heroes=rej_leads,
                                                returning_set=other_ret,
                                                account_index=acc_idx,
                                                slot_troops=slot_troops,
                                                extra_locked_slots=other_locked,
                                                paused_slots=paused_now,
                                            )
                                            new_json = json.dumps(built, sort_keys=True)
                                            if new_json != (last_plans.get(acc) or {}).get("_json"):
                                                last_plans[acc] = {"_json": new_json, "_is_final": True, **built}
                                                has_final_plan.add(acc)
                                                slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in built["slots"]}
                                                slot_resources[acc] = {s["index"]: s["resource"] for s in built["slots"]}
                                                slot_troops[acc] = {s["index"]: s["troop_count"] for s in built["slots"] if s.get("enabled", True)}
                                                last_progress[acc] = now_e
                                                rebuilt_plan = built
                                                rebuilt_summary = summary
                                                rebuilt_reason = f"Slot {s_idx + 1} error {err_c} pause {int(dur)}s (swap cap reached, strike {strikes})"
                                elif "5602" in detail_low and s_idx >= 0:
                                    _record_5602_hit(acc, now_e)
                                    ec = slot_error_counts.setdefault((acc, s_idx), {"code": "5602", "count": 0, "swaps": 0, "first_at": now_e, "last_replan": 0.0})
                                    if ec["code"] != "5602":
                                        ec["code"] = "5602"
                                        ec["count"] = 0
                                        ec["swaps"] = 0
                                        ec["first_at"] = now_e
                                    ec["count"] += 1
                                    eh1 = _parse_int(evt.get("hero1_id"))
                                    eh2 = _parse_int(evt.get("hero2_id"))
                                    if eh1 > 0 and eh2 > 0 and ec["count"] >= 2:
                                        _record_bad_pair(acc, eh1, eh2, now_e)
                                    if ec["count"] >= 2 and r.get("troops") and (now_e - ec["last_replan"]) >= FARM_REJECT_REPLAN_COOLDOWN:
                                        ec["last_replan"] = now_e
                                        cur_res = _parse_int(evt.get("resource"), -1)
                                        other_act = {idx for idx in act_set if idx != s_idx}
                                        other_ret = {idx for idx in ret_set if idx != s_idx}
                                        swaps_done = int(ec.get("swaps", 0))
                                        paused_for_5602 = False
                                        if swaps_done >= FARM_5602_MAX_SWAPS:
                                            paused_for_5602 = True
                                        else:
                                            reason_str = _advance_slot_on_reject(
                                                acc, s_idx, cur_res, eh1, eh2, other_act | other_ret | other_locked,
                                                slot_resources, slot_reject_state, now_e,
                                            )
                                            if reason_str:
                                                built, summary = _build_locked_plan(
                                                    acc, r, other_act, busy_heroes.get(acc), slot_heroes, slot_resources,
                                                    slot_reject_state, pre_existing_slots.get(acc),
                                                    farm_cfg=load_farm_config(),
                                                    rejected_lead_heroes=rej_leads,
                                                    returning_set=other_ret,
                                                    account_index=acc_idx,
                                                    slot_troops=slot_troops,
                                                    extra_locked_slots=other_locked,
                                                    paused_slots=_prune_paused_slots(slot_paused_until, acc, now_e)[0],
                                                )
                                                new_slot_obj = next((sl for sl in (built.get("slots") or []) if sl.get("index") == s_idx), None)
                                                new_json = json.dumps(built, sort_keys=True)
                                                if (
                                                    built["enabled"]
                                                    and new_slot_obj and new_slot_obj.get("enabled", True)
                                                    and (new_slot_obj.get("hero1"), new_slot_obj.get("hero2")) != (eh1, eh2)
                                                    and new_json != (last_plans.get(acc) or {}).get("_json")
                                                ):
                                                    ec["swaps"] = swaps_done + 1
                                                    last_plans[acc] = {"_json": new_json, "_is_final": True, **built}
                                                    has_final_plan.add(acc)
                                                    slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in built["slots"]}
                                                    slot_resources[acc] = {s["index"]: s["resource"] for s in built["slots"]}
                                                    slot_troops[acc] = {s["index"]: s["troop_count"] for s in built["slots"] if s.get("enabled", True)}
                                                    last_progress[acc] = now_e
                                                    rebuilt_plan = built
                                                    rebuilt_summary = summary
                                                    rebuilt_reason = f"Slot {s_idx + 1} error 5602 recovery ({reason_str}, swap {ec['swaps']}/{FARM_5602_MAX_SWAPS})"
                                                else:
                                                    paused_for_5602 = True
                                        if paused_for_5602:
                                            ec["count"] = 0
                                            ec["swaps"] = 0
                                            acct_ss = slot_reject_state.get(acc, {})
                                            if s_idx in acct_ss:
                                                acct_ss[s_idx].get("excl_heroes", set()).clear()
                                                acct_ss[s_idx].get("excl_h2", set()).clear()
                                            dur, strikes = _enter_slot_pause(slot_paused_until, acc, s_idx, now_e, FARM_5602_PAUSE_SECONDS, "error_5602")
                                            paused_now, _ = _prune_paused_slots(slot_paused_until, acc, now_e)
                                            paused_now.add(s_idx)
                                            built, summary = _build_locked_plan(
                                                acc, r, other_act, busy_heroes.get(acc), slot_heroes, slot_resources,
                                                slot_reject_state, pre_existing_slots.get(acc),
                                                farm_cfg=load_farm_config(),
                                                rejected_lead_heroes=rej_leads,
                                                returning_set=other_ret,
                                                account_index=acc_idx,
                                                slot_troops=slot_troops,
                                                extra_locked_slots=other_locked,
                                                paused_slots=paused_now,
                                            )
                                            new_json = json.dumps(built, sort_keys=True)
                                            if new_json != (last_plans.get(acc) or {}).get("_json"):
                                                last_plans[acc] = {"_json": new_json, "_is_final": True, **built}
                                                has_final_plan.add(acc)
                                                slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in built["slots"]}
                                                slot_resources[acc] = {s["index"]: s["resource"] for s in built["slots"]}
                                                slot_troops[acc] = {s["index"]: s["troop_count"] for s in built["slots"] if s.get("enabled", True)}
                                                last_progress[acc] = now_e
                                                rebuilt_plan = built
                                                rebuilt_summary = summary
                                                rebuilt_reason = f"Slot {s_idx + 1} error 5602 pause {int(dur)}s (strike {strikes})"
                                elif "did not answer the gathering request" in detail_low and s_idx >= 0:
                                    ec = slot_error_counts.setdefault((acc, s_idx), {"code": "timeout", "count": 0, "first_at": now_e, "last_replan": 0.0})
                                    if ec["code"] != "timeout":
                                        ec["code"] = "timeout"
                                        ec["count"] = 0
                                        ec["first_at"] = now_e
                                    ec["count"] += 1
                                    if ec["count"] >= 4 and not act_set and not ret_set and (now_e - last_reconnect.get(acc, 0.0)) >= FARM_REJECT_RECONNECT_MIN_SECONDS:
                                        last_reconnect[acc] = now_e
                                        reconnect_err_code = "gather_timeout"
                                    elif ec["count"] >= FARM_GENERIC_ERR_PAUSE_THRESHOLD and r.get("troops"):
                                        ec["count"] = 0
                                        dur, strikes = _enter_slot_pause(slot_paused_until, acc, s_idx, now_e, FARM_GENERIC_ERR_PAUSE_SECONDS, "gather_timeout")
                                        paused_now, _ = _prune_paused_slots(slot_paused_until, acc, now_e)
                                        paused_now.add(s_idx)
                                        other_act = {idx for idx in act_set if idx != s_idx}
                                        other_ret = {idx for idx in ret_set if idx != s_idx}
                                        built, summary = _build_locked_plan(
                                            acc, r, other_act, busy_heroes.get(acc), slot_heroes, slot_resources,
                                            slot_reject_state, pre_existing_slots.get(acc),
                                            farm_cfg=load_farm_config(),
                                            rejected_lead_heroes=rej_leads,
                                            returning_set=other_ret,
                                            account_index=acc_idx,
                                            slot_troops=slot_troops,
                                            extra_locked_slots=other_locked,
                                            paused_slots=paused_now,
                                        )
                                        new_json = json.dumps(built, sort_keys=True)
                                        if new_json != (last_plans.get(acc) or {}).get("_json"):
                                            last_plans[acc] = {"_json": new_json, "_is_final": True, **built}
                                            has_final_plan.add(acc)
                                            slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in built["slots"]}
                                            slot_resources[acc] = {s["index"]: s["resource"] for s in built["slots"]}
                                            slot_troops[acc] = {s["index"]: s["troop_count"] for s in built["slots"] if s.get("enabled", True)}
                                            last_progress[acc] = now_e
                                            rebuilt_plan = built
                                            rebuilt_summary = summary
                                            rebuilt_reason = f"Slot {s_idx + 1} gather_timeout pause {int(dur)}s (strike {strikes})"
                                elif err_kind_low == "army_busy" and s_idx >= 0 and r.get("troops"):
                                    ec = slot_error_counts.setdefault((acc, s_idx), {"code": "army_busy", "count": 0, "first_at": now_e, "last_replan": 0.0})
                                    if ec["code"] != "army_busy":
                                        ec["code"] = "army_busy"
                                        ec["count"] = 0
                                        ec["first_at"] = now_e
                                    ec["count"] += 1
                                    if (
                                        ec["count"] >= FARM_SLOT_ARMY_BUSY_ROTATE_HITS
                                        and (now_e - ec["first_at"]) >= FARM_SLOT_ARMY_BUSY_ROTATE_SECONDS
                                        and (now_e - ec["last_replan"]) >= 120.0
                                    ):
                                        ec["last_replan"] = now_e
                                        ec["count"] = 0
                                        eh1 = _parse_int(evt.get("hero1_id"))
                                        eh2 = _parse_int(evt.get("hero2_id"))
                                        other_act = {idx for idx in act_set if idx != s_idx}
                                        other_ret = {idx for idx in ret_set if idx != s_idx}
                                        # v4: Never blindly throw a proven-good pair into unproven 5607 heroes!
                                        good_now, _ = _get_pair_hints(acc, now_e, hero_meta=_roster_hero_meta(r))
                                        is_proven = (eh1, eh2) in set(good_now)
                                        other_used = set()
                                        for oidx in (other_act | other_ret | other_locked):
                                            oh = slot_heroes.get(acc, {}).get(oidx)
                                            if oh:
                                                other_used.update(h for h in oh if h > 0)
                                        alt_good_free = any(
                                            (g1, g2) != (eh1, eh2) and g1 not in other_used and g2 not in other_used
                                            for g1, g2 in good_now
                                        )
                                        if is_proven and not alt_good_free:
                                            dur, strikes = _enter_slot_pause(slot_paused_until, acc, s_idx, now_e, FARM_ARMY_BUSY_PAUSE_SECONDS, "army_busy_hold")
                                            paused_now, _ = _prune_paused_slots(slot_paused_until, acc, now_e)
                                            paused_now.add(s_idx)
                                            built, summary = _build_locked_plan(
                                                acc, r, other_act, busy_heroes.get(acc), slot_heroes, slot_resources,
                                                slot_reject_state, pre_existing_slots.get(acc),
                                                farm_cfg=load_farm_config(),
                                                rejected_lead_heroes=rej_leads,
                                                returning_set=other_ret,
                                                account_index=acc_idx,
                                                slot_troops=slot_troops,
                                                extra_locked_slots=other_locked,
                                                paused_slots=paused_now,
                                            )
                                            new_json = json.dumps(built, sort_keys=True)
                                            if new_json != (last_plans.get(acc) or {}).get("_json"):
                                                last_plans[acc] = {"_json": new_json, "_is_final": True, **built}
                                                has_final_plan.add(acc)
                                                slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in built["slots"]}
                                                slot_resources[acc] = {s["index"]: s["resource"] for s in built["slots"]}
                                                slot_troops[acc] = {s["index"]: s["troop_count"] for s in built["slots"] if s.get("enabled", True)}
                                                last_progress[acc] = now_e
                                                rebuilt_plan = built
                                                rebuilt_summary = summary
                                                rebuilt_reason = f"Slot {s_idx + 1} army_busy pause {int(dur)}s (keeping proven pair ({eh1},{eh2}))"
                                        else:
                                            reason_str = _advance_slot_on_reject(
                                                acc, s_idx, _parse_int(evt.get("resource"), -1), eh1, eh2,
                                                other_act | other_ret | other_locked, slot_resources, slot_reject_state, now_e,
                                            )
                                            if reason_str:
                                                bh = busy_heroes.setdefault(acc, {})
                                                for k in [k for k, exp in bh.items() if exp <= now_e]:
                                                    del bh[k]
                                                for hv in (eh1, eh2):
                                                    if hv > 0:
                                                        bh[hv] = now_e + HERO_BUSY_COOLDOWN
                                                paused_now, _ = _prune_paused_slots(slot_paused_until, acc, now_e)
                                                built, summary = _build_locked_plan(
                                                    acc, r, other_act, bh, slot_heroes, slot_resources,
                                                    slot_reject_state, pre_existing_slots.get(acc),
                                                    farm_cfg=load_farm_config(),
                                                    rejected_lead_heroes=rej_leads,
                                                    returning_set=other_ret,
                                                    account_index=acc_idx,
                                                    slot_troops=slot_troops,
                                                    extra_locked_slots=other_locked,
                                                    paused_slots=paused_now,
                                                )
                                                if built["enabled"]:
                                                    new_json = json.dumps(built, sort_keys=True)
                                                    if new_json != (last_plans.get(acc) or {}).get("_json"):
                                                        last_plans[acc] = {"_json": new_json, "_is_final": True, **built}
                                                        has_final_plan.add(acc)
                                                        slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in built["slots"]}
                                                        slot_resources[acc] = {s["index"]: s["resource"] for s in built["slots"]}
                                                        slot_troops[acc] = {s["index"]: s["troop_count"] for s in built["slots"] if s.get("enabled", True)}
                                                        last_progress[acc] = now_e
                                                        rebuilt_plan = built
                                                        rebuilt_summary = summary
                                                        rebuilt_reason = f"Slot {s_idx + 1} persistent army_busy recovery ({reason_str})"

                            except Exception as _rec_exc:
                                _record_supervisor_exception('farm_status_recovery', _rec_exc, acc=acc, now=now_e)
                                if r.get('troops'):
                                    try:
                                        _sb, _ss = _build_safe_fallback_plan(
                                            acc, r, act_set, busy_heroes.get(acc), slot_heroes, slot_resources,
                                            pre_existing_slots.get(acc), farm_cfg=load_farm_config(),
                                            returning_set=ret_set, account_index=acc_idx,
                                            slot_troops=slot_troops, extra_locked_slots=other_locked,
                                        )
                                        _snj = json.dumps(_sb, sort_keys=True)
                                        if _snj != (last_plans.get(acc) or {}).get('_json'):
                                            last_plans[acc] = {'_json': _snj, '_is_final': True, **_sb}
                                            slot_heroes[acc] = {s['index']: (s['hero1'], s['hero2']) for s in _sb['slots']}
                                            slot_resources[acc] = {s['index']: s['resource'] for s in _sb['slots']}
                                            rebuilt_plan = _sb
                                            rebuilt_summary = _ss
                                            rebuilt_reason = 'Safe Mode fallback after exception'
                                    except Exception:
                                        pass
                            if rebuilt_plan:
                                cur_turn_acc = dispatch_turn.get("acc")
                                cd_until = dispatch_turn.get("cooldown_until", 0.0)
                                if cur_turn_acc is None and now_e >= cd_until:
                                    _start_dispatch_turn(dispatch_turn, acc, rebuilt_plan, now_e, prev_plan=last_sent_plans.get(acc))
                                    last_sent_plans[acc] = rebuilt_plan
                                    send_now = True
                                else:
                                    pending_plans[acc] = (rebuilt_plan, rebuilt_summary, rebuilt_reason)
                                    rebuilt_plan = None

                    if should_log:
                        label = f"[{acc_short}] " if acc_short else ""
                        slot_num = _parse_int(evt.get("slot_index"), -1)
                        slot_lbl = f"S{slot_num + 1}" if slot_num >= 0 else "acct"
                        rname = _RES_NAMES.get(_parse_int(evt.get("resource")), str(evt.get("resource")))
                        detail_short = str(evt.get("detail") or "")[:140]
                        compact = (
                            f"[FARM] {label}{slot_lbl} {status_low} "
                            f"{rname} L{evt.get('level')} {evt.get('troop_count')}x{evt.get('troop_id')} "
                            f"H({evt.get('hero1_id')},{evt.get('hero2_id')}) {detail_short}"
                        ).strip()
                        console_out = "" if status_low == "search_pending" else compact
                        log_farm(f"[FARM] {label}{evt_type}: {json.dumps(evt)}", console_msg=console_out)

                    if reconnect_err_code and acc:
                        log_farm(f"[FARM] [{acc_short}] Persistent error {reconnect_err_code} with no active marches; cycling account once...")
                        schedule_reconnect(acc, f_reconnect_q, farm_connected, farm_in_flight, farm_connect_started, farm_failures, farm_last_retry, f_state_lock)
                    elif rebuilt_plan and send_now:
                        log_farm(f"[FARM] [{acc_short}] {rebuilt_reason} -> {rebuilt_summary}", console_msg=f"[FARM] [{acc_short}] {rebuilt_reason}")
                        _send_validated_farm_plan(
                            proc, f_send_lock, acc, acc_short, rebuilt_plan,
                            allow_all_disabled=True, last_send_meta=last_send_meta,
                            force=("pause" in rebuilt_reason.lower() or "safe mode" in rebuilt_reason.lower()),
                            now=now_e,
                        )
                    continue

                if evt_type == "error" and acc and any(
                    tok in evt_msg_low for tok in ("auto farm slot", "valid resource", "invalid formation", "farm_plan")
                ):
                    now_err = time.time()
                    log_farm(f"[FARM] [{acc_short}] error: {json.dumps(evt)[:300]}")
                    hits = _record_cli_plan_error(acc, evt_msg, now=now_err)
                    if (now_err - last_cli_err_recovery.get(acc, 0.0)) >= FARM_CLI_ERR_RETRY_COOLDOWN:
                        last_cli_err_recovery[acc] = now_err
                        with f_state_lock:
                            r_err = rosters.get(acc, {})
                            sorted_farms = sorted(farm_set)
                            acc_idx_err = sorted_farms.index(acc) if acc in sorted_farms else 0
                            fb_plan, fb_sum = _build_safe_fallback_plan(
                                acc, r_err, active_slots.get(acc, set()), busy_heroes.get(acc),
                                slot_heroes, slot_resources, pre_existing_slots.get(acc),
                                farm_cfg=load_farm_config(),
                                returning_set=_prune_returning_slots(returning_slots, acc, now_err),
                                account_index=acc_idx_err,
                                slot_troops=slot_troops,
                                extra_locked_slots=army_busy_slots.get(acc, set()) | _prune_human_wait_slots(human_wait_slots, acc, now_err),
                            )
                            last_plans[acc] = {"_json": json.dumps(fb_plan, sort_keys=True), "_is_fallback": True, "_is_final": False, **fb_plan}
                            slot_heroes[acc] = {s["index"]: (s["hero1"], s["hero2"]) for s in fb_plan["slots"]}
                            slot_resources[acc] = {s["index"]: s["resource"] for s in fb_plan["slots"]}
                            last_progress[acc] = now_err
                        log_farm(f"[FARM] [{acc_short}] Auto-recovering from CLI plan error (hit #{hits}) -> {fb_sum}")
                        _send_validated_farm_plan(
                            proc, f_send_lock, acc, acc_short, fb_plan,
                            allow_all_disabled=False, last_send_meta=last_send_meta, force=True, now=now_err,
                        )
                    continue

                if evt_type == "auto_train_state" and acc:
                    log_farm(f"[FARM] [{acc_short}] train ({evt.get('status')}): {evt.get('message')}")
                    continue

                if evt_type in ("gift_collect_result", "alliance_tech_result") and acc:
                    now_sec = time.time()
                    with f_state_lock:
                        farm_last_seen[acc] = now_sec
                        expected_key = "gift" if evt_type == "gift_collect_result" else "tech"
                        if secondary_state.get("active") == expected_key:
                            secondary_state["results"].add(acc)
                    log_farm(f"[FARM] [{acc_short}] {evt_type}: {evt.get('message') or evt.get('name') or evt_type}")
                    continue

                if evt_type == "showdown_state":
                    st = str(evt.get("state", "") or "")
                    ev = bool(evt.get("event_active", False))
                    ac = _parse_int(evt.get("event_active_accounts"), 0)
                    acted = _parse_int(evt.get("acted_accounts"), 0)
                    acts = _parse_int(evt.get("total_actions"), 0)
                    skip = _parse_int(evt.get("skipped_accounts"), 0)
                    fail = _parse_int(evt.get("failed_accounts"), 0)
                    rem_tot = _parse_int(evt.get("remaining_silver_total"), 0)
                    rem_acc = _parse_int(evt.get("remaining_silver_accounts"), 0)
                    if st == "completed":
                        summ = f"live={ac} acted={acted} actions={acts} rem={rem_tot}({rem_acc}a) skip={skip} fail={fail}"
                        _set_secondary_live_status(showdown_last=summ)
                        with _sd_drain_lock:
                            _sd_last_completed["ts"] = time.time()
                            _sd_last_completed["event_active"] = ev
                            _sd_last_completed["live"] = ac
                            _sd_last_completed["remaining_silver_total"] = rem_tot
                            _sd_last_completed["remaining_silver_accounts"] = rem_acc
                        with f_state_lock:
                            if secondary_state.get("active") == "showdown":
                                secondary_state["done"] = True
                        log_farm(f"[FARM] [SHOWDOWN] Pass complete: acted={acted} actions={acts} rem={rem_tot}({rem_acc}a) skip={skip} fail={fail} (live={ac}, event_active={ev})")
                    elif ev or acted > 0 or fail > 0:
                        log_farm(f"[FARM] [SHOWDOWN] state={st} live={ac} acted={acted} actions={acts} skip={skip} fail={fail}")
                    continue

                if evt_type == "showdown_account_state":
                    if acc:
                        with _sd_drain_lock:
                            _sd_acc_states[acc] = {
                                "silver_count": _parse_int(evt.get("silver_count"), 0),
                                "event_active": bool(evt.get("event_active", False)),
                                "cur_cell": _parse_int(evt.get("cur_cell"), 0),
                                "vine_cell": _parse_int(evt.get("vine_cell"), 0),
                                "updated_at": time.time(),
                            }
                    parts = [f"{k}={evt[k]}" for k in sorted(evt.keys()) if k not in ("type", "account") and evt[k] is not None]
                    msg_s = " ".join(parts) if parts else "empty"
                    with f_state_lock:
                        sweep_ts = secondary_state.get("started_at", 0.0) if secondary_state.get("active") == "showdown" else 0.0
                    key_s = (acc or "", "showdown_acc")
                    cur_val = (sweep_ts, msg_s)
                    if last_backoff_log.get(key_s) != cur_val:
                        last_backoff_log[key_s] = cur_val
                        label = f"[{acc_short}] " if acc_short else ""
                        log_farm(f"[FARM] {label}[SHOWDOWN_ACC] {msg_s}")
                    continue

                if evt_type == "showdown_rob":
                    label = f"[{acc_short}] " if acc_short else ""
                    log_farm(f"[FARM] {label}[ROB] {json.dumps(evt)}")
                    continue

                is_noisy = (
                    evt_type in NOISY_EVENT_TYPES
                    or evt.get("name") in ("Gs2ClguildAssistUpdateNotice", "Gs2ClguildAssistListReply")
                    or "player_id" in line or (evt_type == "log" and any(p in evt_msg_low for p in NOISY_LOG_PHRASES))
                )
                if acc and evt_type == "log" and "march collect report:" in evt_msg_low:
                    now_mc = time.time()
                    with f_state_lock:
                        last_progress[acc] = now_mc
                        last_farm_activity_ts[0] = now_mc
                if not is_noisy and evt_type == "log" and "army_busy=" in evt_msg_low:
                    now_l = time.time()
                    key_l = (acc, "army_busy_warn")
                    if now_l - last_backoff_log.get(key_l, 0.0) < FARM_STATUS_REPEAT_LOG_SECONDS:
                        is_noisy = True
                    else:
                        last_backoff_log[key_l] = now_l
                if not is_noisy:
                    label = f"[{acc_short}] " if acc_short else ""
                    log_farm(f"[FARM] {label}{evt_type}: {json.dumps(evt)[:300]}")

        finally:
            f_stop.set()
            if handle is not None:
                handle.clear_process(proc)
            process_labels.pop(proc.pid, None)
            if proc in active_processes:
                active_processes.remove(proc)
            for pipe in (proc.stdin, proc.stdout):
                if pipe:
                    try:
                        pipe.close()
                    except Exception:
                        pass
            exit_code = proc.wait()
        if _should_stop(stop_flag):
            break
        if not sent_wave:
            log_farm(f"[FARM] Farm CLI exited with code {exit_code} before ready. Restarting in 10s...")
        elif exit_code not in (0, None):
            log_farm(f"[FARM] Farm CLI exited with code {exit_code}. Restarting in 10s...")
        stop_flag.wait(10)


def start(shared, farm_env, skip_startup_delay=False):
    """Bind shared helpers from main.py and launch the isolated farm supervisor thread."""
    global _sd_live_handle
    _bind_shared(shared)
    handle = FarmHandle()
    _sd_live_handle = handle
    if not ENABLE_AUTO_FARM:
        safe_print("[FARM] ENABLE_AUTO_FARM is False in farm_supervisor.py; farm loop disabled.")
        return handle
    t = threading.Thread(
        target=farm_cli_supervisor,
        args=(farm_env, handle, skip_startup_delay),
        name="farm_cli_supervisor",
        daemon=True,
    )
    handle.thread = t
    t.start()
    return handle
