"""Low-cost process and cgroup memory snapshots for runtime logs."""
import json
import logging
import os
from pathlib import Path

logger = logging.getLogger("lumina.memory")


def _read_bytes(path):
    try:
        return int(Path(path).read_text(encoding="ascii").strip())
    except (OSError, ValueError):
        return None


def snapshot(phase, **context):
    rss = None
    try:
        fields = Path("/proc/self/statm").read_text(encoding="ascii").split()
        rss = int(fields[1]) * os.sysconf("SC_PAGE_SIZE")
    except (OSError, ValueError, AttributeError, IndexError):
        try:
            import psutil
            rss = psutil.Process().memory_info().rss
        except (ImportError, OSError):
            pass
    cgroup = _read_bytes("/sys/fs/cgroup/memory.current") or _read_bytes("/sys/fs/cgroup/memory/memory.usage_in_bytes")
    logger.info("memory_snapshot %s", json.dumps({"phase": phase, "rss_bytes": rss, "cgroup_bytes": cgroup, **context}, sort_keys=True))
