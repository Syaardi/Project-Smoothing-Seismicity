import matplotlib.pyplot as plt
from matplotlib.widgets import RectangleSelector
import cartopy.crs as ccrs
import cartopy.feature as cfeature

def pilih_area_klik():
    fig = plt.figure(figsize=(10, 6))
    ax = plt.axes(projection=ccrs.PlateCarree())
    ax.set_global()
    ax.coastlines()
    ax.add_feature(cfeature.BORDERS, linewidth=0.5)
    ax.add_feature(cfeature.LAND, facecolor="#f4f4f4")
    ax.add_feature(cfeature.OCEAN, facecolor="#dceefe")
    ax.set_title("Klik dan drag untuk menentukan area analisis")

    bounds = {}

    def onselect(eclick, erelease):
        x1, y1 = eclick.xdata, eclick.ydata
        x2, y2 = erelease.xdata, erelease.ydata
        bounds['lon_min'], bounds['lon_max'] = sorted([x1, x2])
        bounds['lat_min'], bounds['lat_max'] = sorted([y1, y2])
        plt.close()

    toggle_selector = RectangleSelector(
        ax,
        onselect,
        useblit=True,
        button=[1],  # klik kiri
        minspanx=1,
        minspany=1,
        spancoords='data',
        interactive=True,
        props=dict(facecolor='red', edgecolor='black', alpha=0.3, fill=True)
    )

    plt.tight_layout()
    plt.show()

    if bounds:
        return bounds['lat_min'], bounds['lat_max'], bounds['lon_min'], bounds['lon_max']
    else:
        return None