import pandas as pd
import numpy as np
import math
import os
from pyproj import Transformer
import logging
import datetime
from math import exp

# === KONFIGURASI LOGGING ===
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("smoothing_log.txt", mode="w"),
        logging.StreamHandler()
    ]
)

def load_and_clean_data(filepath):
    ext = os.path.splitext(filepath)[1].lower()

    if ext == ".xlsx":
        df = pd.read_excel(filepath)
    elif ext == ".csv":
        df = pd.read_csv(filepath)
    elif ext == ".dat":
        df = pd.read_csv(filepath, sep=r"\s+|,|;", engine="python")
    else:
        raise ValueError("Format file tidak dikenali.")

    expected_cols = ["Tahun", "Latitude", "Longitude", "Magnitudo", "Kedalaman"]
    if list(df.columns) != expected_cols:
        raise ValueError(f"❌ Kolom harus tepat dan urut:\n{', '.join(expected_cols)}")

    errors = []
    if not pd.api.types.is_numeric_dtype(df["Tahun"]):
        errors.append("🛑 Kolom 'Tahun' harus berupa angka")
    if not df["Latitude"].between(-90, 90).all():
        errors.append("🛑 Nilai 'Latitude' harus di antara -90 s.d. 90")
    if not df["Longitude"].between(-180, 180).all():
        errors.append("🛑 Nilai 'Longitude' harus di antara -180 s.d. 180")
    if not pd.api.types.is_numeric_dtype(df["Magnitudo"]) or (df["Magnitudo"] <= 0).any():
        errors.append("🛑 Kolom 'Magnitudo' harus angka positif")
    if not pd.api.types.is_numeric_dtype(df["Kedalaman"]) or (df["Kedalaman"] < 0).any():
        errors.append("🛑 Kolom 'Kedalaman' harus >= 0")

    if errors:
        raise ValueError("⛔ Format isi kolom tidak sesuai:\n" + "\n".join(errors))

    return df.dropna(subset=expected_cols)

def filter_by_area(df, area_dict):
    return df[
        (df['Latitude'] >= area_dict['lat_min']) &
        (df['Latitude'] <= area_dict['lat_max']) &
        (df['Longitude'] >= area_dict['lon_min']) &
        (df['Longitude'] <= area_dict['lon_max'])
    ]

def filter_by_depth(df, min_depth, max_depth):
    return df[(df['Kedalaman'] >= min_depth) & (df['Kedalaman'] <= max_depth)]

def calculate_tf(data_input, log_func=None):
    exp1_sum = 0
    exp2_sum = 0

    for entry in data_input:
        mc = entry['Mc']
        b = entry['b']
        start, _ = entry['periode']
        T = 2024 - start + 1
        beta = b * math.log(10)
        exp1 = math.exp(-beta * mc)
        exp2 = exp1 * T
        exp1_sum += exp1
        exp2_sum += exp2

        msg = f"🔍 Entry: Mc={mc}, b={b}, Periode={entry['periode']}, β={beta:.5f}, Exp1={exp1:.5f}, Exp2={exp2:.5f}"
        logging.info(msg)
        if log_func:
            log_func(msg)

    tf = exp2_sum / exp1_sum if exp1_sum != 0 else 0
    final_msg = f"📈 Nilai TF dihitung: {tf:.5f}"
    logging.info(final_msg)
    if log_func:
        log_func(final_msg)

    return tf

def generate_grid_centers(lat_grid, lon_grid):
    transformer = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
    centers = []
    for i in range(len(lat_grid) - 1):
        for j in range(len(lon_grid) - 1):
            lat_c = (lat_grid[i] + lat_grid[i+1]) / 2
            lon_c = (lon_grid[j] + lon_grid[j+1]) / 2
            x, y = transformer.transform(lon_c, lat_c)
            centers.append((x / 1000, y / 1000))  # dalam km
    return centers

def compute_grid_z(df_filtered, lat_grid, lon_grid, tf_value, log_func=None):
    grid_z = np.zeros((len(lat_grid) - 1, len(lon_grid) - 1))
    for i in range(len(lat_grid) - 1):
        for j in range(len(lon_grid) - 1):
            lat_min = lat_grid[i]
            lat_max = lat_grid[i + 1]
            lon_min = lon_grid[j]
            lon_max = lon_grid[j + 1]

            mask = (
                (df_filtered["Latitude"] >= lat_min) & (df_filtered["Latitude"] < lat_max) &
                (df_filtered["Longitude"] >= lon_min) & (df_filtered["Longitude"] < lon_max)
            )
            count = mask.sum()
            if count > 0:
                grid_value = count * tf_value
                grid_z[i, j] = grid_value
                msg = (
                    f"🌐 Grid ({i}, {j}) | Lat: {lat_min:.2f}-{lat_max:.2f}, "
                    f"Lon: {lon_min:.2f}-{lon_max:.2f} | Count: {count}, TF: {tf_value:.5f}, GridZ: {grid_value:.5f}"
                )
            else:
                msg = (
                    f"📭 Grid ({i}, {j}) | Lat: {lat_min:.2f}-{lat_max:.2f}, "
                    f"Lon: {lon_min:.2f}-{lon_max:.2f} | Tidak ada data gempa"
                )

            logging.info(msg)
            if log_func:
                log_func(msg)

    return grid_z

def perform_smoothing(grid_centers_km, grid_z_values, bandwidth_list, log_func=None):
    logging.info(f"🚀 Mulai smoothing untuk bandwidth: {bandwidth_list}")
    results = {}

    for band in bandwidth_list:
        L = 3
        max_dist = band * L
        logging.info(f"➡️ Bandwidth {band} km | Radius max: {max_dist} km")

        smoothed = []
        for idx_center, (xc, yc) in enumerate(grid_centers_km):
            weights = []
            values = []

            for idx_other, (xo, yo) in enumerate(grid_centers_km):
                dist = np.sqrt((xc - xo)**2 + (yc - yo)**2)
                if dist <= max_dist:
                    w = exp(-dist**2 / band**2)
                    weights.append(w)
                    values.append(grid_z_values[idx_other])

            value = np.dot(weights, values) / sum(weights) if weights else 0
            smoothed.append(value)

            msg = f"{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S,%f')[:-3]} - Band {band} - Grid ke-{idx_center+1}: Smoothing Value: {value:.5f}"
            logging.info(msg)
            if log_func:
                log_func(msg)

        results[band] = smoothed
        logging.info(f"✅ Smoothing selesai untuk bandwidth {band} km")

    logging.info("📦 Semua smoothing selesai.")
    return results