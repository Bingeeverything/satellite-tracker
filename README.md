# VectorSky — Automated Satellite Pass Correlator

An end-to-end astrophotography computer vision and orbital mechanics pipeline that detects satellite streaks in long-exposure smartphone RAW images and correlates them against historical NORAD orbital catalogs to identify the exact spacecraft crossing the frame.

---

## System Architecture (Phase 1 Pipeline)

1. **Radiometric Parsing & EXIF Extraction**
   * Parses uncompressed 16-bit Linear DNG files (Samsung Expert RAW) using `tifffile` without demosaicing artifacts.
   * Computes an unweighted radiometric RGB mean ($I = \frac{R+G+B}{3}$) to preserve total photon flux across all visible wavelengths, followed by 99.9th-percentile clipping to prevent hot pixels from compressing dynamic range.
   * Extracts millisecond-accurate capture timestamps (`SubSecDateTimeOriginal`), GPS coordinates, and optical Field of View (`FOV`) via `PyExifTool`.

2. **High-Pass Background Subtraction & ROI Masking**
   * Models low-frequency skyglow and Milky Way gradients using a large-kernel separable Gaussian blur (`151 × 151`) and removes them via OpenCV saturation subtraction (`cv2.subtract`) to avoid `uint8` integer underflow[cite: 5].
   * Applies in-place NumPy slice masking to suppress foreground horizon clutter (buildings/trees) while preserving the native `4000 × 3000` sensor coordinate grid[cite: 5].

3. **Streak Segmentation**
   * Isolates linear orbital tracks from static point-source stars using the Probabilistic Hough Line Transform (`cv2.HoughLinesP`), outputting terminal pixel vectors `[((x1, y1), (x2, y2)), ...]`[cite: 5, 8].

4. **Orbital Propagation & Ephemeris Filtering**
   * Queries historical Orbit Mean-Elements Message (OMM) JSON payloads from Space-Track (`gp_history`) bounded to the capture epoch window and caches results locally to comply with API rate limits[cite: 5].
   * Deduplicates multi-epoch TLE updates in $O(N)$ time by NORAD catalog ID (`satnum`) and propagates topocentric positions (`Altitude`, `Azimuth`, `Range`) using **Skyfield** and the **SGP4** perturbation model[cite: 5].

5. **Projective Geometric Correlator**
   * Constructs a pinhole camera intrinsic matrix ($K$) from sensor resolution and horizontal FOV, pairs it with extrinsic camera attitude (plate-solved WCS / `cv2.solvePnP`), and projects 3D topocentric satellite trajectories onto the 2D sensor plane (`cv2.projectPoints`)[cite: 5].
   * Matches detected Hough streaks against predicted orbital paths using bounding-box gating and perpendicular point-to-line Euclidean error scoring, rendering an annotated verification overlay (`verified_overlay.jpg`)[cite: 5].

---

## Hardware & Acquisition Profile

* **Camera:** Samsung Galaxy S24 Ultra (Expert RAW — Astrophoto Mode)
* **Sensor Resolution:** `4000 × 3000` (12 MP, 16-bit Linear DNG)[cite: 5]
* **Optics:** 23 mm (35mm equivalent), `76.09°` Horizontal FOV[cite: 5]
* **Typical Exposure:** 12-minute stacked computational tracking[cite: 5]

---

## Project Structure

```text
VectorSky/
├── main.py                        # Pipeline orchestrator & geometric correlator
├── phases/
│   ├── download_history.py        # Space-Track gp_history API client & local caching
│   ├── time_earth_satellites.py   # OMM deduplication & Skyfield SGP4 propagation
│   └── plate_solver.py            # Astrometry.net blind plate-solving wrapper
├── images/                        # Input .dng captures
├── .env                           # Local credentials & binary paths (gitignored)
└── verified_overlay.jpg           # Annotated output verification image


Setup & Installation
1. Prerequisites
Python 3.10+

ExifTool installed locally on your system

Free API accounts for Space-Track.org and Astrometry.net[cite: 5]

2. Install Python Dependencies
Bash
pip install numpy opencv-python tifffile pyexiftool skyfield spacetrack astroquery python-dotenv astropy
3. Configure Environment Variables
Create a .env file in the repository root[cite: 5]:

Code snippet
EXIFTOOL_PATH="path/to/exiftool"
SPACETRACK_EMAIL="your_email@example.com"
SPACETRACK_PASSWORD="your_password"
ASTROMETRY_API_KEY="your_astrometry_api_key"
Usage
Place a .dng capture in images/, update dng_path in main.py, and run:

Bash
python main.py
The script will cache the historical orbital catalog (historical_active.json), correlate detected streaks against visible satellites, print matched NORAD designations with pixel coordinates, and export verified_overlay.jpg[cite: 5].

Roadmap

Phase 1 (Complete): End-to-end Python prototype for long-exposure streak detection and SGP4 catalog correlation[cite: 5, 7].

Phase 2 (Planned): Port the vision pipeline to C++ for high-speed rapid-burst imagery to extract millisecond radiometric light curves and estimate the tumble rate and cross-section of uncooperative space debris[cite: 5, 7].