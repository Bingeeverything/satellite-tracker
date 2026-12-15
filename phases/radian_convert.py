import numpy as np


def radian_converter(ra_deg, dec_deg, roll_deg):
    """
    Im taking the r to the stars as infinity so 1, since they are very far away and my sensor just knows thatt they are far far away, and my camera is a pinhole camera  so im just getting the coords and nothing else
    """

    ra_rad = np.radians(ra_deg)
    dec_rad = np.radians(dec_deg)
    roll_deg = np.radians(roll_deg)

    return (ra_deg, dec_deg, roll_deg)