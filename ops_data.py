"""Practice data of the Kubernetes for AI Platforms internship, Level 2 (CareerByteCode). Plain Python 3, nothing to install.
Level 1 deployed the AI platform. Level 2 OPERATES it (day 2): read pod events, right-size containers from 24 hours of usage,
pack models onto GPUs, autoscale on a queue, plan a node drain, render overlays and find drift, admit or deny manifests,
and charge every team its cost. The cluster is a snapshot in plain Python data, the same shape kubectl shows."""
import json
import math
import os
import random

SHOPS = [("Anna Bakery", "Chennai", "bakery"), ("Kumar Mobiles", "Madurai", "phone shop"), ("Green Leaf Cafe", "Bengaluru", "cafe"),
         ("Sri Textiles", "Coimbatore", "clothes shop"), ("Book Nook", "Pune", "book shop"), ("Fresh Mart", "Hyderabad", "grocery"),
         ("Spark Electricals", "Kochi", "electrical shop"), ("Glow Salon", "Mumbai", "salon"), ("Fit Zone", "Delhi", "gym"),
         ("Paws Pet Store", "Jaipur", "pet shop"), ("Toy Planet", "Lucknow", "toy shop"), ("Sweet Spot", "Kolkata", "sweet shop"),
         ("Print Hub", "Ahmedabad", "print shop"), ("Cycle World", "Mysuru", "cycle shop"), ("Herbal Care", "Trichy", "pharmacy"),
         ("Pizza Corner", "Chandigarh", "pizza shop"), ("Shoe Box", "Indore", "shoe shop"), ("Craft Studio", "Goa", "art shop"),
         ("Tech Fix", "Vizag", "laptop repair"), ("Flower Bay", "Puducherry", "florist")]
PRICE = {"cpu_core_hour": 2.5, "gib_hour": 0.4, "gpu_hour": 90.0}       # practice prices in rupees
GPU_GB = 24
REGISTRY = "registry.cbc.test/"


def shop(s):
    s = max(1, min(20, int(s)))
    n, c, k = SHOPS[s - 1]; r = random.Random(7100 + s)
    return {"set": s, "biz": n, "city": c, "kind": k, "ns": n.lower().replace(" ", "-"), "max_replicas": r.choice([4, 5, 6]),
            "target_rps": r.choice([4, 5, 6]), "drain": r.choice(["cpu-1", "cpu-2"])}


def models(s):
    """Models the team wants to serve, with the GPU memory each needs (GB)."""
    r = random.Random(7200 + shop(s)["set"])
    names = ["chat-7b-int4", "embed-small", "rerank-base", "vision-tagger", "speech-small", "summary-3b", "guard-1b", "ocr-base"]
    return [{"name": n, "gpu_gb": r.choice([4, 6, 8, 10, 14])} for n in names]


def pods(s):
    A = shop(s); r = random.Random(7300 + A["set"]); ns = A["ns"]; out = []
    plan = [("web", "cpu-1", 3, 500, 512), ("worker", "cpu-2", 2, 1000, 1024), ("model-api", "gpu-1", 2, 2000, 8192), ("batch", "cpu-3", 1, 2000, 4096),
            ("cache", "cpu-2", 1, 250, 2048), ("ui", "cpu-3", 2, 250, 256)]
    for app, node, n, cpu, memv in plan:
        for i in range(1, n + 1):
            nd = node if not (app == "web" and i == 2) else "cpu-2"
            if app == "model-api" and i == 2:
                nd = ""                                   # pending: no free GPU
            out.append({"ns": ns, "name": f"{app}-{i}", "app": app, "node": nd, "cpu_m": cpu, "mem_mi": memv, "gpu": 1 if app == "model-api" else 0,
                        "image": REGISTRY + app + (":1.4.2" if app != "worker" else ":1.4.2x"), "status": "Running"})
    for p in out:
        if p["name"] == "model-api-2":
            p["status"] = "Pending"
        if p["app"] == "worker":
            p["status"] = "ImagePullBackOff"
        if p["name"] == "web-1":
            p["status"] = "CrashLoopBackOff"
    return out


def events(s):
    A = shop(s); r = random.Random(7400 + A["set"]); ev = []
    t = lambda h, m: f"2026-12-14 {h:02d}:{m:02d}"
    for k in range(r.randint(3, 6)):
        ev.append({"time": t(8 + k, 5), "pod": "web-1", "reason": "OOMKilled", "message": "container web used more than its 512Mi memory limit"})
    ev.append({"time": t(14, 10), "pod": "web-1", "reason": "BackOff", "message": "Back-off restarting failed container (CrashLoopBackOff)"})
    ev.append({"time": t(9, 0), "pod": "model-api-2", "reason": "FailedScheduling", "message": "0/5 nodes are available: 1 Insufficient nvidia.com/gpu, 3 node(s) didn't match node selector"})
    for p in ("worker-1", "worker-2"):
        ev.append({"time": t(10, 30), "pod": p, "reason": "Failed", "message": f"Failed to pull image {REGISTRY}worker:1.4.2x: not found"})
    if r.random() < 0.7:
        ev.append({"time": t(16, 40), "pod": "batch-1", "reason": "Evicted", "message": "The node was low on resource: memory"})
    ev.append({"time": t(11, 0), "pod": "ui-1", "reason": "Pulled", "message": "Successfully pulled image"})
    return sorted(ev, key=lambda e: e["time"])


def usage(s):
    """24 hourly samples of CPU (millicores) and memory (Mi) per app, per pod."""
    A = shop(s); r = random.Random(7500 + A["set"]); out = {}
    base = {"web": (180, 600), "worker": (300, 700), "model-api": (1400, 7000), "batch": (600, 1500), "cache": (60, 1900), "ui": (40, 120)}
    for app, (c, m) in base.items():
        out[app] = [{"hour": h, "cpu_m": max(5, round(c * (0.6 + 0.8 * math.sin(math.pi * h / 24) ** 2) * r.uniform(0.85, 1.15))),
                     "mem_mi": round(m * r.uniform(0.9, 1.1))} for h in range(24)]
    return out


def queue(s):
    """Requests per second to the model API, every hour for 24 hours."""
    r = random.Random(7600 + shop(s)["set"])
    return [round(2 + 22 * math.sin(math.pi * max(0, h - 6) / 16) ** 2 * r.uniform(0.8, 1.2), 1) if 6 <= h <= 22 else round(r.uniform(1, 3), 1) for h in range(24)]


def pdbs(s):
    return {"web": 2, "worker": 1, "cache": 1, "ui": 1, "batch": 0}


def overlays(s):
    A = shop(s)
    base = {"image": REGISTRY + "web:1.4.2", "replicas": 2, "cpu_m": 250, "mem_mi": 512, "log_level": "info"}
    env = {"dev": {"replicas": 1, "log_level": "debug"}, "staging": {"replicas": 2}, "prod": {"replicas": 3, "cpu_m": 500, "mem_mi": 1024}}
    r = random.Random(7700 + A["set"])
    live = {"dev": {}, "staging": {}, "prod": {}}
    drift = r.choice([("prod", "image", REGISTRY + "web:1.4.1-hotfix"), ("prod", "replicas", 5), ("staging", "log_level", "debug")])
    live[drift[0]][drift[1]] = drift[2]
    return {"base": base, "env": env, "live_changes": live}


def incoming(s):
    """12 manifests that teams want to apply this week. The admission policy must allow or deny each one."""
    r = random.Random(7800 + shop(s)["set"]); out = []
    good = lambda i: {"name": f"app-{i}", "image": REGISTRY + f"app{i}:2.{i}.0", "requests": {"cpu_m": 200, "mem_mi": 256}, "runAsNonRoot": True, "gpu": 0, "tolerations": []}
    bads = ["latest", "no_requests", "root", "other_registry", "gpu_no_toleration"]
    pick = r.sample(range(12), 5)
    for i in range(12):
        m = good(i + 1)
        if i in pick:
            b = bads[pick.index(i)]
            if b == "latest":
                m["image"] = REGISTRY + f"app{i + 1}:latest"
            elif b == "no_requests":
                m["requests"] = {}
            elif b == "root":
                m["runAsNonRoot"] = False
            elif b == "other_registry":
                m["image"] = f"docker.io/someone/app{i + 1}:1.0"
            else:
                m["gpu"] = 1
        if m["gpu"] == 0 and r.random() < 0.2:
            m["gpu"] = 1; m["tolerations"] = ["nvidia.com/gpu"]          # a correct GPU workload
        out.append(m)
    return out


def write(s, root="."):
    d = os.path.join(root, "data")
    if not os.path.exists(os.path.join(d, "pods.json")):
        os.makedirs(d, exist_ok=True)
        for name, obj in (("pods", pods(s)), ("events", events(s)), ("usage", usage(s)), ("queue", queue(s)), ("models", models(s)),
                          ("pdbs", pdbs(s)), ("overlays", overlays(s)), ("incoming", incoming(s))):
            json.dump(obj, open(os.path.join(d, name + ".json"), "w", encoding="utf-8"), indent=1)
    return d
