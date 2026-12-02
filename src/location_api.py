
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from src.location_search import (
    search_satellite_images,
    calculate_bounding_box,
    SEARCH_RADIUS_KM
)


app = FastAPI(title="WaterAI API")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
HTML_FILE = PROJECT_ROOT / "frontend" / "index.html"


class LocationRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy: float = Field(ge=0)


@app.get("/")
def home():

    return FileResponse(HTML_FILE)


@app.post("/api/location")
def receive_location(location: LocationRequest):

    latitude = location.latitude
    longitude = location.longitude

    print("\n" + "=" * 50)
    print("NEW USER LOCATION RECEIVED")
    print("=" * 50)

    print("Latitude:", latitude)
    print("Longitude:", longitude)
    print("GPS accuracy:", location.accuracy, "meters")

    try:

        bbox = calculate_bounding_box(
            latitude,
            longitude,
            SEARCH_RADIUS_KM
        )

        results = search_satellite_images(
            latitude=latitude,
            longitude=longitude,
            radius_km=SEARCH_RADIUS_KM
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError as error:
        raise HTTPException(
            status_code=502,
            detail=str(error)
        )

    # Send only the information needed by the frontend.
    images = [
        {
            "id": image["id"],
            "datetime": image["datetime"],
            "cloud_cover": image["cloud_cover"]
        }
        for image in results[:10]
    ]

    print("\nSuitable satellite images:", len(results))

    return {
        "message": "Location received and satellite search completed.",
        "latitude": latitude,
        "longitude": longitude,
        "accuracy": location.accuracy,
        "search_radius_km": SEARCH_RADIUS_KM,
        "bounding_box": bbox,
        "total_images": len(results),
        "images": images
    }
