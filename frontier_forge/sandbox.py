"""Optional Docker-only test worker for *unreviewed* generated code. No host fallback.

Requires an existing local container image; never pulls implicitly. Docker security
depends on host/runtime configuration and is not a formal isolation guarantee.
"""
from __future__ import annotations
import re
import shutil
import subprocess
from pathlib import Path

class SandboxUnavailable(RuntimeError):pass


def docker_test_command(project: str | Path, *, image: str = 'python:3.12-alpine', docker_executable='docker') -> list[str]:
    root=Path(project).resolve(strict=True)
    if not root.is_dir():raise ValueError('Project directory required')
    if any(p.is_symlink() for p in root.rglob('*')):raise ValueError('Symlinks are disallowed in the test project')
    if not re.fullmatch(r'[a-zA-Z0-9_./:@-]{1,90}',image) or not re.fullmatch(r'[A-Za-z0-9_./-]+',docker_executable):
        raise ValueError('Invalid image or runtime')
    if ',' in str(root) or '\n' in str(root): raise ValueError('Unsupported mount path')
    # Bind read-only; ephemeral writable /tmp; no environment secrets forwarded.
    return [docker_executable,'run','--rm','--pull=never','--network=none','--read-only',
            '--cap-drop=ALL','--security-opt=no-new-privileges','--pids-limit=48',
            '--memory=256m','--cpus=1','--user=65534:65534',
            '--tmpfs=/tmp:rw,noexec,nosuid,size=32m',
            '--mount',f'type=bind,source={root},target=/work,readonly',
            '--workdir=/work','--env=PYTHONDONTWRITEBYTECODE=1',image,
            'python','-m','unittest','discover','-s','tests','-t','.','-q']


def run_docker_tests(project: str | Path, *, image: str = 'python:3.12-alpine',
                     docker_executable: str = 'docker', timeout: int = 45) -> dict:
    command=docker_test_command(project,image=image,docker_executable=docker_executable)
    if not shutil.which(docker_executable):
        raise SandboxUnavailable('Docker executable unavailable: refusing unsandboxed unreviewed code')
    try:
        probe=subprocess.run([docker_executable,'image','inspect',image],capture_output=True,text=True,timeout=12)
    except (OSError,subprocess.TimeoutExpired) as exc:
        raise SandboxUnavailable('Container runtime not available') from exc
    if probe.returncode:
        raise SandboxUnavailable('Pinned image unavailable locally; will not pull an image automatically')
    try:
        outcome=subprocess.run(command, capture_output=True,text=True,timeout=min(max(5,timeout),120))
    except (OSError,subprocess.TimeoutExpired) as exc:
        return {'result':'fail','mode':'container','reason':type(exc).__name__}
    return {'result':'pass' if outcome.returncode==0 else 'fail','mode':'container',
            'exit_code':outcome.returncode,'output':(outcome.stdout+outcome.stderr)[-4000:],
            'limitations':'Container hardening depends on a correctly configured Docker host; not a security proof.'}
