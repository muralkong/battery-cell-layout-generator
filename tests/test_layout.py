import math
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app


class LayoutTests(unittest.TestCase):
    def test_rectangular_physical_bounds(self):
        result=app.generate_layout({'series':3,'parallel':4,'diameter_mm':21,'gap_mm':2,'layout':'rectangular'})
        self.assertEqual(result['cell_count'],12)
        self.assertEqual(result['bounds_mm']['width'],90)
        self.assertEqual(result['bounds_mm']['height'],67)

    def test_staggered_pitch_and_width(self):
        result=app.generate_layout({'series':3,'parallel':4,'diameter_mm':21,'gap_mm':2,'layout':'staggered'})
        self.assertAlmostEqual(result['row_pitch_mm'],23*math.sqrt(3)/2)
        self.assertAlmostEqual(result['bounds_mm']['width'],101.5)
        self.assertAlmostEqual(result['bounds_mm']['height'],21+46*math.sqrt(3)/2)
        self.assertAlmostEqual(result['cells'][4]['x_mm']-result['cells'][0]['x_mm'],11.5)

    def test_minimum_neighbor_gap_for_both_patterns(self):
        for layout in ['rectangular','staggered']:
            result=app.generate_layout({'series':4,'parallel':5,'diameter_mm':21,'gap_mm':2,'layout':layout})
            cells=result['cells'];distances=[]
            for index,a in enumerate(cells):
                for b in cells[index+1:]:
                    distances.append(math.hypot(a['x_mm']-b['x_mm'],a['y_mm']-b['y_mm']))
            self.assertAlmostEqual(min(distances),23)
            self.assertGreaterEqual(min(distances)-21,2-1e-10)

    def test_full_circles_fit_bounds(self):
        result=app.generate_layout({})
        bounds=result['bounds_mm']
        for cell in result['cells']:
            radius=cell['diameter_mm']/2
            self.assertGreaterEqual(cell['x_mm']-radius,bounds['min_x']-1e-10)
            self.assertLessEqual(cell['x_mm']+radius,bounds['max_x']+1e-10)
            self.assertGreaterEqual(cell['y_mm']-radius,bounds['min_y']-1e-10)
            self.assertLessEqual(cell['y_mm']+radius,bounds['max_y']+1e-10)

    def test_single_cell_has_no_stagger_extra_width(self):
        result=app.generate_layout({'series':1,'parallel':1,'layout':'staggered'})
        self.assertEqual(result['bounds_mm']['width'],21)
        self.assertEqual(result['bounds_mm']['height'],21)
        self.assertEqual(result['connection_model']['series_edges'],[])

    def test_invalid_and_nonfinite_inputs(self):
        for cfg in [{'series':0},{'parallel':2.5},{'gap_mm':-1},{'diameter_mm':float('nan')},{'layout':'hexagonal'},{'series':200,'parallel':200}]:
            with self.assertRaises(ValueError):app.generate_layout(cfg)

    def test_groups_and_dxf_circle_count(self):
        result=app.generate_layout({'series':6,'parallel':7})
        self.assertEqual([len(g) for g in result['connection_model']['parallel_groups']],[7]*6)
        self.assertEqual(len(result['connection_model']['series_edges']),5)
        self.assertEqual(app.dxf_text(result).splitlines().count('CIRCLE'),42)
        ET.fromstring(app.layout_svg(result))
        ET.fromstring(app.connection_svg(result))


if __name__=='__main__':unittest.main()
