# Run from the repository root with the original .pymolrc loaded.
python
import json
from pathlib import Path

gallery = json.loads(Path("scripts/gallery/index.json").read_text(encoding="ascii"))
for folder in ["inputs", *(entry["slug"] for entry in gallery)]:
    (Path("build/gallery") / folder).mkdir(parents=True, exist_ok=True)
python end

viewport 1200, 900
@scripts/gallery/common/palette.pml
