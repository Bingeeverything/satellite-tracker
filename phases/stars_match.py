import math
import os
import numpy as np
import cv2
from phases import celestial_to_cartesian

# Patch for NumPy 2.0+ compatibility with tetra3
if not hasattr(np, "math"):
    np.math = math

from PIL import Image, ImageDraw
import tetra3

DB_PATH = os.path.abspath("tetra_database.npz")


def get_camera_pointing(image, fov_estimate, save_debug_overlay=True):
    t3 = tetra3.Tetra3(DB_PATH)

    if isinstance(image, np.ndarray):
        if image.dtype.kind == "f" and image.max() <= 1.0:
            image = (image * 255).clip(0, 255)
        pil_image = Image.fromarray(image.astype("uint8")).convert("L")
    else:
        pil_image = image.convert("L")

    width, height = pil_image.size
    image_size = (height, width)
    fov = float(fov_estimate) if fov_estimate is not None else None

    star_centroids = tetra3.get_centroids_from_image(
        image=pil_image,
        sigma=12.0,
        bg_sub_mode="local_median",
        downsample=1,
        min_area=5,
        max_area=250,
        binary_open=True,
    )

    print(f"Raw centroids extracted: {len(star_centroids)}")
    star_centroids = star_centroids[:80]

    if save_debug_overlay:
        debug_img = pil_image.convert("RGB")
        draw = ImageDraw.Draw(debug_img)
        for idx, (y, x) in enumerate(star_centroids):
            color = (255, 0, 0) if idx < 25 else (0, 255, 255)
            r = 50 if idx < 25 else 30
            draw.ellipse((x - r, y - r, x + r, y + r), outline=color, width=6)
        debug_img.save("debug_centroids.jpg")

    result = t3.solve_from_centroids(
        star_centroids=star_centroids,
        size=image_size,
        fov_estimate=fov,
        fov_max_error=10,
        pattern_checking_stars=25,
        match_radius=0.015,
        distortion=[-0.35, 0.05],
        return_matches=True,
        match_threshold=1e-9
    )

    print("FOV passed:", fov)
    print("Stars matched:", result.get("Matches"))

    return result