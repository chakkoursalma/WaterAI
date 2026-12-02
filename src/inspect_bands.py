
from pathlib import Path

import rasterio
import numpy as np
import matplotlib.pyplot as plt
from rasterio.enums import Resampling


# ==========================================
# WATERAI - SENTINEL-2 IMAGE VISUALIZATION
# STEP 4: Inspect B03 and B08
# ==========================================

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"

B03_FILE = next(RAW_DIR.glob("*B03_10m.jp2"))
B08_FILE = next(RAW_DIR.glob("*B08_10m.jp2"))


def inspect_band(file_path, band_name):

    print("\n" + "=" * 50)
    print("INSPECTING:", band_name)
    print("=" * 50)

    with rasterio.open(file_path) as src:

        print("Image dimensions:", src.width, "x", src.height)
        print("Coordinate system:", src.crs)
        print("Resolution:", src.res)
        print("Data type:", src.dtypes[0])

        # Read a smaller version for visualization
        data = src.read(
            1,
            out_shape=(1, 1500, 1500),
            resampling=Resampling.average
        ).astype("float32")

        print("Minimum value:", np.nanmin(data))
        print("Maximum value:", np.nanmax(data))

        return data


# Read both bands
green = inspect_band(B03_FILE, "B03 - GREEN")
nir = inspect_band(B08_FILE, "B08 - NEAR INFRARED")


# ==========================================
# Display the images
# ==========================================

fig, axes = plt.subplots(1, 2, figsize=(14, 6))

for ax, data, title in [
    (axes[0], green, "B03 - Green Band"),
    (axes[1], nir, "B08 - Near Infrared Band")
]:

    low, high = np.nanpercentile(data, [2, 98])

    ax.imshow(
        data,
        cmap="gray",
        vmin=low,
        vmax=high
    )

    ax.set_title(title)
    ax.axis("off")

plt.suptitle("WATERAI - Sentinel-2 Satellite Images")
plt.tight_layout()

plt.show()
