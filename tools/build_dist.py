#!/usr/bin/env python3
"""Build independently distributable Xvn artifacts into dist/.

  xvn.pyz                  single-file zipapp (needs only Python 3.9+ on
                           PATH; no pip, no PYTHONPATH, no configuration)
  xvn-<ver>.tar.gz/.zip    bundle: xvn.pyz + installers + examples + docs
  SHA256SUMS               checksums for every artifact
  release-manifest.json    machine-readable artifact list

Native no-Python binaries are built per-OS by PyInstaller (xvn.spec) in
the GitHub release workflow; a zipapp cannot embed a Python interpreter.
Usage: python3 tools/build_dist.py [--wheel]
"""
import hashlib, json, os, shutil, sys, tarfile, zipapp, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from xvn_lang import __version__  # noqa: E402

DIST = os.path.join(ROOT, "dist")


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_zipapp(dest):
    stage = os.path.join(DIST, "_zipapp_stage")
    if os.path.isdir(stage):
        shutil.rmtree(stage)
    os.makedirs(stage)
    shutil.copytree(os.path.join(ROOT, "xvn_lang"),
                    os.path.join(stage, "xvn_lang"),
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    with open(os.path.join(stage, "__main__.py"), "w", encoding="utf-8") as f:
        f.write("import sys\nfrom xvn_lang.cli import main\n"
                "if __name__ == '__main__':\n    sys.exit(main())\n")
    zipapp.create_archive(stage, dest, interpreter="/usr/bin/env python3",
                          compressed=True)
    os.chmod(dest, 0o755)
    shutil.rmtree(stage)
    return dest


def build_bundle(pyz):
    name = f"xvn-{__version__}"
    stage = os.path.join(DIST, name)
    if os.path.isdir(stage):
        shutil.rmtree(stage)
    os.makedirs(stage)
    for item in ["README.md", "LICENSE", "CHANGELOG.md", "SECURITY.md",
                 "install.sh", "install.ps1"]:
        shutil.copy(os.path.join(ROOT, item), stage)
    shutil.copy(pyz, os.path.join(stage, "xvn.pyz"))
    for d in ["examples", "docs", "selfhost"]:
        shutil.copytree(os.path.join(ROOT, d), os.path.join(stage, d),
                        ignore=shutil.ignore_patterns("__pycache__", "*.pdf"))
    tar_path = os.path.join(DIST, name + ".tar.gz")
    with tarfile.open(tar_path, "w:gz") as tar:
        tar.add(stage, arcname=name)
    zip_path = os.path.join(DIST, name + ".zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _dirs, files in os.walk(stage):
            for fn in files:
                full = os.path.join(root, fn)
                z.write(full, os.path.relpath(full, DIST))
    shutil.rmtree(stage)
    return tar_path, zip_path


def main():
    os.makedirs(DIST, exist_ok=True)
    pyz = build_zipapp(os.path.join(DIST, "xvn.pyz"))
    artifacts = [pyz, *build_bundle(pyz)]
    if "--wheel" in sys.argv:
        import subprocess
        subprocess.run([sys.executable, "-m", "pip", "wheel", ROOT,
                        "-w", DIST, "--no-deps", "--no-build-isolation"],
                       check=False)
        artifacts += [os.path.join(DIST, f) for f in sorted(os.listdir(DIST))
                      if f.endswith((".whl",))]
    manifest = {"name": "xvn", "version": __version__,
                "artifacts": [{"file": os.path.basename(a),
                               "bytes": os.path.getsize(a),
                               "sha256": _sha256(a)} for a in artifacts]}
    with open(os.path.join(DIST, "release-manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    with open(os.path.join(DIST, "SHA256SUMS"), "w") as f:
        for a in artifacts:
            f.write(f"{_sha256(a)}  {os.path.basename(a)}\n")
    for a in artifacts:
        print(f"{os.path.basename(a)}  {os.path.getsize(a)} bytes  sha256:{_sha256(a)[:16]}…")
    print("dist/ ready: SHA256SUMS + release-manifest.json written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
