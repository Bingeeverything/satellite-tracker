import os
from datetime import datetime, timedelta
import cv2
import exiftool
import numpy as np
import tifffile
from dotenv import load_dotenv
import sys

from phases import (
    radian_converter,
    download_historical_data,
    point_to_line_distance,
    satellite_locator,
    get_camera_pointing,
    database_generate,
    celestial_to_cartesian
    )

#Load variables from the .env file
load_dotenv()

#created a env file to store my exiftool file location
exiftool_path = os.getenv("EXIFTOOL_PATH", "exiftool")
dng_path = "images/28dec1.dng"

# Master dictionary to hold data for all files
all_image_data = {}
file_paths = [dng_path]

with exiftool.ExifToolHelper(executable=exiftool_path) as et:
    for d in et.get_metadata(dng_path):
        for k, v in d.items():
            print(f"Dict: {k} = {v}")

with exiftool.ExifToolHelper(executable=exiftool_path) as et:
    for d in et.get_tags(file_paths, tags=["SubSecDateTimeOriginal", "GPSAltitude", "GPSPosition", "PreviewImageStart", "PreviewImageLength","FOV", "ImageSize"]):
        current_file = d.get("SourceFile")
        
        # Clean the prefixes for this specific file's tags
        clean_data = {k.split(":")[-1]: v for k, v in d.items() if k != "SourceFile"}
        all_image_data[current_file] = clean_data

###checking if the GPS Position exists in the data
image_data = all_image_data.get(dng_path, {})
has_gps = "GPSAltitude" in image_data and "GPSPosition" in image_data

#calculating the time frame for the image when it was clicked    
timerange = image_data.get("SubSecDateTimeOriginal")
timerange = timerange.split(" ")[0]
base_date = datetime.strptime(timerange, "%Y:%m:%d")
date_before = base_date - timedelta(days = 1)
date_before = date_before.strftime("%Y-%m-%d")
date_after = base_date + timedelta(days = 1)
date_after = date_after.strftime("%Y-%m-%d")
epoch_range = f"{date_before}--{date_after}"
print(epoch_range)
print(image_data)

Width, Length = image_data.get("ImageSize", "0 0").split()
Length = int(Length)
Width = int(Width)

if __name__ == "__main__":
    history_file = f"{epoch_range}.json"
    if not os.path.exists(history_file):
        print("Historical data not found locally. Initiating download...")
        download_historical_data(epoch_range)
    else:
        print("Historical data found locally. Bypassing API download.")
    DB_PATH = os.path.abspath("tetra_database.npz")
    if not os.path.exists(DB_PATH):
        database = database_generate()
    else:
        print("Tetra Database found, skipping new database generation")


    if has_gps:
        user_gps = image_data.get("GPSPosition")
        user_alt = image_data.get("GPSAltitude")
        print(f"GPS data found for {dng_path}")
    else:
        print(f"Missing GPS data for {dng_path}!")
        # Prompt user for manual input
        try:
            user_gps = input("Enter Latitude Longitude (e.g., -37.8488 43.6432): ")
            user_alt = input("Enter Altitude in metres (e.g., 50): ")
        except ValueError:
            print("Invalid numerical input. Aborting.")
            exit(1)

        # Write the new coordinates to the DNG file
        print(f"Writing GPS data to {dng_path}...")
        with exiftool.ExifToolHelper(executable=exiftool_path) as et:
            et.set_tags(
                [dng_path],
                tags={
                    "GPSPosition": user_gps,
                    "GPSAltitude": user_alt,
                },
                params=["-overwrite_original"]
            )

    all_image_data[dng_path]["GPSPosition"] = user_gps
    all_image_data[dng_path]["GPSAltitude"] = user_alt
    print(user_gps)
    print(user_alt)

    #using tifffile to read the image, and then we open the image and get the mean
    image =  tifffile.imread(dng_path)

    #doing an arithmetic mean of the np array, so its now a 2d greyscale array
    greyscale_image =  np.mean(image, axis= (2))

    #dividing every pixel from the 99.9th place, so its kind of a median and not an outlier
    max_pixel = np.percentile(greyscale_image, 99.9)

    #making every pixel bigger than 255 to be m,ax 255
    clipping = np.clip(greyscale_image, 0, max_pixel)
    scaled_image = ((clipping / max_pixel) * 255).astype('uint8')
    cv2.imwrite("scaled_image.jpg", scaled_image)

    #blurring the image, and then subtracting the blur from the original image to leave just the trails
    blurred = cv2.GaussianBlur(scaled_image, (151,151), 0)
    signal = cv2.subtract(scaled_image, blurred)

    #Noise-adaptive cutoff instead of hardcoded 6
    #measure background sky noise to automatically set a brightness cutoff that hides grain and keeps only bright trails
    # med = background level, sigma = noise spread, and 4 = how strict the filter is
    pos = signal[signal > 0]
    med = int(np.median(pos))
    mad = np.median(np.abs(pos.astype(np.int16) - med))
    sigma = 1.4826 * mad

    cutoff = max(6, med + 4 * sigma)
    _, thresh_img = cv2.threshold(signal, cutoff, 255, cv2.THRESH_BINARY)



    # Detect points that form a line
    """IF some buildiing here, hide it with this"""
    # thresh_img[0:1010, 0:1310] = 0
    # thresh_img[2450:3000, 0:1200] = 0
    
    lines = cv2.HoughLinesP(
    thresh_img,
    rho=1,
    theta=np.pi / 180,
    threshold=105,       #require denser pixel support along the line
    minLineLength=150,   
    maxLineGap=12    
    )



    #coordinates
    coordinates = []

    # Draw lines on the image
    if lines is not None:
        print(f"Success! Found {len(lines)} streaks.")
        for line in lines:
            x1, y1, x2, y2 = line.ravel()
            coordinates.append(((x1, y1), (x2, y2)))
            # Draw a bold white line (255) on the black background
            cv2.line(thresh_img, (x1, y1), (x2, y2), 255, 3)
    else:
        print("Warning: No lines met the length requirement. The sky mask remains clear.")

    # Save result as a clean black-and-white binary image
    cv2.imwrite("Result Image.jpg", thresh_img)

    FOV = image_data.get("FOV")
    header = get_camera_pointing(signal, FOV)
    print(header)
    #now need to check if RA and others are not none, and this is for my camera, different from what we get in phases\time_earth_satellites.py  
    if header.get("RA") is None:
        sys.exit("No Right Ascension found, try again")

    FOV = header.get("FOV")
    RA = header.get("RA")
    Dec = header.get("Dec")
    Roll = header.get("Roll")

    RA, Dec, Roll = radian_converter(RA, Dec, Roll)

    # 1. Forward arrow: where the center pixel points in 3D sky coordinates
    z_cam = np.array([
        np.cos(Dec) * np.cos(RA),
        np.cos(Dec) * np.sin(RA),
        np.sin(Dec),
    ], dtype=np.float32)

    # 2. Flat reference arrows tangent to the sky at (RA, Dec)
    east = np.array([-np.sin(RA), np.cos(RA), 0.0], dtype=np.float32)
    north = np.cross(z_cam, east)

    # 3. Spin those arrows by Roll to match sensor Right (+X) and Down (+Y)
    x_cam = -np.cos(Roll) * east - np.sin(Roll) * north
    y_cam = np.sin(Roll) * east - np.cos(Roll) * north

    # 4. Pack the 3 arrows as rows of the 3x3 rotation matrix R
    R = np.vstack([x_cam, y_cam, z_cam]).astype(np.float32)
    print("det(R):", np.linalg.det(R))  # Sanity check: should be ~1.0 (not -1.0)

    # 5. Compress R into the 3x1 vector OpenCV expects, with zero position shift
    rotation_vector, _ = cv2.Rodrigues(R)
    translation_vector = np.zeros((3, 1), dtype=np.float32)
    
    # 6. Lens Distortion (Assuming a perfect pinhole camera)
    k1 = +header["distortion"]
    dist_coeffs = np.array([[k1], [0.0], [0.0], [0.0]], dtype=np.float32)
    print("dist coeff are", dist_coeffs)


    #the tangent fx and fy maths
    #also coverting fov to radians, which will give real focal length
    #4000 is the width of the image and cy and cy take their center points
    fx = fy = Width / (2 * np.tan(np.radians(FOV)/ 2))
    cy = Length / 2
    cx = Width / 2

    K = np.array([
    [fx, 0, cx],
    [0, fy, cy],
    [0, 0, 1]
    ], dtype=np.float32)
    
    exposure = input("please enter exposure in seconds: ")
    exposure = float(exposure)

        # Check if the DNG data exists in your master dictionary
    if dng_path in all_image_data:
        # Safely pull the keys from your existing dictionary structure
        SubSecDateTimeOriginal = all_image_data[dng_path].get("SubSecDateTimeOriginal")
        GPSPosition = all_image_data[dng_path].get("GPSPosition")

        # Verify both values were successfully extracted before processing
        if GPSPosition and SubSecDateTimeOriginal:
            # ExifTool separates Composite:GPSPosition using space
            lat, lon = GPSPosition.split(" ")
            lat = float(lat)
            lon = float(lon)
            # Execute your satellite timing function
            visible_satellites = satellite_locator(Length, Width, epoch_range, SubSecDateTimeOriginal, 
                                                               lat, 
                                                               lon, 
                                                               rotation_vector=rotation_vector,
                                                               translation_vector=translation_vector,
                                                               K=K,
                                                               dist_coeffs=dist_coeffs,
                                                               exposure = exposure)

        else:
            print("Error: Missing required GPSPosition or SubSecDateTimeOriginal tags.")
    else:
        print(f"Error: No metadata found for {dng_path}")


    final_list = {}

    for coord in coordinates:
        (x0_start, y0_start), (x0_end, y0_end) = (tuple(map(int, pt)) for pt in coord)
        best_sat = None
        lowest_error = 100.0
        M = 10
        for satellit in visible_satellites.items():
            (sat_name, [X_start, Y_start, X_end, Y_end]) = satellit
            X_min = min(X_start, X_end)
            X_max = max(X_start, X_end)
            Y_min = min(Y_start, Y_end)
            Y_max = max(Y_start, Y_end)

            if all([
                X_min - M <= x0_start <= X_max + M,
                Y_min - M <= y0_start <= Y_max + M,
                X_min - M <= x0_end <= X_max + M,
                Y_min - M <= y0_end <= Y_max + M,
                ]):

                """angle difference check
                ompute the angle of the Hough segment and the angle of the predicted satellite track
                and skip any candidate whose direction differs by more than ~5°–10° (remembering a line segment can point either forward or backward by 180°). 
                That stops a random star trail or crossing streak from ever matching a passing red line
                """
                hough_streak = np.degrees(np.arctan2(y0_end - y0_start, x0_end - x0_start))
                predicted_path = np.degrees(np.arctan2(Y_end - Y_start, X_end - X_start))

                raw_diff = (abs(hough_streak - predicted_path) % 180)
                folded_gap = min(raw_diff, 180.0 - raw_diff)
                if folded_gap > 10:
                    continue

                first_points = point_to_line_distance(x0_start, y0_start, X_start, Y_start, X_end, Y_end)
                second_points = point_to_line_distance(x0_end, y0_end, X_start, Y_start, X_end, Y_end)

                error_score = (first_points + second_points) / 2
                if error_score < lowest_error:
                    lowest_error = error_score
                    best_sat = sat_name

        if best_sat is not None:
            final_list.setdefault(best_sat, []).append(((x0_start, y0_start), (x0_end, y0_end)))
            print(best_sat, round(lowest_error, 2), (x0_start, y0_start), (x0_end, y0_end))

        else:
            pass

    print(final_list.items())
    final_image = cv2.cvtColor(scaled_image, cv2.COLOR_GRAY2BGR)

    for best_sata, segments in final_list.items():
        for seg in segments:
            cv2.line(final_image, seg[0], seg[1], (0, 255, 0), 3)
            print(f"Streak Detected from Pixel {seg[0]} to {seg[1]} matches the trajectory of satellite {best_sata}")
            
        first_seg = segments[0]
        text_pos = (first_seg[0][0] + 10, max(20, first_seg[0][1] - 10))

        cv2.putText(
            img=final_image,
            text=str(best_sata),
            org=text_pos,
            fontFace=cv2.FONT_HERSHEY_SIMPLEX,
            fontScale=0.7,
            color=(0, 255, 0),
            thickness=2,
            lineType=cv2.LINE_AA
        )

    star_check = final_image.copy()
    for [y,x], (ra_deg, dec_deg, _) in zip(header["matched_centroids"], header["matched_stars"]):
        cv2.circle(star_check,(int(x), int(y)), 50, (255, 255, 0), 5)
        X,Y,Z = celestial_to_cartesian(ra_deg, dec_deg)
        packaged = np.array([[[X, Y, Z]]],  dtype=np.float32)
        projected, _  = cv2.projectPoints(packaged, rotation_vector, translation_vector, K, dist_coeffs)
        px, py = projected[0, 0]
        cv2.circle(star_check, (int(px), int(py)), 20, (0, 255, 255), -1)
        cv2.line(star_check, (int(x), int(y)), (int(px), int(py)), (255, 255, 255), 3)

        print(int(x), int(y), int(px), int(py))

    cv2.imwrite("star_check.jpg", star_check)   

    for sat_name, [X_start, Y_start, X_end, Y_end] in visible_satellites.items():
        pt1 = (int(X_start), int(Y_start))
        pt2 = (int(X_end), int(Y_end))
        cv2.line(final_image, pt1, pt2, (0, 0, 255), 2)
        cv2.circle(final_image, pt1, 6, (0, 0, 255), -1)

    # Layer 2: All detected Hough streaks (Cyan)
    for coord in coordinates:
        (x0_start, y0_start), (x0_end, y0_end) = (tuple(map(int, pt)) for pt in coord)
        cv2.line(final_image, (x0_start, y0_start), (x0_end, y0_end), (255, 255, 0), 4)
    
    cv2.imwrite("verified_overlay.jpg", final_image)
