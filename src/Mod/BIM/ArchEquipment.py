# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2014 Yorik van Havre
# SPDX-FileNotice: Part of the FreeCAD project.

################################################################################
#                                                                              #
#   FreeCAD is free software: you can redistribute it and/or modify            #
#   it under the terms of the GNU Lesser General Public License as             #
#   published by the Free Software Foundation, either version 2.1              #
#   of the License, or (at your option) any later version.                     #
#                                                                              #
#   FreeCAD is distributed in the hope that it will be useful,                 #
#   but WITHOUT ANY WARRANTY; without even the implied warranty                #
#   of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.                    #
#   See the GNU Lesser General Public License for more details.                #
#                                                                              #
#   You should have received a copy of the GNU Lesser General Public           #
#   License along with FreeCAD. If not, see https://www.gnu.org/licenses       #
#                                                                              #
################################################################################

__title__ = "FreeCAD Equipment"
__author__ = "Yorik van Havre"
__url__ = "https://www.freecad.org"

## @package ArchEquipment
#  \ingroup ARCH
#  \brief The Equipment object and tools
#
#  This module provides tools to build equipment objects.
#  Equipment is used to represent furniture and all kinds of electrical
#  or hydraulic appliances in a building

import FreeCAD
import ArchComponent
import DraftVecUtils

if FreeCAD.GuiUp:
    from PySide import QtGui
    from PySide.QtCore import QT_TRANSLATE_NOOP
    import FreeCADGui
    from draftutils.translate import translate
else:
    # \cond
    def translate(ctxt, txt):
        return txt

    def QT_TRANSLATE_NOOP(ctxt, txt):
        return txt

    # \endcond


def _getClearancePrisms(obj):
    """Return local-coordinate bounds for each nonzero equipment clearance."""
    if not obj.Shape or obj.Shape.isNull():
        return {}

    shape = obj.Shape.copy()
    shape.transformShape(obj.Placement.inverse().toMatrix(), True)
    bounds = shape.BoundBox
    bounds_min = [bounds.XMin, bounds.YMin, bounds.ZMin]
    bounds_max = [bounds.XMax, bounds.YMax, bounds.ZMax]

    front_axis = "XYZ".index(obj.FrontDirection[1])
    front_sign = 1 if obj.FrontDirection[0] == "+" else -1
    front_vector = [0, 0, 0]
    front_vector[front_axis] = front_sign

    # Looking toward the equipment, right is local up crossed with front.
    right_vector = [-front_vector[1], front_vector[0], 0]
    right_axis = next(axis for axis, component in enumerate(right_vector) if component)
    right_sign = right_vector[right_axis]

    sides = [
        ("Front", front_axis, front_sign, obj.FrontClearance.Value),
        ("Back", front_axis, -front_sign, obj.BackClearance.Value),
        ("Right", right_axis, right_sign, obj.RightClearance.Value),
        ("Left", right_axis, -right_sign, obj.LeftClearance.Value),
        ("Top", 2, 1, obj.TopClearance.Value),
        ("Bottom", 2, -1, obj.BottomClearance.Value),
    ]
    prisms = {}

    for side, axis, sign, clearance in sides:
        if clearance <= 0:
            continue
        prism_min = list(bounds_min)
        prism_max = list(bounds_max)
        if sign < 0:
            prism_max[axis] = bounds_min[axis]
            prism_min[axis] -= clearance
        else:
            prism_min[axis] = bounds_max[axis]
            prism_max[axis] += clearance
        prisms[side] = (*prism_min, *prism_max)

    return prisms


if FreeCAD.GuiUp:

    class EquipmentTaskPanel(ArchComponent.ComponentOptionsTaskPanel):
        """A task panel for Arch Equipment using the generic options box"""

        def __init__(self, obj):
            property_definitions = [
                {"prop": "Model", "label": translate("Arch", "Model")},
                {"prop": "EquipmentPower", "label": translate("Arch", "Equipment Power")},
            ]
            super().__init__(obj, property_definitions)


class _Equipment(ArchComponent.Component):
    "The Equipment object"

    def __init__(self, obj):

        ArchComponent.Component.__init__(self, obj)
        self.Type = "Equipment"
        self.setProperties(obj)
        from ArchIFC import IfcTypes

        if "Furniture" in IfcTypes:
            # IfcFurniture is new in IFC4
            obj.IfcType = "Furniture"
        elif "Furnishing Element" in IfcTypes:
            # IFC2x3 does know a IfcFurnishingElement
            obj.IfcType = "Furnishing Element"
        else:
            obj.IfcType = "Building Element Proxy"

        # Add features in the SketchArch External Add-on, if present
        self.addSketchArchFeatures(obj)

    def addSketchArchFeatures(self, obj, linkObj=None, mode=None):
        """
        To add features in the SketchArch External Add-on  (https://github.com/paullee0/FreeCAD_SketchArch)
        -  import ArchSketchObject module, and
        -  set properties that are common to ArchObjects (including Links) and ArchSketch
           to support the additional features

        To install SketchArch External Add-on, see https://github.com/paullee0/FreeCAD_SketchArch#iv-install
        """

        import ArchSketchObject

        if hasattr(ArchSketchObject.ArchSketch, "setPropertiesLinkCommon"):
            ArchSketchObject.ArchSketch.setPropertiesLinkCommon(self, obj, linkObj, mode)

    def setProperties(self, obj):

        pl = obj.PropertiesList
        if not "Model" in pl:
            obj.addProperty(
                "App::PropertyString",
                "Model",
                "Equipment",
                QT_TRANSLATE_NOOP("App::Property", "The model description of this equipment"),
                locked=True,
            )
        if not "ProductURL" in pl:
            obj.addProperty(
                "App::PropertyString",
                "ProductURL",
                "Equipment",
                QT_TRANSLATE_NOOP("App::Property", "The URL of the product page of this equipment"),
                locked=True,
            )
        if not "StandardCode" in pl:
            obj.addProperty(
                "App::PropertyString",
                "StandardCode",
                "Equipment",
                QT_TRANSLATE_NOOP("App::Property", "A standard code (MasterFormat, OmniClass,…)"),
                locked=True,
            )
        if not "SnapPoints" in pl:
            obj.addProperty(
                "App::PropertyVectorList",
                "SnapPoints",
                "Equipment",
                QT_TRANSLATE_NOOP("App::Property", "Additional snap points for this equipment"),
                locked=True,
            )
        if not "EquipmentPower" in pl:
            obj.addProperty(
                "App::PropertyFloat",
                "EquipmentPower",
                "Equipment",
                QT_TRANSLATE_NOOP(
                    "App::Property", "The electric power needed by this equipment in Watts"
                ),
                locked=True,
            )
        if "TopClearance" not in pl:
            obj.addProperty(
                "App::PropertyLength",
                "TopClearance",
                "Equipment Clearance",
                QT_TRANSLATE_NOOP("App::Property", "Top equipment clearance"),
            )
        if "BottomClearance" not in pl:
            obj.addProperty(
                "App::PropertyLength",
                "BottomClearance",
                "Equipment Clearance",
                QT_TRANSLATE_NOOP("App::Property", "Bottom equipment clearance"),
            )
        if "FrontClearance" not in pl:
            obj.addProperty(
                "App::PropertyLength",
                "FrontClearance",
                "Equipment Clearance",
                QT_TRANSLATE_NOOP("App::Property", "Front equipment clearance"),
            )
        if "BackClearance" not in pl:
            obj.addProperty(
                "App::PropertyLength",
                "BackClearance",
                "Equipment Clearance",
                QT_TRANSLATE_NOOP("App::Property", "Back equipment clearance"),
            )
        if "LeftClearance" not in pl:
            obj.addProperty(
                "App::PropertyLength",
                "LeftClearance",
                "Equipment Clearance",
                QT_TRANSLATE_NOOP("App::Property", "Left equipment clearance"),
            )
        if "RightClearance" not in pl:
            obj.addProperty(
                "App::PropertyLength",
                "RightClearance",
                "Equipment Clearance",
                QT_TRANSLATE_NOOP("App::Property", "Right equipment clearance"),
            )
        if "FrontDirection" not in pl:
            obj.addProperty(
                "App::PropertyEnumeration",
                "FrontDirection",
                "Equipment Clearance",
                QT_TRANSLATE_NOOP(
                    "App::Property",
                    "The local horizontal direction considered the front of the equipment",
                ),
            )
            obj.FrontDirection = ["-X", "+X", "-Y", "+Y"]
            obj.FrontDirection = "-Y"
        obj.setEditorMode("VerticalArea", 2)
        obj.setEditorMode("HorizontalArea", 2)
        obj.setEditorMode("PerimeterLength", 2)

    def onDocumentRestored(self, obj):

        ArchComponent.Component.onDocumentRestored(self, obj)
        self.setProperties(obj)

        # Add features in the SketchArch External Add-on, if present
        self.addSketchArchFeatures(obj, mode="ODR")

    def loads(self, state):

        self.Type = "Equipment"

    def onChanged(self, obj, prop):

        self.hideSubobjects(obj, prop)
        ArchComponent.Component.onChanged(self, obj, prop)

    def execute(self, obj):

        if self.clone(obj):
            return
        if not self.ensureBase(obj):
            return

        pl = obj.Placement
        if obj.Base:
            base = None
            if hasattr(obj.Base, "Shape"):
                base = obj.Base.Shape.copy()
                base = self.processSubShapes(obj, base, pl)
                self.applyShape(obj, base, pl, allowinvalid=False, allownosolid=True)

        # Execute features in the SketchArch External Add-on, if present
        self.executeSketchArchFeatures(obj)

    def executeSketchArchFeatures(self, obj, linkObj=None, index=None, linkElement=None):
        """
        To execute features in the SketchArch External Add-on  (https://github.com/paullee0/FreeCAD_SketchArch)
        -  import ArchSketchObject module, and
        -  execute features that are common to ArchObjects (including Links) and ArchSketch

        To install SketchArch External Add-on, see https://github.com/paullee0/FreeCAD_SketchArch#iv-install
        """

        # To execute features in SketchArch External Add-on, if present
        try:
            import ArchSketchObject

            # Execute SketchArch Feature - Intuitive Automatic Placement for Arch Windows/Doors, Equipment etc.
            # see https://forum.freecad.org/viewtopic.php?f=23&t=50802
            ArchSketchObject.updateAttachmentOffset(obj, linkObj)
        except:
            pass

    def computeAreas(self, obj):
        return


class _ViewProviderEquipment(ArchComponent.ViewProviderComponent):
    "A View Provider for the Equipment object"

    def __init__(self, vobj):

        ArchComponent.ViewProviderComponent.__init__(self, vobj)

    def setProperties(self, vobj):

        ArchComponent.ViewProviderComponent.setProperties(self, vobj)
        if "ShowClearances" not in vobj.PropertiesList:
            vobj.addProperty(
                "App::PropertyBool",
                "ShowClearances",
                "Equipment Clearance",
                QT_TRANSLATE_NOOP("App::Property", "Show or hide the equipment clearance zones"),
            )
            vobj.ShowClearances = True
        if "ClearanceColor" not in vobj.PropertiesList:
            vobj.addProperty(
                "App::PropertyColor",
                "ClearanceColor",
                "Equipment Clearance",
                QT_TRANSLATE_NOOP("App::Property", "The color of the equipment clearance zones"),
            )
            vobj.ClearanceColor = (0.94, 0.5, 0.5)

    def getIcon(self):

        import Arch_rc

        if hasattr(self, "Object"):
            if hasattr(self.Object, "CloneOf"):
                if self.Object.CloneOf:
                    return ":/icons/Arch_Equipment_Clone.svg"
        return ":/icons/Arch_Equipment_Tree.svg"

    def attach(self, vobj):

        self.Object = vobj.Object
        self.setProperties(vobj)
        from pivy import coin

        sep = coin.SoSeparator()
        self.coords = coin.SoCoordinate3()
        sep.addChild(self.coords)
        self.coords.point.deleteValues(0)
        symbol = coin.SoMarkerSet()
        symbol.markerIndex = FreeCADGui.getMarkerIndex("", 5)
        sep.addChild(symbol)
        rn = vobj.RootNode
        rn.addChild(sep)
        self.clearanceSwitch = coin.SoSwitch()
        self.clearanceSwitch.whichChild = coin.SO_SWITCH_NONE
        rn.addChild(self.clearanceSwitch)
        ArchComponent.ViewProviderComponent.attach(self, vobj)
        self._updateClearanceDisplay(vobj)

    def onDocumentRestored(self, vobj):

        self.setProperties(vobj)
        self._updateClearanceDisplay(vobj)

    def updateData(self, obj, prop):

        if prop == "SnapPoints":
            if obj.SnapPoints:
                self.coords.point.setNum(len(obj.SnapPoints))
                self.coords.point.setValues([[p.x, p.y, p.z] for p in obj.SnapPoints])
            else:
                self.coords.point.deleteValues(0)
        else:
            ArchComponent.ViewProviderComponent.updateData(self, obj, prop)
            if prop in [
                "Shape",
                "Placement",
                "TopClearance",
                "BottomClearance",
                "FrontClearance",
                "BackClearance",
                "LeftClearance",
                "RightClearance",
                "FrontDirection",
            ]:
                self._updateClearanceDisplay(obj.ViewObject)

    def _updateClearanceDisplay(self, vobj):

        if not hasattr(self, "clearanceSwitch"):
            return

        from pivy import coin

        self.clearanceSwitch.removeAllChildren()
        if not vobj.ShowClearances:
            self.clearanceSwitch.whichChild = coin.SO_SWITCH_NONE
            return

        color = vobj.ClearanceColor
        for bounds in _getClearancePrisms(vobj.Object).values():
            xmin, ymin, zmin, xmax, ymax, zmax = bounds
            points = [
                (xmin, ymin, zmin),
                (xmax, ymin, zmin),
                (xmax, ymax, zmin),
                (xmin, ymax, zmin),
                (xmin, ymin, zmax),
                (xmax, ymin, zmax),
                (xmax, ymax, zmax),
                (xmin, ymax, zmax),
            ]
            prism = coin.SoSeparator()
            coordinates = coin.SoCoordinate3()
            coordinates.point.setValues(0, points)
            faces = coin.SoIndexedFaceSet()
            face_indices = [
                0,
                3,
                2,
                1,
                -1,
                4,
                5,
                6,
                7,
                -1,
                0,
                1,
                5,
                4,
                -1,
                3,
                7,
                6,
                2,
                -1,
                0,
                4,
                7,
                3,
                -1,
                1,
                2,
                6,
                5,
                -1,
            ]
            faces.coordIndex.setValues(0, len(face_indices), face_indices)
            face_material = coin.SoMaterial()
            face_material.diffuseColor.setValue(color[:3])
            face_material.transparency.setValue(0.75)
            prism.addChild(face_material)
            prism.addChild(coordinates)
            prism.addChild(faces)

            edges = coin.SoIndexedLineSet()
            edge_indices = [
                0,
                1,
                -1,
                1,
                2,
                -1,
                2,
                3,
                -1,
                3,
                0,
                -1,
                4,
                5,
                -1,
                5,
                6,
                -1,
                6,
                7,
                -1,
                7,
                4,
                -1,
                0,
                4,
                -1,
                1,
                5,
                -1,
                2,
                6,
                -1,
                3,
                7,
                -1,
            ]
            edges.coordIndex.setValues(0, len(edge_indices), edge_indices)
            edge_style = coin.SoDrawStyle()
            edge_style.linePattern = 0x0F0F
            edge_material = coin.SoMaterial()
            edge_material.diffuseColor.setValue(color[:3])
            edge_material.transparency.setValue(0)
            edge_group = coin.SoSeparator()
            edge_group.addChild(edge_material)
            edge_group.addChild(edge_style)
            edge_group.addChild(coordinates)
            edge_group.addChild(edges)
            prism.addChild(edge_group)
            self.clearanceSwitch.addChild(prism)

        self.clearanceSwitch.whichChild = coin.SO_SWITCH_ALL

    def onChanged(self, vobj, prop):

        if prop in ["ShowClearances", "ClearanceColor"]:
            self._updateClearanceDisplay(vobj)
        ArchComponent.ViewProviderComponent.onChanged(self, vobj, prop)

    def setEdit(self, vobj, mode):
        if mode != 0:
            return None

        taskd = EquipmentTaskPanel(vobj.Object)
        FreeCADGui.Control.showDialog(taskd)
        return True
