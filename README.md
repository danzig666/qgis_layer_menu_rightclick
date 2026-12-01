# Right Click Layer Details (QGIS plugin)

Adds handy entries to the right-click (context) menu of every layer in the QGIS **Layers** panel:

| Menu entry | What it does |
|---|---|
| **Copy Layer ID** | Copies the layer's internal ID to the clipboard. |
| **Copy Layer Data Source** | Copies the layer's data source URI to the clipboard. |
| **Paste Layer Data Source…** | Points the layer at a new data source (pre-filled from the clipboard), keeping its name, style and CRS. |
| **Load QML Style…** | Applies a `.qml` style file to the layer. |
| **Reload Layer** | Re-opens the layer from its data source to pick up external changes (including schema changes). |

Works with vector, raster, mesh, vector tile and point cloud layers. QGIS 3.16 or newer, including QGIS 4 (Qt6).

## Installation

1. Download `qgis_layer_menu_rightclick.zip` from the [latest release](https://github.com/danzig666/qgis_layer_menu_rightclick/releases/latest).
2. In QGIS: **Plugins → Manage and Install Plugins… → Install from ZIP**, choose the file and click **Install Plugin**.

## Tips

- To repair a broken layer: copy the data source of a working layer (or type a path), then use **Paste Layer Data Source…** on the broken one.
- File and virtual layers are switched to the `ogr` / `gdal` / `virtual` provider as appropriate; database and web layers (PostGIS, WMS, …) keep their current provider.

## License

GPL-2.0 — see [LICENSE](LICENSE).
