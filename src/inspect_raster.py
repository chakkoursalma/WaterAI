
import rasterio
from pathlib import Path
from rasterio.warp import transform_bounds

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

NDWI_PATH = BASE_DIR / "outputs" / "ndwi_result.tif"
MASK_PATH = BASE_DIR / "outputs" / "water_mask.tif"


def inspect_raster(file_path):

    print("\n" + "=" * 60)
    print(f"FILE: {file_path.name}")
    print("=" * 60)

    with rasterio.open(file_path) as src:

        print("CRS:", src.crs)
        print("Width:", src.width)
        print("Height:", src.height)
        print("Resolution:", src.res)
        print("Bounds:", src.bounds)
        print("Transform:", src.transform)
        print("Data type:", src.dtypes)
        print("No-data value:", src.nodata)

        # Convert image boundaries to latitude/longitude
        geographic_bounds = transform_bounds(
            src.crs,
            "EPSG:4326",
            *src.bounds
        )

        print("\nGeographical boundaries (WGS84):")
        print("West longitude:", geographic_bounds[0])
        print("South latitude:", geographic_bounds[1])
        print("East longitude:", geographic_bounds[2])
        print("North latitude:", geographic_bounds[3])


if __name__ == "__main__":

    inspect_raster(NDWI_PATH)
    inspect_raster(MASK_PATH)
