import json
from datetime import datetime, timedelta
import cv2
import numpy as np
from skyfield.api import EarthSatellite, load, wgs84
from .radian_convert import celestial_to_cartesian


def satellite_locator(height, width, epoch_range, SubSecDateTimeOriginal, lat, lon, rotation_vector, translation_vector, K, dist_coeffs, exposure = 30):
    #Time Setup
    ts = load.timescale()
    bluffton = wgs84.latlon(lat, lon)
    time_string = SubSecDateTimeOriginal
    iso_string = time_string.replace(":", "-", 2)
    dt = datetime.fromisoformat(iso_string)
    dt_end = dt + timedelta(seconds = exposure)
    t = ts.from_datetime(dt)
    t_end = ts.from_datetime(dt_end)

    print("Current UTC:", t.utc_datetime())
    print(f"dt",{dt})
    print(f"sub sec time",{SubSecDateTimeOriginal})

    name = f"{epoch_range}.json"

    # Bypass the URL download entirely and open the local historical file
    with open(name, 'r') as f:
        data = json.load(f)

    # Create EarthSatellite objects
    sats = [EarthSatellite.from_omm(ts, fields) for fields in data]
    satellites_dict = {}
    for sat in sats:
        satellites_dict[sat.model.satnum] = sat
    sats = list(satellites_dict.values())
    visible_satellites = {}

    #using a z cam > 0 filter using rodrigues
    R , _ = cv2.Rodrigues(rotation_vector)
    skipped = 0

    for sat in sats[:]:
        difference = sat - bluffton
        topocentric = difference.at(t)
        topocentric_end = difference.at(t_end)
        alt, az, _ = topocentric.altaz()
        ra, dec, distance = topocentric.radec()
        ra_end, dec_end, distance = topocentric_end.radec()
        ra_deg, ra_deg_end = ra.hours * 15, ra_end.hours * 15
        dec_deg, dec_deg_end = dec.degrees, dec_end.degrees

        X_start, Y_start, Z_start = celestial_to_cartesian(ra_deg, dec_deg)
        X_end, Y_end, Z_end = celestial_to_cartesian(ra_deg_end, dec_deg_end)

        z_cam_start = np.dot(R[2], [X_start, Y_start, Z_start])
        z_cam_end = np.dot(R[2], [X_end, Y_end, Z_end])

        if z_cam_start <= 0 or z_cam_end <= 0:
            skipped += 1
            continue

        packaged = np.array([
        [[X_start, Y_start, Z_start]],  # Row 0: The t (Start) coordinates
        [[X_end, Y_end, Z_end]]         # Row 1: The t_end (End) coordinates
    ], dtype=np.float32)

        projected, _ = cv2.projectPoints(packaged, rotation_vector, translation_vector, K, dist_coeffs)
        X_start, Y_start = projected[0, 0]  # The start pixels
        X_end, Y_end = projected[1, 0] #end pixels

            
        if (
        (0 <= X_start <= width and 0 <= Y_start <= height)
        or (0 <= X_end <= width and 0 <= Y_end <= height) ):
            if alt.degrees >= 0:
                visible_satellites[sat.name] = [X_start ,Y_start, X_end, Y_end]

    # To use it later:
    #for sat, coords in visible_satellites.items():
    #   print(f"{sat.name}: Alt={coords['alt'].degrees}, Az={coords['az'].degrees}")

    sats = list(visible_satellites.values())
    print('Loaded', len(sats), 'historical satellites')
    print("no of skipped lines are:", skipped)
    return visible_satellites

    