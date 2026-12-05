"""Harbor v0.25.x CLI runner and result/reward parser."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Literal

from clicksmith.models import HarborTrialEvidence
from clicksmith.security import run_subprocess


def resolve_harbor_executable() -> str | None:
    """Find the ``harbor`` executable in the active Python environment or PATH."""
    candidate = Path(sys.executable).parent / ("harbor.exe" if sys.platform == "win32" else "harbor")
    if candidate.is_file():
        return str(candidate)
    return shutil.which("harbor")


def check_harbor_availability() -> tuple[str | None, bool]:
    """Return ``(harbor_version, docker_daemon_running)``."""
    harbor_bin = resolve_harbor_executable()
    harbor_ver: str | None = None
    if harbor_bin:
        res = run_subprocess([harbor_bin, "--version"], timeout_sec=15.0)
        if res.returncode == 0:
            harbor_ver = res.stdout.strip()

    docker_res = run_subprocess(["docker", "ps"], timeout_sec=10.0)
    return harbor_ver, (docker_res.returncode == 0)


def _find_reward_and_trial_id(output_dir: Path) -> tuple[float | None, str | None, str | None]:
    if not output_dir.exists():
        return None, None, None
    reward_files = sorted(output_dir.rglob("reward.txt"))
    reward_val: float | None = None
    trial_id: str | None = None
    log_path: str | None = None
    if reward_files:
        rf = reward_files[-1]
        log_path = str(rf.parent)
        try:
            reward_val = float(rf.read_text(encoding="utf-8").strip())
        except ValueError:
            reward_val = None
    result_files = sorted(output_dir.rglob("result.json"))
    for res_file in result_files:
        try:
            data = json.loads(res_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict):
            trial_id = str(data.get("trial_name") or data.get("id") or trial_id or "")
            if reward_val is None:
                vr = data.get("verifier_result")
                if isinstance(vr, dict) and isinstance(vr.get("rewards"), dict):
                    raw = vr["rewards"].get("reward")
                    if isinstance(raw, (int, float)):
                        reward_val = float(raw)
    return reward_val, (trial_id or None), log_path


def run_harbor_trial(
    *,
    task_id: str,
    task_dir: Path,
    agent: Literal["nop", "oracle"],
    jobs_dir: Path,
    timeout_sec: float = 600.0,
) -> HarborTrialEvidence:
    """Execute ``harbor run -p <task_dir> -a <agent> -k 1 -o <jobs_dir> --no-delete -y``."""
    harbor_bin = resolve_harbor_executable()
    if not harbor_bin:
        return HarborTrialEvidence(
            task_id=task_id,
            agent=agent,
            command=[],
            status="blocked",
            blocker_or_error="Harbor CLI executable not found in environment.",
        )

    docker_check = run_subprocess(["docker", "ps"], timeout_sec=10.0)
    if docker_check.returncode != 0:
        err = (docker_check.stderr or docker_check.stdout).strip().splitlines()[0:2]
        return HarborTrialEvidence(
            task_id=task_id,
            agent=agent,
            command=[harbor_bin, "run", "-p", str(task_dir), "-a", agent, "-k", "1"],
            status="blocked",
            blocker_or_error=(
                "Docker daemon unavailable for Harbor container trial: "
                + (" ".join(err) or f"docker ps exited {docker_check.returncode}")
            ),
        )

    jobs_dir.mkdir(parents=True, exist_ok=True)
    job_name = f"{task_id}-{agent}"
    cmd = [
        harbor_bin,
        "run",
        "-p",
        str(task_dir),
        "-a",
        agent,
        "-k",
        "1",
        "-o",
        str(jobs_dir),
        "--job-name",
        job_name,
        "--no-delete",
        "-y",
    ]
    res = run_subprocess(cmd, timeout_sec=timeout_sec)
    job_out = jobs_dir / job_name
    reward, trial_id, log_path = _find_reward_and_trial_id(job_out)

    if res.returncode != 0 or reward is None:
        return HarborTrialEvidence(
            task_id=task_id,
            agent=agent,
            command=cmd,
            status="failed",
            reward=reward,
            trial_id=trial_id,
            output_dir=str(job_out),
            log_path=log_path,
            blocker_or_error=(
                f"Harbor run exited {res.returncode}; reward={reward}. "
                + (res.stderr.strip() or res.stdout.strip())[-400:]
            ),
        )

    return HarborTrialEvidence(
        task_id=task_id,
        agent=agent,
        command=cmd,
        status="completed",
        reward=reward,
        trial_id=trial_id,
        output_dir=str(job_out),
        log_path=log_path,
    )
