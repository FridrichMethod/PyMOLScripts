# Shared by the gallery scripts. Run with the original .pymolrc already loaded.
python
from pathlib import Path
Path("build/demos").mkdir(parents=True, exist_ok=True)
Path("assets").mkdir(exist_ok=True)
python end

viewport 1200, 900
set_color iris,        [0.55, 0.54, 0.83]
set_color marine_blue, [0.48, 0.69, 0.89]
set_color lagoon,      [0.27, 0.72, 0.73]
set_color foam,        [0.56, 0.84, 0.76]
set_color apricot,     [0.99, 0.76, 0.52]
set_color shell,       [0.96, 0.66, 0.58]
set_color hibiscus,    [0.91, 0.51, 0.57]
set_color honey,       [1.00, 0.73, 0.29]
