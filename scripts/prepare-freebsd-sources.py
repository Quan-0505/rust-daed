"""Prepare pinned FreeBSD / OPNsense native DaeNext tree with SHA-256 verification."""
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys

repo = pathlib.Path(__file__).resolve().parents[1]
lock = json.loads((repo / "source/upstream.json").read_text(encoding="utf-8"))["freebsd"]
dest = pathlib.Path(sys.argv[1]).resolve()
if dest.exists():
    raise SystemExit("Destination already exists; refusing to overwrite")


def sha256_lf(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def run(*args, cwd=None):
    subprocess.run(args, cwd=cwd, check=True)


for name, expected in lock["patches_sha256"].items():
    actual = sha256_lf(repo / "patches" / name)
    if actual != expected:
        raise SystemExit(f"SHA-256 mismatch for patches/{name}: {actual} != {expected}")

for name, expected in lock["freebsd_tun_sha256"].items():
    actual = sha256_lf(repo / "source/freebsd_tun" / name)
    if actual != expected:
        raise SystemExit(f"SHA-256 mismatch for source/freebsd_tun/{name}: {actual} != {expected}")

dest.mkdir(parents=True)
run("git", "init", "-q", cwd=dest)
run("git", "config", "core.autocrlf", "false", cwd=dest)
run("git", "config", "core.longpaths", "true", cwd=dest)
run("git", "fetch", "-q", "--depth=1", "--no-tags", "--", lock["core"]["repository"], lock["core"]["revision"], cwd=dest)
run("git", "checkout", "-q", "--detach", "FETCH_HEAD", cwd=dest)

for patch_name in ("portable-base.patch", "freebsd-port.patch"):
    patch_file = repo / "patches" / patch_name
    run("git", "apply", "--index", "--check", str(patch_file), cwd=dest)
    run("git", "apply", "--index", str(patch_file), cwd=dest)

tun_dst = dest / "crates/dae-resident-dataplane/src/freebsd_tun"
tun_dst.mkdir(parents=True, exist_ok=True)
for rs in sorted((repo / "source/freebsd_tun").glob("*.rs")):
    shutil.copyfile(rs, tun_dst / rs.name)
run("git", "add", "--", "crates/dae-resident-dataplane/src/freebsd_tun", cwd=dest)

resilience = repo / "patches/transport-resilience.patch"
run("git", "apply", "--index", "--check", str(resilience), cwd=dest)
run("git", "apply", "--index", str(resilience), cwd=dest)
tree = subprocess.check_output(["git", "write-tree"], cwd=dest, text=True).strip()
print(f"Prepared FreeBSD native DaeNext {lock['version']} source tree {tree}")
