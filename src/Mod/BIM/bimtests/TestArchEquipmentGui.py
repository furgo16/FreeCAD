# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 FreeCAD contributors
# SPDX-FileNotice: Part of the FreeCAD project.

import Arch
from bimtests.TestArchBaseGui import TestArchBaseGui


class TestArchEquipmentGui(TestArchBaseGui):

    def test_equipment_clearance_display(self):
        box = self.document.addObject("Part::Box", "Box")
        box.Length = 500
        box.Width = 2000
        box.Height = 600
        equipment = Arch.makeEquipment(box)
        equipment.FrontClearance = 300
        self.document.recompute()

        view = equipment.ViewObject
        clearance_switch = view.Proxy.clearanceSwitch
        self.assertEqual(clearance_switch.getNumChildren(), 1)
        self.assertEqual(clearance_switch.whichChild.getValue(), -3)
        prism = clearance_switch.getChild(0)
        self.assertAlmostEqual(prism.getChild(0).transparency[0], 0.75)
        edge_group = prism.getChild(3)
        self.assertEqual(edge_group.getChild(1).linePattern.getValue(), 0x0F0F)
        self.assertAlmostEqual(edge_group.getChild(0).transparency[0], 0)

        view.ShowClearances = False
        self.assertEqual(clearance_switch.whichChild.getValue(), -1)

        view.ShowClearances = True
        view.ClearanceColor = (0.8, 0.4, 0.4)
        self.assertEqual(clearance_switch.getNumChildren(), 1)
        self.assertEqual(clearance_switch.whichChild.getValue(), -3)
