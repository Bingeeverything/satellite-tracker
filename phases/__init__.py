import math
import numpy as np

# Patch NumPy 2.0+ so legacy libraries like tetra3 can still access np.math
if not hasattr(np, "math"):
    np.math = math

from .radian_convert import radian_converter, celestial_to_cartesian
from .time_earth_satellites import satellite_locator
from .download_history import download_historical_data
from .stars_match import get_camera_pointing
from .distance_calculate import point_to_line_distance
from .database_generator import database_generate