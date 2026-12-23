"""Bundle the print projects and offline comparison without local build files."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
FILES = ["README.md", "Fit and assembly.pdf", "stand.png", "index.html", "Replay.html"]
for version in ("Shelf", "Pack", "Fold"):
    FILES.append(version + ".glb")
    for tag in ("00-Fit", "01-Tray", "02-Arm", "03-Post", "04-Base", "05-Feet"):
        FILES.append(f"Print/{version}/P1S-{tag}.3mf")

if __name__ == "__main__":
    bundle = HERE / "P1S-Book-Stand.zip"
    with ZipFile(bundle, "w") as archive:
        for name in FILES:
            archive.writestr(
                ZipInfo(name), (HERE / name).read_bytes(), compress_type=ZIP_DEFLATED
            )
    with ZipFile(bundle) as archive:
        assert archive.namelist() == FILES
        assert all(archive.read(f) == (HERE / f).read_bytes() for f in FILES)
    print(bundle.name, len(FILES), "files verified")
