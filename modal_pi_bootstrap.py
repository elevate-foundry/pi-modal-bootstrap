import json
import os
import platform
import shutil
import subprocess
from pathlib import Path

import modal

APP_NAME = os.environ.get("MODAL_APP_NAME", "pi-modal-bootstrap")
GPU = os.environ.get("MODAL_GPU", "A10G")

app = modal.App(APP_NAME)

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install(
        "bash",
        "curl",
        "git",
        "pciutils",
        "procps",
        "ca-certificates",
    )
    .run_commands(
        "curl -fsSL https://deb.nodesource.com/setup_22.x | bash -",
        "apt-get install -y nodejs",
        "node --version && npm --version",
        "npm install -g --ignore-scripts @earendil-works/pi-coding-agent",
        "pi --version",
    )
)


def run(cmd, timeout=20):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return {"ok": p.returncode == 0, "code": p.returncode, "stdout": p.stdout.strip(), "stderr": p.stderr.strip()}
    except Exception as e:
        return {"ok": False, "code": 999, "stdout": "", "stderr": str(e)}


def first_line(s):
    return s.splitlines()[0] if s else None


def tool_version(name):
    path = shutil.which(name)
    out = {"path": path}
    if path:
        r = run([name, "--version"])
        out["version"] = first_line(r["stdout"] or r["stderr"])
    return out


@app.function(image=image, timeout=10 * 60)
def probe():
    report = {
        "modal": {
            "app_name": APP_NAME,
            "requested_gpu": None,
            "container_hostname": platform.node(),
        },
        "os": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "python": platform.python_version(),
        },
        "resources": {},
        "gpu": {},
        "tools": {},
        "env_presence": {
            "HF_TOKEN": bool(os.environ.get("HF_TOKEN")),
            "PI_MODAL_API_KEY": bool(os.environ.get("PI_MODAL_API_KEY")),
            "OPENAI_API_KEY": bool(os.environ.get("OPENAI_API_KEY")),
            "ANTHROPIC_API_KEY": bool(os.environ.get("ANTHROPIC_API_KEY")),
        },
    }

    # CPU/RAM inside the Modal container.
    r = run(["bash", "-lc", "nproc && free -h && df -h /"], timeout=20)
    report["resources"]["linux_summary"] = r["stdout"] if r["ok"] else r["stderr"]

    # NVIDIA virtual/attached GPU in Modal.
    if shutil.which("nvidia-smi"):
        q = run([
            "nvidia-smi",
            "--query-gpu=name,memory.total,memory.free,driver_version,compute_cap,power.limit",
            "--format=csv,noheader",
        ], timeout=30)
        report["gpu"]["nvidia_query"] = q["stdout"] if q["ok"] else q["stderr"]
        full = run(["nvidia-smi"], timeout=30)
        report["gpu"]["nvidia_smi"] = full["stdout"] if full["ok"] else full["stderr"]
    else:
        report["gpu"]["nvidia_query"] = None
        report["gpu"]["nvidia_smi"] = None

    for t in ["pi", "node", "npm", "python3", "pip", "git", "nvidia-smi", "lspci"]:
        report["tools"][t] = tool_version(t)

    text = json.dumps(report, indent=2, sort_keys=True)
    print(text)
    return report


@app.function(image=image, gpu=GPU, timeout=60 * 60)
def keepalive(seconds: int = 3600):
    """Start a Modal GPU container with pi installed, useful with `modal shell`."""
    import time
    print(f"pi installed at: {shutil.which('pi')}")
    print(run(["pi", "--version"]))
    print(run(["nvidia-smi"]))
    print(f"Sleeping for {seconds}s. Use: modal shell {Path(__file__).name}::keepalive")
    time.sleep(seconds)
