"""Native per-size icons must survive the system compiler without resizing."""
import base64,io,unittest
from PIL import Image
import build_complete_theme as compiler

def data(im):
    b=io.BytesIO();im.save(b,format='PNG');return 'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()

def spec():
    result={}
    for n in compiler.SIZES:
        im=Image.new('RGBA',(n,n));im.putpixel((n-3,2),(n,24,80,255));result[str(n)]=[data(im)]
    return {'native_frame_data_by_size':result}

class NativeFrames(unittest.TestCase):
    def test_preserves_independent_grid_pixels(self):
        s=spec();f=compiler.native_images(s,64,1)[0]
        self.assertEqual(f.size,(64,64));self.assertEqual(f.getpixel((61,2)),(64,24,80,255))
        self.assertEqual(f.getpixel((60,3))[3],0)
    def test_legacy_source_uses_existing_path(self):self.assertIsNone(compiler.native_images({},48,1))
    def test_rejects_wrong_frame_count(self):
        with self.assertRaises(ValueError):compiler.native_images(spec(),48,2)
    def test_rejects_missing_size(self):
        s=spec();del s['native_frame_data_by_size']['128']
        with self.assertRaises(ValueError):compiler.native_images(s,48,1)
    def test_rejects_wrong_dimensions(self):
        s=spec();s['native_frame_data_by_size']['64']=[data(Image.new('RGBA',(48,48)))]
        with self.assertRaises(ValueError):compiler.native_images(s,64,1)
    def test_rejects_soft_alpha(self):
        s=spec();im=Image.new('RGBA',(48,48),(20,20,20,128));s['native_frame_data_by_size']['48']=[data(im)]
        with self.assertRaises(ValueError):compiler.native_images(s,48,1)

if __name__=='__main__':unittest.main()
