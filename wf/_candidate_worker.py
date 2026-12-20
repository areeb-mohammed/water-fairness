"""Subprocess entry point for bounded schedule evaluation."""

import builtins
import ctypes
import json
import sys
from ctypes import wintypes
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wf.types import NetworkInfo, ZoneInfo


def _memory_limit() -> object:
    limit = 192 * 1024 * 1024
    if sys.platform != "win32":
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
        return None

    class BasicLimits(ctypes.Structure):
        _fields_ = [
            ("process_time", ctypes.c_longlong),
            ("job_time", ctypes.c_longlong),
            ("flags", wintypes.DWORD),
            ("min_working", ctypes.c_size_t),
            ("max_working", ctypes.c_size_t),
            ("active", wintypes.DWORD),
            ("affinity", ctypes.c_size_t),
            ("priority", wintypes.DWORD),
            ("scheduling", wintypes.DWORD),
        ]

    class ExtendedLimits(ctypes.Structure):
        _fields_ = [
            ("basic", BasicLimits),
            ("io", ctypes.c_ulonglong * 6),
            ("process_memory", ctypes.c_size_t),
            ("job_memory", ctypes.c_size_t),
            ("peak_process", ctypes.c_size_t),
            ("peak_job", ctypes.c_size_t),
        ]

    win = ctypes.WinDLL("kernel32", use_last_error=True)
    win.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    win.CreateJobObjectW.restype = wintypes.HANDLE
    win.GetCurrentProcess.restype = wintypes.HANDLE
    win.SetInformationJobObject.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        wintypes.DWORD,
    ]
    win.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    job = win.CreateJobObjectW(None, None)
    settings = ExtendedLimits()
    settings.basic.flags = 0x100
    settings.process_memory = limit
    if not job or not win.SetInformationJobObject(
        job, 9, ctypes.byref(settings), ctypes.sizeof(settings)
    ):
        raise OSError("Could not configure candidate memory limit")
    if not win.AssignProcessToJobObject(job, win.GetCurrentProcess()):
        raise OSError("Could not apply candidate memory limit")
    return job


def _import(name: str, *args: Any) -> object:
    if name not in {"math", "itertools", "dataclasses", "wf.types"}:
        raise ImportError("Candidate import is outside the allowlist")
    return builtins.__import__(name, *args)


def _evaluate(payload: dict[str, Any]) -> object:
    safe_names = (
        "abs",
        "all",
        "any",
        "bool",
        "dict",
        "enumerate",
        "float",
        "int",
        "len",
        "list",
        "max",
        "min",
        "range",
        "reversed",
        "round",
        "set",
        "sorted",
        "str",
        "sum",
        "tuple",
        "zip",
        "ValueError",
        "Exception",
    )
    safe_builtins = {name: getattr(builtins, name) for name in safe_names}
    safe_builtins["__import__"] = _import
    namespace: dict[str, Any] = {"__builtins__": safe_builtins, "__name__": "candidate"}
    exec(compile(payload["source"], "<candidate>", "exec"), namespace)  # noqa: S102
    bounds = namespace.get("PARAMS")
    if not isinstance(bounds, dict):
        raise TypeError("Define PARAMS as a dictionary")
    if "network" not in payload:
        return bounds
    network = payload["network"]
    network["zones"] = tuple(ZoneInfo(**zone) for zone in network["zones"])
    network["supply_window"] = tuple(network["supply_window"])
    params = payload["params"]
    if params.keys() != bounds.keys() or any(
        type(value) not in {int, float}
        or not bounds[name][0] <= value <= bounds[name][1]
        for name, value in params.items()
    ):
        raise ValueError("Parameter names and values must match PARAMS")
    return namespace["schedule"](NetworkInfo(**network), params)


if __name__ == "__main__":
    payload = json.load(sys.stdin)
    try:
        memory_handle = _memory_limit()
        print(json.dumps({"result": _evaluate(payload)}, allow_nan=False))
    except (
        TypeError,
        ValueError,
        NameError,
        KeyError,
        IndexError,
        AttributeError,
        ArithmeticError,
        RecursionError,
        MemoryError,
        ImportError,
        OSError,
    ) as error:
        print(json.dumps({"error": f"{type(error).__name__}: {error}"}))
