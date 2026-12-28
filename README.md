# VectorSky

A Python tool (work in progress) that takes long-exposure night-sky `.dng` photos from a smartphone, detects satellite streaks, plate solves the starfield offline, and matches those streaks against historical NORAD orbital data to figure out which satellite crossed the frame

Tested primarily on 16-bit Linear DNG captures from a Samsung Galaxy S24 Ultra (~76° horizontal FOV).

## How it works

1. **Read raw image & metadata** — Loads the `.dng` with `tifffile` (averaging RGB channels into grayscale and scaling with 99.9th-percentile clipping to keep hot pixels from crushing the contrast) and pulls timestamp, GPS, and FOV tags with `ExifTool`.
2. **Isolate streaks** — Subtracts a `151×151` Gaussian-blurred background using `cv2.subtract` to flatten out skyglow and the Milky Way without `uint8` underflow, thresholds the result, and extracts line segments with `cv2.HoughLinesP`.
3. **Plate-solve the sky locally** — Runs ESA's `tetra3` against a local Yale Bright Star Catalog (`bsc5`) database to estimate the camera's `(RA, Dec, Roll)` and effective FOV without uploading to Astrometry.net.
4. **Propagate historical orbits** — Downloads historical OMM/TLE data from Space-Track for the photo's ±1-day epoch window (cached locally), deduplicates by NORAD ID, and propagates satellite positions across the exposure window with `Skyfield` (SGP4).
5. **Project & match** — Builds the camera rotation matrix `R` and intrinsic matrix `K`, filters out satellites below the horizon (`alt >= 0`) and behind the lens (`z_cam > 0`), projects the remaining tracks with `cv2.projectPoints`, and scores them against detected Hough streaks using a bounding-box check and perpendicular point-to-line distance.

## Sample outputs (WIP)

| Streak detection (`Result Image.jpg`) | Star-check diagnostic (`star_check.jpg`) |
| :---: | :---: |
| ![Detected streaks](verified_overlay.jpg) | ![Star check overlay](star_check.jpg) |

* **`Result Image.jpg`** — Binary output after background subtraction and thresholding, showing the streaks isolated from the Milky Way and static stars before matching.
* **`star_check.jpg`** — Diagnostic overlay for checking whether `tetra3` and the OpenCV camera model (`R`, `K`, `dist_coeffs`) actually agree on fixed stars, completely separate from satellite timing or TLEs. Cyan rings mark detected stars (`matched_centroids`), yellow dots mark where those catalog stars project (`matched_stars`), and the white lines show the pixel error between them.
* **`verified_overlay.jpg`** *(generated on run)* — Full-frame overlay plotting predicted satellite tracks in red, Hough streaks in cyan, and matched streaks in green.

## Current status & known issues

The full pipeline runs end to end, but match accuracy is still being tuned:

* **Wide-angle distortion:** `tetra3` fits radial barrel distortion during plate solving, while `cv2.projectPoints` currently uses `dist_coeffs = 0`. On a ~76° smartphone lens this leaves ~150–350 px of residual error toward the edges (visible as the white lines in `star_check.jpg`).
* **False-positive plate solves:** High-resolution frames (`8160×6120`) still need tighter centroid filtering and `tetra3` thresholds so the solver doesn't settle on weak matches.
* **No Earth-shadow filter yet:** Satellites are filtered by horizon (`alt >= 0`) and camera direction (`z_cam > 0`), not whether they are sunlit or in eclipse.
* **Manual inputs:** `dng_path` is currently hardcoded in `main.py` and exposure duration is entered via `input()`.

## Setup

### Requirements
* Python 3.10+
* [ExifTool](https://exiftool.org/) installed locally
* A free [Space-Track.org](https://www.space-track.org/) account (for historical TLEs)

### Install

```bash
pip install numpy opencv-python tifffile pyexiftool skyfield spacetrack python-dotenv Pillow tetra3



(Note: tetra3 calls np.math, which was removed in NumPy 2.0; phases/stars_match.py currently includes a small compatibility patch for it.)

Environment variables

Create a .env file in the project root:



EXIFTOOL_PATH="path/to/exiftool"
SPACETRACK_EMAIL="your_email@example.com"
SPACETRACK_PASSWORD="your_password"




Run

Drop a .dng file into images/, point dng_path in main.py to it, and run:

python main.py


The first run builds tetra_database.npz and caches the Space-Track catalog for the image's date range.

VectorSky/
├── main.py                        # Main script, streak detection, projection & matching
├── phases/
│   ├── download_history.py        # Space-Track gp_history download & caching
│   ├── stars_match.py             # Local tetra3 plate-solving wrapper
│   └── time_earth_satellites.py   # TLE deduplication, Skyfield propagation & projection
├── assets/                        # Images embedded in this README
├── images/                        # Input .dng captures (gitignored)
└── devlog.md                      # Build notes and debugging log
