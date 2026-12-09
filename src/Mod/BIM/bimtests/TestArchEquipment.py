# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2025 Furgo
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

import Arch
import FreeCAD as App
import ArchEquipment
from bimtests import TestArchBase


class TestArchEquipment(TestArchBase.TestArchBase):

    def test_makeEquipment(self):
        """Test the makeEquipment function."""

        obj = Arch.makeEquipment()
        self.assertIsNotNone(obj, "makeEquipment failed to create an object")
        self.assertEqual(obj.Label, "Equipment", "Incorrect default label for Equipment")

    def testEquipment(self):
        box = App.ActiveDocument.addObject("Part::Box", "Box")
        box.Length = 500
        box.Width = 2000
        box.Height = 600
        equip = Arch.makeEquipment(box)
        self.assertTrue(equip, "Arch Equipment failed")

    def test_equipment_clearance_properties(self):
        equip = Arch.makeEquipment()

        self.assertEqual(equip.TopClearance.Value, 0)
        self.assertEqual(equip.BottomClearance.Value, 0)
        self.assertEqual(equip.FrontClearance.Value, 0)
        self.assertEqual(equip.BackClearance.Value, 0)
        self.assertEqual(equip.LeftClearance.Value, 0)
        self.assertEqual(equip.RightClearance.Value, 0)
        self.assertEqual(equip.FrontDirection, "-Y")

    def test_equipment_clearance_prisms(self):
        box = App.ActiveDocument.addObject("Part::Box", "Box")
        box.Length = 500
        box.Width = 2000
        box.Height = 600
        equip = Arch.makeEquipment(box)
        equip.FrontClearance = 300
        equip.RightClearance = 600
        equip.BackClearance = 100
        equip.LeftClearance = 200
        equip.TopClearance = 400
        equip.BottomClearance = 50
        App.ActiveDocument.recompute()

        prisms = ArchEquipment._getClearancePrisms(equip)

        self.assertEqual(set(prisms), {"Front", "Right", "Back", "Left", "Top", "Bottom"})
        for side, expected in {
            "Front": (0.0, -300.0, 0.0, 500.0, 0.0, 600.0),
            "Right": (500.0, 0.0, 0.0, 1100.0, 2000.0, 600.0),
            "Back": (0.0, 2000.0, 0.0, 500.0, 2100.0, 600.0),
            "Left": (-200.0, 0.0, 0.0, 0.0, 2000.0, 600.0),
            "Top": (0.0, 0.0, 600.0, 500.0, 2000.0, 1000.0),
            "Bottom": (0.0, 0.0, -50.0, 500.0, 2000.0, 0.0),
        }.items():
            for actual_value, expected_value in zip(prisms[side], expected):
                self.assertAlmostEqual(actual_value, expected_value)

    def test_equipment_clearance_orientation(self):
        box = App.ActiveDocument.addObject("Part::Box", "Box")
        box.Length = 500
        box.Width = 2000
        box.Height = 600
        equip = Arch.makeEquipment(box)
        equip.FrontDirection = "+X"
        equip.FrontClearance = 300
        equip.Placement = App.Placement(
            App.Vector(100, 200, 300),
            App.Rotation(App.Vector(0, 0, 1), 90),
        )
        App.ActiveDocument.recompute()

        prisms = ArchEquipment._getClearancePrisms(equip)

        for actual_value, expected_value in zip(
            prisms["Front"], (500.0, 0.0, 0.0, 800.0, 2000.0, 600.0)
        ):
            self.assertAlmostEqual(actual_value, expected_value)
