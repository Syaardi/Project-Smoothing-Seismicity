import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import numpy as np

def tampilkan_peta_cartopy(grid_latlon, smoothed_values, bandwidth):
    lons = [lon for lon, lat in grid_latlon]
    lats = [lat for lon, lat in grid_latlon]

    # Ubah list menjadi matriks grid
    n_cols = len(set(lons))
    n_rows = len(set(lats))

    # Urutkan koordinat untuk konsistensi
    lon_sorted = sorted(list(set(lons)))
    lat_sorted = sorted(list(set(lats)), reverse=True)  

    smoothing_matrix = np.array(smoothed_values).reshape((n_rows, n_cols))
    smoothing_matrix_flipped = np.flipud(smoothing_matrix)
    smoothing_log = np.log10(smoothing_matrix_flipped + 1)

    # Meshgrid buat plotting
    lon_grid, lat_grid = np.meshgrid(lon_sorted, lat_sorted)

    fig, ax = plt.subplots(subplot_kw={'projection': ccrs.PlateCarree()}, figsize=(14, 10))
    ax.set_extent([min(lons), max(lons), min(lats), max(lats)], crs=ccrs.PlateCarree())

    # Tambahkan fitur peta
    ax.add_feature(cfeature.LAND, edgecolor='black', facecolor='lightgray', zorder=1)
    ax.add_feature(cfeature.COASTLINE, edgecolor='black', linewidth=0.8, zorder=2)
    ax.add_feature(cfeature.BORDERS, linestyle=':', linewidth=0.6, zorder=2)

    # Kontur smoothing
    contour = ax.contourf(
        lon_grid, lat_grid, smoothing_log,
        levels=6, cmap='viridis', alpha=0.75,
        transform=ccrs.PlateCarree(), zorder=3
    )

    # Colorbar
    cbar = plt.colorbar(contour, ax=ax, orientation='horizontal', pad=0.05, shrink=0.8)
    cbar.set_label('Scale bar', fontsize=11)
    cbar.ax.text(-0.05, 0.5, 'Rendah', va='center', ha='right', transform=cbar.ax.transAxes, fontsize=10)
    cbar.ax.text(1.05, 0.5, 'Tinggi', va='center', ha='left', transform=cbar.ax.transAxes, fontsize=10)

    ax.gridlines(draw_labels=True, linewidth=0.5, color='gray', alpha=0.5, linestyle='--')
    plt.title(f'Peta Hasil Smoothing - Bandwidth {bandwidth} km', fontsize=16)
    plt.tight_layout()
    plt.show()
