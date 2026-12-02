
import os
import glob
import numpy as np
import rasterio
import matplotlib.pyplot as plt

# ==========================================
# WATERAI - SURFACE WATER DETECTION
# STEP 1: NDWI CALCULATION
# ==========================================

# Project directories
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ==========================================
# 1. Locate Sentinel-2 bands
# ==========================================

green_files = glob.glob(
    os.path.join(RAW_DIR, "*B03_10m.jp2")
)

nir_files = glob.glob(
    os.path.join(RAW_DIR, "*B08_10m.jp2")
)

if not green_files or not nir_files:
    raise FileNotFoundError(
        "B03 or B08 image not found in data/raw!"
    )

green_path = green_files[0]
nir_path = nir_files[0]

print("=" * 60)
print("WATERAI - NDWI PROCESSING")
print("=" * 60)

print("\nGreen band:", os.path.basename(green_path))
print("NIR band:", os.path.basename(nir_path))


# ==========================================
# 2. Read satellite images
# ==========================================

with rasterio.open(green_path) as green_src:

    green = green_src.read(1).astype("float32")

    # Read valid-data mask
    green_valid = green_src.read_masks(1) > 0

    profile = green_src.profile.copy()

    green_transform = green_src.transform
    green_crs = green_src.crs


with rasterio.open(nir_path) as nir_src:

    nir = nir_src.read(1).astype("float32")

    # Read valid-data mask
    nir_valid = nir_src.read_masks(1) > 0

    # Check that both images are aligned
    if (
        nir_src.width != profile["width"]
        or nir_src.height != profile["height"]
        or nir_src.transform != green_transform
        or nir_src.crs != green_crs
    ):
        raise ValueError(
            "The two satellite bands are not aligned!"
        )


print("\nSatellite bands loaded successfully!")
print("Image dimensions:", green.shape)


# ==========================================
# 3. Calculate NDWI
# ==========================================

# NDWI = (Green - NIR) / (Green + NIR)

denominator = green + nir

# Identify valid pixels
valid_pixels = (
    green_valid
    & nir_valid
    & np.isfinite(green)
    & np.isfinite(nir)
    & (denominator != 0)
    & (green >= 0)
    & (nir >= 0)
)

# Initialize NDWI array
ndwi = np.full(
    green.shape,
    -9999,
    dtype="float32"
)

# Calculate NDWI only for valid pixels
ndwi[valid_pixels] = (
    (green[valid_pixels] - nir[valid_pixels])
    / denominator[valid_pixels]
)

print("\nNDWI calculated successfully!")

valid_values = ndwi[valid_pixels]

if valid_values.size == 0:
    raise ValueError("No valid pixels found!")

print("Minimum NDWI:", np.min(valid_values))
print("Maximum NDWI:", np.max(valid_values))
print("Mean NDWI:", np.mean(valid_values))


# ==========================================
# 4. Create preliminary water mask
# ==========================================

# NDWI >= 0 is our initial threshold.
# We will evaluate and improve it later.

water_mask = np.zeros(
    green.shape,
    dtype="uint8"
)

water_mask[valid_pixels] = (
    ndwi[valid_pixels] >= 0
).astype("uint8")

# Count potential water pixels
water_pixels = np.sum(
    water_mask[valid_pixels] == 1
)

total_valid_pixels = np.sum(valid_pixels)

water_percentage = (
    water_pixels / total_valid_pixels
) * 100

print("\nWATER DETECTION RESULTS")
print("-" * 40)

print("Valid pixels:", total_valid_pixels)
print("Potential water pixels:", water_pixels)

print(
    "Potential water percentage:",
    round(water_percentage, 2),
    "%"
)


# ==========================================
# 5. Save NDWI GeoTIFF
# ==========================================

ndwi_profile = profile.copy()

ndwi_profile.update(
    driver="GTiff",
    dtype="float32",
    count=1,
    nodata=-9999,
    compress="lzw"
)

ndwi_path = os.path.join(
    OUTPUT_DIR,
    "ndwi_result.tif"
)

with rasterio.open(
    ndwi_path,
    "w",
    **ndwi_profile
) as dst:

    dst.write(ndwi, 1)


print("\nNDWI GeoTIFF saved successfully!")


# ==========================================
# 6. Save water mask GeoTIFF
# ==========================================

mask_profile = profile.copy()

mask_profile.update(
    driver="GTiff",
    dtype="uint8",
    count=1,
    nodata=255,
    compress="lzw"
)

mask_path = os.path.join(
    OUTPUT_DIR,
    "water_mask.tif"
)

# Use 255 for invalid pixels
mask_to_save = water_mask.copy()

mask_to_save[~valid_pixels] = 255

with rasterio.open(
    mask_path,
    "w",
    **mask_profile
) as dst:

    dst.write(mask_to_save, 1)


print("Water mask GeoTIFF saved successfully!")


# ==========================================
# 7. Visualize NDWI and water mask
# ==========================================

ndwi_display = np.where(
    valid_pixels,
    ndwi,
    np.nan
)

mask_display = np.where(
    valid_pixels,
    water_mask,
    np.nan
)

fig, axes = plt.subplots(
    1,
    2,
    figsize=(14, 7)
)

# NDWI visualization
image1 = axes[0].imshow(
    ndwi_display,
    cmap="BrBG",
    vmin=-1,
    vmax=1
)

axes[0].set_title("NDWI - Water Index")
axes[0].axis("off")

plt.colorbar(
    image1,
    ax=axes[0],
    fraction=0.046,
    pad=0.04
)

# Water mask visualization
axes[1].imshow(
    mask_display,
    cmap="Blues",
    vmin=0,
    vmax=1
)

axes[1].set_title(
    "Potential Water Detection (NDWI >= 0)"
)

axes[1].axis("off")

plt.suptitle(
    "WATERAI - Surface Water Detection",
    fontsize=16
)

plt.tight_layout()

image_path = os.path.join(
    OUTPUT_DIR,
    "ndwi_visualization.png"
)

plt.savefig(
    image_path,
    dpi=150,
    bbox_inches="tight"
)

plt.show()


# ==========================================
# 8. Final report
# ==========================================

print("\n" + "=" * 60)
print("NDWI PROCESSING COMPLETED!")
print("=" * 60)

print("\nGenerated files:")

print("1.", ndwi_path)
print("2.", mask_path)
print("3.", image_path)

print("\nWaterAI processing finished successfully!")
