
import os
from pathlib import Path
from urllib.parse import quote

import requests
from dotenv import load_dotenv


# ==========================================
# WATERAI - SENTINEL-2 BAND DOWNLOADER
# STEP 3: Download B03 and B08
# ==========================================

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv(ROOT_DIR / ".env")

USERNAME = os.getenv("CDSE_USERNAME")
PASSWORD = os.getenv("CDSE_PASSWORD")

PRODUCT_ID = "d6c6a119-8673-47a6-a1ca-5b89f33fce94"

TOKEN_URL = (
    "https://identity.dataspace.copernicus.eu/"
    "auth/realms/CDSE/protocol/openid-connect/token"
)

BASE_URL = (
    f"https://download.dataspace.copernicus.eu/"
    f"odata/v1/Products({PRODUCT_ID})/Nodes"
)


# ==========================================
# 1. Authentication
# ==========================================

def get_access_token():

    if not USERNAME or not PASSWORD:
        raise ValueError("Check CDSE_USERNAME and CDSE_PASSWORD in .env")

    payload = {
        "grant_type": "password",
        "client_id": "cdse-public",
        "username": USERNAME,
        "password": PASSWORD
    }

    response = requests.post(
        TOKEN_URL,
        data=payload,
        timeout=30
    )

    if response.status_code != 200:
        print("Authentication failed:", response.text)
        response.raise_for_status()

    token_data = response.json()

    print("Authentication successful!")
    print("Token type:", token_data.get("token_type"))

    return token_data["access_token"]


# ==========================================
# 2. Get folder contents
# ==========================================

def get_folder_contents(token, folder_path):

    url = BASE_URL

    for folder in folder_path:
        url += f"({quote(folder, safe='')})/Nodes"

    response = requests.get(
        url,
        headers={"Authorization": f"Bearer {token}"},
        timeout=60
    )

    response.raise_for_status()

    return response.json().get("result", [])


# ==========================================
# 3. Download one band
# ==========================================

def download_band(token, folder_path, filename):

    url = BASE_URL

    for folder in folder_path:
        url += f"({quote(folder, safe='')})/Nodes"

    url += f"({quote(filename, safe='')})/$value"

    destination = RAW_DIR / filename

    if destination.exists() and destination.stat().st_size > 0:
        print(f"\nAlready downloaded: {filename}")
        return

    headers = {
        "Authorization": f"Bearer {token}"
    }

    print(f"\nDownloading: {filename}")

    with requests.get(
        url,
        headers=headers,
        stream=True,
        timeout=(30, 300)
    ) as response:

        if response.status_code != 200:
            print("Download failed:", response.status_code)
            print(response.text[:1000])
            response.raise_for_status()

        total_size = int(response.headers.get("content-length", 0))
        downloaded = 0

        try:
            with open(destination, "wb") as file:

                for chunk in response.iter_content(
                    chunk_size=1024 * 1024
                ):

                    if chunk:
                        file.write(chunk)
                        downloaded += len(chunk)

                        if total_size:
                            percentage = downloaded / total_size * 100
                            print(
                                f"\rProgress: {percentage:.1f}%",
                                end=""
                            )

            print("\nDownload completed!")
            print(
                "Saved:",
                destination,
                f"({destination.stat().st_size / (1024**2):.2f} MB)"
            )

        except Exception:
            if destination.exists():
                destination.unlink()
            raise


# ==========================================
# 4. Find the required image bands
# ==========================================

def download_required_bands(token):

    print("\nSearching for Sentinel-2 folders...")

    response = requests.get(
        BASE_URL,
        headers={"Authorization": f"Bearer {token}"},
        timeout=60
    )

    response.raise_for_status()

    roots = response.json().get("result", [])

    if not roots:
        raise Exception("Product root not found.")

    root_name = roots[0]["Name"]

    print("Product:", root_name)

    product_path = [root_name]

    product_items = get_folder_contents(token, product_path)

    if not any(item.get("Name") == "GRANULE" for item in product_items):
        raise Exception("GRANULE folder not found.")

    granule_path = product_path + ["GRANULE"]

    granule_items = get_folder_contents(token, granule_path)

    if not granule_items:
        raise Exception("No tile found.")

    tile_name = granule_items[0]["Name"]

    print("Tile:", tile_name)

    tile_path = granule_path + [tile_name]

    tile_items = get_folder_contents(token, tile_path)

    if not any(item.get("Name") == "IMG_DATA" for item in tile_items):
        raise Exception("IMG_DATA folder not found.")

    img_path = tile_path + ["IMG_DATA"]

    image_folders = get_folder_contents(token, img_path)

    if not any(item.get("Name") == "R10m" for item in image_folders):
        raise Exception("R10m folder not found.")

    r10m_path = img_path + ["R10m"]

    band_items = get_folder_contents(token, r10m_path)

    print("\nAvailable 10-meter bands:")

    for item in band_items:
        print("-", item.get("Name"))

    required_bands = ["B03_10m.jp2", "B08_10m.jp2"]

    for suffix in required_bands:

        matching_band = next(
            (
                item for item in band_items
                if item.get("Name", "").endswith(suffix)
            ),
            None
        )

        if not matching_band:
            raise Exception(f"Band not found: {suffix}")

        download_band(
            token,
            r10m_path,
            matching_band["Name"]
        )


# ==========================================
# 5. Main
# ==========================================

if __name__ == "__main__":

    print("=" * 60)
    print("WATERAI - SENTINEL-2 BAND DOWNLOADER")
    print("=" * 60)

    try:
        token = get_access_token()
        download_required_bands(token)

        print("\n" + "=" * 60)
        print("DOWNLOAD PROCESS COMPLETED!")
        print("Files saved in:", RAW_DIR)
        print("=" * 60)

    except requests.exceptions.RequestException as error:
        print("\nConnection error:", error)

    except Exception as error:
        print("\nError:", error)
