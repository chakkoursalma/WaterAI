
from pathlib import Path
import rasterio
import numpy as np

# Project folders
PROJECT_DIR = Path(__file__).resolve().parent.parent
MASK_PATH = PROJECT_DIR / "outputs" / "water_mask.tif"

print("=" * 55)
print("WATERAI - WATER SURFACE AREA CALCULATION")
print("=" * 55)

with rasterio.open(MASK_PATH) as src:

    water_mask = src.read(1)
    transform = src.transform
    crs = src.crs

    print("\nImage loaded successfully!")
    print("CRS:", crs)

    if crs is None or not crs.is_projected:
        raise ValueError(
            "The image must use a projected CRS to calculate area."
        )

    # Count pixels classified as water (value > 0)
    water_pixels = np.count_nonzero(water_mask > 0)

    # Calculate the area of one pixel in square metres
    pixel_area = abs(
        transform.a * transform.e -
        transform.b * transform.d
    )

    # Calculate total water area
    water_area_m2 = water_pixels * pixel_area
    water_area_km2 = water_area_m2 / 1_000_000

    print("\nWATER AREA RESULTS")
    print("-" * 40)
    print("Water pixels:", f"{water_pixels:,}")
    print("Pixel area:", f"{pixel_area:.2f} m²")
    print("Water surface:", f"{water_area_m2:,.2f} m²")
    print("Water surface:", f"{water_area_km2:.3f} km²")

    print("\nCalculation completed!")
