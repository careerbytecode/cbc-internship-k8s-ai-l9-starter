"""The core of the manifest admission check: the admission policy of your Level 2 work in plain Python. Every rule that
fails is listed with its fix, so teams fix everything in one go. No web code here."""
import ops_data as DD

from app.my_set import SET   # Day 1 writes app/my_set.py with your set number;      # your set number: the platform whose incoming workloads sample() uses
TITLE = "Manifest admission check"
FIELDS = {"name": {"type": "str", "max_len": 60}, "image": {"type": "str", "max_len": 200},
          "cpu_m": {"type": "int", "min": 0, "max": 64000}, "mem_mi": {"type": "int", "min": 0, "max": 512000},
          "run_as_non_root": {"type": "choice", "choices": ["yes", "no"]}, "gpu": {"type": "int", "min": 0, "max": 8},
          "gpu_toleration": {"type": "choice", "choices": ["yes", "no"]}}


def predict(x):
    """x = one workload. Returns label (allow / deny), score (rules broken x 20) and the why (rule + fix)."""
    bad = []
    if not x["image"].startswith(DD.REGISTRY):
        bad.append(f"image must come from {DD.REGISTRY} (our scanned registry)")
    tag = x["image"].rsplit(":", 1)[1] if ":" in x["image"].rsplit("/", 1)[-1] else ""
    if tag in ("", "latest"):
        bad.append("pin an exact version tag, never latest")
    if x["cpu_m"] <= 0 or x["mem_mi"] <= 0:
        bad.append("set cpu and memory requests so the scheduler can place it")
    if x["run_as_non_root"] != "yes":
        bad.append("run as non-root (runAsNonRoot: true)")
    if x["gpu"] > 0 and x["gpu_toleration"] != "yes":
        bad.append("a GPU workload needs the nvidia.com/gpu toleration")
    return {"label": "deny" if bad else "allow", "score": min(100, 20 * len(bad)), "why": bad or [f"{x['name']} follows every rule"]}


def as_input(m):
    return {"name": m["name"], "image": m["image"], "cpu_m": m["requests"].get("cpu_m", 0), "mem_mi": m["requests"].get("mem_mi", 0),
            "run_as_non_root": "yes" if m["runAsNonRoot"] else "no", "gpu": m["gpu"], "gpu_toleration": "yes" if m["tolerations"] else "no"}


def sample(s, k):
    """One of the 12 workloads teams want to apply this week (set s)."""
    return as_input(DD.incoming(s)[(5 * k + 1) % 12])


R = DD.REGISTRY
CASES = [   # 8 workloads a senior platform engineer checked
    ({"name": "web", "image": R + "web:1.4.2", "cpu_m": 250, "mem_mi": 512, "run_as_non_root": "yes", "gpu": 0, "gpu_toleration": "no"}, "allow"),
    ({"name": "model-api", "image": R + "model-api:2.0.1", "cpu_m": 2000, "mem_mi": 8192, "run_as_non_root": "yes", "gpu": 1, "gpu_toleration": "yes"}, "allow"),
    ({"name": "worker", "image": R + "worker:1.4.2", "cpu_m": 1000, "mem_mi": 1024, "run_as_non_root": "yes", "gpu": 0, "gpu_toleration": "no"}, "allow"),
    ({"name": "ui", "image": R + "ui:3.1.0", "cpu_m": 100, "mem_mi": 128, "run_as_non_root": "yes", "gpu": 0, "gpu_toleration": "yes"}, "allow"),
    ({"name": "app-a", "image": R + "app-a:latest", "cpu_m": 200, "mem_mi": 256, "run_as_non_root": "yes", "gpu": 0, "gpu_toleration": "no"}, "deny"),
    ({"name": "app-b", "image": "docker.io/someone/app-b:1.0", "cpu_m": 200, "mem_mi": 256, "run_as_non_root": "yes", "gpu": 0, "gpu_toleration": "no"}, "deny"),
    ({"name": "app-c", "image": R + "app-c:2.0.0", "cpu_m": 0, "mem_mi": 0, "run_as_non_root": "no", "gpu": 0, "gpu_toleration": "no"}, "deny"),
    ({"name": "app-d", "image": R + "app-d:2.0.0", "cpu_m": 200, "mem_mi": 256, "run_as_non_root": "yes", "gpu": 1, "gpu_toleration": "no"}, "deny"),
]
