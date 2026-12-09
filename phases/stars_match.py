import math
import numpy as np

# Patch for NumPy 2.0+ compatibility with tetra3
if not hasattr(np, "math"):
    np.math = math

from PIL import Image
import tetra3

def get_camera_pointing(image, fov_estimate):
    if isinstance(image, np.ndarray):
        pil_image = Image.fromarray(image.astype('uint8'))
    else:
        pil_image = image

    t3 = tetra3.Tetra3('tetra_database')
    fov = float(fov_estimate) if fov_estimate is not None else None

    result = t3.solve_from_image(
    pil_image,
    fov_estimate=float(fov_estimate) if fov_estimate else None,
    fov_max_error=15,
    downsample=2,
    max_area=300,
    distortion = [-0.2, 0.1])
    print("FOV passed:", fov)
    print("Centroids found:", len(result.get("centroids", [])))


    return result