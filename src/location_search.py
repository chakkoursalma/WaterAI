
import math
import requests

from datetime import datetime, timedelta, timezone


# =====================================================
# CONFIGURATION
# =====================================================

STAC_URL = "https://stac.dataspace.copernicus.eu/v1/search"

COLLECTION = "sentinel-2-l2a"

SEARCH_RADIUS_KM = 10
MAX_CLOUD_COVER = 30
SEARCH_DAYS = 30


# =====================================================
# 1. CALCULATE THE SEARCH BOUNDING BOX
# =====================================================

def calculate_bounding_box(latitude, longitude, radius_km=SEARCH_RADIUS_KM):

    if not -90 <= latitude <= 90:
        raise ValueError("Latitude must be between -90 and 90.")

    if not -180 <= longitude <= 180:
        raise ValueError("Longitude must be between -180 and 180.")

    if radius_km <= 0:
        raise ValueError("Search radius must be positive.")

    earth_radius = 6371.0088
    angular_distance = radius_km / earth_radius

    latitude_rad = math.radians(latitude)
    longitude_rad = math.radians(longitude)

    min_lat = max(latitude_rad - angular_distance, -math.pi / 2)
    max_lat = min(latitude_rad + angular_distance, math.pi / 2)

    if min_lat <= -math.pi / 2 or max_lat >= math.pi / 2:
        min_lon = -180
        max_lon = 180
    else:
        longitude_delta = math.asin(
            min(
                1,
                math.sin(angular_distance) / math.cos(latitude_rad)
            )
        )

        min_lon = math.degrees(longitude_rad - longitude_delta)
        max_lon = math.degrees(longitude_rad + longitude_delta)

    min_lat = math.degrees(min_lat)
    max_lat = math.degrees(max_lat)

    if min_lon < -180 or max_lon > 180:
        raise ValueError(
            "This search area crosses the international date line. "
            "Date-line handling will be added in a later version."
        )

    return [min_lon, min_lat, max_lon, max_lat]


# =====================================================
# 2. SEARCH SENTINEL-2 IMAGES
# =====================================================

def search_satellite_images(
    latitude,
    longitude,
    radius_km=SEARCH_RADIUS_KM,
    max_cloud_cover=MAX_CLOUD_COVER,
    search_days=SEARCH_DAYS
):

    bbox = calculate_bounding_box(
        latitude,
        longitude,
        radius_km
    )

    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(days=search_days)

    date_range = (
        f"{start_date.strftime('%Y-%m-%dT%H:%M:%SZ')}/"
        f"{end_date.strftime('%Y-%m-%dT%H:%M:%SZ')}"
    )

    payload = {
        "collections": [COLLECTION],
        "bbox": bbox,
        "datetime": date_range,
        "limit": 100
    }

    print("\nSearching Copernicus Sentinel-2 catalogue...")
    print("Latitude:", latitude)
    print("Longitude:", longitude)
    print("Search radius:", radius_km, "km")
    print("Bounding box:", bbox)
    print("Date range:", date_range)

    try:
        response = requests.post(
            STAC_URL,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=60
        )

        response.raise_for_status()
        data = response.json()

    except requests.exceptions.RequestException as error:
        raise RuntimeError(
            f"Copernicus catalogue search failed: {error}"
        ) from error

    features = data.get("features", [])

    print("\nTotal catalogue results:", len(features))

    suitable_images = []

    for feature in features:

        properties = feature.get("properties", {})
        cloud_cover = properties.get("eo:cloud_cover")

        if cloud_cover is None or cloud_cover > max_cloud_cover:
            continue

        acquisition_date = properties.get("datetime")

        if not acquisition_date:
            continue

        suitable_images.append({
            "id": feature.get("id"),
            "datetime": acquisition_date,
            "cloud_cover": cloud_cover,
            "geometry": feature.get("geometry"),
            "assets": feature.get("assets", {}),
            "links": feature.get("links", [])
        })

    # First sort by cloud coverage, then by newest acquisition date.
    def sorting_key(image):

        acquisition_date = datetime.fromisoformat(
            image["datetime"].replace("Z", "+00:00")
        )

        return (
            image["cloud_cover"],
            -acquisition_date.timestamp()
        )

    suitable_images.sort(key=sorting_key)

    return suitable_images


# =====================================================
# 3. DISPLAY SEARCH RESULTS
# =====================================================

def display_results(results):

    print("\n" + "=" * 60)
    print("SENTINEL-2 SEARCH RESULTS")
    print("=" * 60)

    if not results:
        print("No suitable satellite images found.")
        print("Try increasing the search period or cloud threshold.")
        return

    print("Number of suitable images:", len(results))

    for index, image in enumerate(results[:10], start=1):

        print(f"\nIMAGE {index}")
        print("Product ID:", image["id"])
        print("Acquisition date:", image["datetime"])
        print("Cloud coverage:", image["cloud_cover"], "%")


# =====================================================
# 4. INSPECT ASSETS OF THE BEST IMAGE
# =====================================================

def inspect_best_image(results):

    if not results:
        return

    best_image = results[0]

    print("\n" + "=" * 60)
    print("BEST IMAGE - AVAILABLE ASSETS")
    print("=" * 60)

    print("Product ID:", best_image["id"])
    print("Acquisition date:", best_image["datetime"])
    print("Cloud coverage:", best_image["cloud_cover"], "%")

    for asset_name, asset_info in best_image["assets"].items():

        print("\nAsset:", asset_name)
        print("Title:", asset_info.get("title"))
        print("Type:", asset_info.get("type"))
        print("Roles:", asset_info.get("roles"))
        print("URL:", asset_info.get("href"))

    print("\nPRODUCT LINKS")

    for link in best_image["links"]:

        print("\nRelation:", link.get("rel"))
        print("Title:", link.get("title"))
        print("URL:", link.get("href"))
