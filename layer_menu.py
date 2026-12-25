"""Layer right-click menu actions: copy ID / data source, paste data source,
load a QML style and reload a layer."""

import os

from qgis.core import Qgis, QgsMapLayer, QgsSettings
from qgis.PyQt.QtWidgets import QAction, QApplication, QFileDialog, QInputDialog, QLineEdit

MESSAGE_TITLE = "Layer details"
SETTINGS_LAST_QML_DIR = "RightClickLayerDetails/lastQmlDir"

# Providers for which a pasted URI is interpreted as a plain file / virtual source.
FILE_LIKE_PROVIDERS = {"ogr", "gdal", "memory", "virtual"}


def _layer_types():
    """All layer types that get the menu entries, for QGIS 3.x and 4.x."""
    names = ("Vector", "Raster", "Mesh", "VectorTile", "PointCloud")
    scoped = getattr(Qgis, "LayerType", None)  # QGIS >= 3.30
    types = []
    for name in names:
        value = getattr(scoped, name, None) if scoped is not None else None
        if value is None:
            value = getattr(QgsMapLayer, name + "Layer", None)  # QGIS < 3.30
        if value is not None:
            types.append(value)
    return types


def _vector_type():
    scoped = getattr(Qgis, "LayerType", None)
    if scoped is not None and hasattr(scoped, "Vector"):
        return scoped.Vector
    return QgsMapLayer.VectorLayer


class LayerDetailsPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.actions = []

    # ------------------------------------------------------------------ setup

    def initGui(self):  # noqa: N802 (QGIS API name)
        entries = (
            ("Copy Layer ID", self.copy_layer_id),
            ("Copy Layer Data Source", self.copy_layer_source),
            ("Paste Layer Data Source…", self.paste_layer_source),
            ("Load QML Style…", self.load_qml_style),
            ("Reload Layer", self.reload_layer),
        )
        layer_types = _layer_types()
        for text, slot in entries:
            action = QAction(text, self.iface.mainWindow())
            action.triggered.connect(slot)
            for layer_type in layer_types:
                self.iface.addCustomActionForLayerType(action, "", layer_type, True)
            self.actions.append(action)

    def unload(self):
        for action in self.actions:
            self.iface.removeCustomActionForLayerType(action)
            action.deleteLater()
        self.actions = []

    # ---------------------------------------------------------------- helpers

    def _message(self, text, level=Qgis.MessageLevel.Info, duration=3):
        self.iface.messageBar().pushMessage(MESSAGE_TITLE, text, level=level, duration=duration)

    def _current_layer(self):
        layer = self.iface.layerTreeView().currentLayer()
        if layer is None:
            self._message("No layer selected", Qgis.MessageLevel.Warning)
        return layer

    def _refresh(self, layer):
        layer.triggerRepaint()
        self.iface.layerTreeView().refreshLayerSymbology(layer.id())

    # ---------------------------------------------------------------- actions

    def copy_layer_id(self):
        layer = self._current_layer()
        if layer is None:
            return
        QApplication.clipboard().setText(layer.id())
        self._message(f"Layer ID '{layer.id()}' copied to clipboard")

    def copy_layer_source(self):
        layer = self._current_layer()
        if layer is None:
            return
        source = layer.source()
        QApplication.clipboard().setText(source)
        # publicSource() hides passwords in the message bar.
        self._message(f"Data source '{layer.publicSource()}' copied to clipboard")

    def paste_layer_source(self):
        layer = self._current_layer()
        if layer is None:
            return

        if layer.type() == _vector_type() and layer.isEditable():
            # Pending edits would be written into the new data source on save.
            self._message("Save or cancel the layer edits first", Qgis.MessageLevel.Warning)
            return

        clipboard = QApplication.clipboard().text().strip()
        default = clipboard if clipboard and "\n" not in clipboard else layer.source()
        uri, ok = QInputDialog.getText(
            self.iface.mainWindow(),
            "Paste Layer Data Source",
            f"New data source URI for '{layer.name()}':",
            QLineEdit.EchoMode.Normal,
            default,
        )
        if not ok:
            return
        uri = uri.strip()
        if not uri:
            self._message("No data source given", Qgis.MessageLevel.Warning)
            return
        if uri.startswith("memory"):
            self._message("Memory layer sources are not supported", Qgis.MessageLevel.Warning)
            return

        current_provider = layer.providerType()
        if uri.startswith("?"):
            provider = "virtual"
        elif current_provider in FILE_LIKE_PROVIDERS:
            provider = "ogr" if layer.type() == _vector_type() else "gdal"
        else:
            # Database / web layers: assume the new URI is for the same provider.
            provider = current_provider

        crs = layer.crs()
        layer.setDataSource(uri, layer.name(), provider)
        if crs.isValid():
            layer.setCrs(crs)
        self._refresh(layer)

        if layer.isValid():
            self._message(f"'{layer.name()}' now uses {provider}: {layer.publicSource()}", Qgis.MessageLevel.Success)
        else:
            self._message(
                f"'{layer.name()}' data source set to {provider}: {uri}, but the layer is not valid",
                Qgis.MessageLevel.Critical,
                duration=8,
            )

    def load_qml_style(self):
        layer = self._current_layer()
        if layer is None:
            return

        settings = QgsSettings()
        start_dir = settings.value(SETTINGS_LAST_QML_DIR, "")
        file_name, _ = QFileDialog.getOpenFileName(
            self.iface.mainWindow(), "Select QML Style File", start_dir, "QGIS Layer Style (*.qml);;All files (*)"
        )
        if not file_name:
            return
        settings.setValue(SETTINGS_LAST_QML_DIR, os.path.dirname(file_name))

        message, ok = layer.loadNamedStyle(file_name)
        if ok:
            layer.emitStyleChanged()
            self._refresh(layer)
            self._message(f"Style loaded: '{file_name}'", Qgis.MessageLevel.Success)
        else:
            self._message(f"Could not load style: {message}", Qgis.MessageLevel.Critical, duration=8)

    def reload_layer(self):
        layer = self._current_layer()
        if layer is None:
            return
        if layer.providerType() == "memory":
            self._message("Memory layers cannot be reloaded", Qgis.MessageLevel.Warning)
            return

        # Re-creating the provider (rather than layer.reload()) also picks up
        # schema changes such as new or removed fields.
        layer.setDataSource(layer.source(), layer.name(), layer.providerType())
        self._refresh(layer)

        if layer.isValid():
            self._message(f"Layer '{layer.name()}' reloaded", Qgis.MessageLevel.Success)
        else:
            self._message(f"Layer '{layer.name()}' reloaded but is not valid", Qgis.MessageLevel.Critical, duration=8)
