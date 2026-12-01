import subprocess
from pathlib import Path

REPO_URL = "https://github.com/gin-gonic/website.git"


def fetch_docs(dest_dir: Path) -> None:
    if (dest_dir / ".git").exists():
        subprocess.run(["git", "-C", str(dest_dir), "pull", "--ff-only"], check=True)
    else:
        dest_dir.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "--depth", "1", REPO_URL, str(dest_dir)], check=True)


if __name__ == "__main__":
    fetch_docs(Path(__file__).resolve().parent.parent / "data" / "raw" / "website")
