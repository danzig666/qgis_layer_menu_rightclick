"""Right Click Layer Details - QGIS plugin entry point."""


def classFactory(iface):  # noqa: N802 (QGIS API name)
    from .layer_menu import LayerDetailsPlugin

    return LayerDetailsPlugin(iface)
