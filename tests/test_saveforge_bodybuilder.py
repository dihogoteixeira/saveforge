"""SaveForge: the Bodybuilder build swap (engine/charlooks.py BUILD_PICKS). Experimental, not tested on a PS5."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
import charlooks as cl  # noqa: E402
import featurelib as fl  # noqa: E402

BB = {'0fb7213c': 'dbae3055', '2f4a4518': ''}
OWN = {'0fb7213c': '', '2f4a4518': '36fad0fe'}
JASON_BODY = [('154286cd', cl.BASE), ('36fad0fe', cl.BASE), ('8595c4c1', cl.BASE)]


class BodybuilderBuild(unittest.TestCase):
    def test_build_kits_are_known_body_shapes(self):
        self.assertEqual(cl.SHAPE_LAYER.get('dbae3055'), '0fb7213c')
        self.assertEqual(cl.SHAPE_LAYER.get('36fad0fe'), '2f4a4518')

    def test_swap_accepted_for_jason(self):
        self.assertEqual(cl._sliders('jason', BB), BB)
        self.assertEqual(cl._sliders('jason', OWN), OWN)
        self.assertEqual(cl._sliders('jason', {**BB, cl.SLIDERS[0]['id']: ''}), {**BB, cl.SLIDERS[0]['id']: ''})

    def test_refused(self):
        for who, pick in (('lucia', BB), ('jason', {'0fb7213c': 'dbae3055'}), ('jason', {'0fb7213c': 'f63c6e35', '2f4a4518': ''}),
                          ('jason', {'0fb7213c': 'dbae3055', '2f4a4518': 'edec524e'})):
            with self.assertRaises(fl.FeatureError, msg=(who, pick)):
                cl._sliders(who, pick)

    def test_swap_and_back(self):
        bb = cl.body_shape('jason', JASON_BODY, BB)
        self.assertIn(('dbae3055', cl.BASE), bb)
        self.assertNotIn(('36fad0fe', cl.BASE), bb)
        back = cl.body_shape('jason', bb, OWN)
        self.assertEqual(sorted(back), sorted(JASON_BODY))

    def test_slider_reset_keeps_the_build(self):
        bb = cl.body_shape('jason', JASON_BODY, BB)
        self.assertNotIn('0fb7213c', cl.SLIDER_LAYERS)
        self.assertNotIn('2f4a4518', cl.SLIDER_LAYERS)
        self.assertEqual([k for k, _ in bb if cl.SHAPE_LAYER.get(k) in ('0fb7213c', '2f4a4518')], ['dbae3055'])


if __name__ == '__main__':
    unittest.main()
