import os
import tetra3

DB_PATH = os.path.abspath("tetra_database.npz")


def database_generate():
    t3 = tetra3.Tetra3(load_database=None)
    return t3.generate_database(
        min_fov=None,
        max_fov=80,
        star_max_magnitude=6.0,
        star_catalog="bsc5",
        pattern_stars_per_fov=10,
        verification_stars_per_fov=150,
        save_as=DB_PATH,
    )