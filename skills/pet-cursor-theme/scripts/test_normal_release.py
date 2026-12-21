"""Regression tests for independent final-ZIP validation and stale-report blocking."""
import importlib,io,json,plistlib,struct,tempfile,unittest,zipfile
from pathlib import Path

def archive(entries):
 out=io.BytesIO()
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
  for name,data in entries.items():z.writestr(name,data)
 return out.getvalue()

class ReleaseGateTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.builder=importlib.import_module('package_normal_release')
  cls.validator=importlib.import_module('verify_normal_release')
 @classmethod
 def make_source(cls,root):
  root.mkdir(parents=True,exist_ok=True);policy=cls.validator.policy();sources={};roles=policy['windows_roles'];sizes=policy['sizes'];states=[];win={}
  for i,role in enumerate(roles):
   sid='state'+str(i);variants={str(n):str(n)+'/'+sid+'.ani' for n in sizes};hot={str(n):[1,1] for n in sizes}
   states.append(dict(id=sid,role=role,frame_count=1,sequence=[0],ticks=[4],hotspots=hot,variants=variants,file=sid+'.ani',animated=True))
   for n in sizes:win['sample/'+variants[str(n)]]=b'RIFF'+struct.pack('<I',4)+b'ACON'
   win['sample/'+sid+'.ani']=b'RIFF'+struct.pack('<I',4)+b'ACON'
  win['sample/manifest.json']=json.dumps(dict(name='测试犬 · 黑白',sizes=sizes,states=states)).encode()
  for name in policy['windows_runtime']:win['sample/'+name]=b'# approved runtime\n'
  sources['Windows']=root/'source-win.zip';sources['Windows'].write_bytes(archive(win))
  capes={};keys=policy['mac_required_aliases']
  for n in sizes:capes['sample/sample-'+str(n)+'pt.cape']=plistlib.dumps(dict(CapeName='测试犬 · 黑白',Cursors={key:dict(FrameCount=1,FrameDuration=1/15,HotSpotX=1.,HotSpotY=1.,PointsWide=float(n),PointsHigh=float(n),Representations=[b'approved PNG',b'approved PNG2']) for key in keys}))
  capes['sample/preview.html']=b'<!doctype html><title>preview</title>'
  sources['macOS']=root/'source-mac.zip';sources['macOS'].write_bytes(archive(capes))
  linux={'pet-cursor-sample/index.theme':'[Icon Theme]\nName=测试犬 · 黑白\n'.encode()}
  for name in policy['linux_required_names']:linux['pet-cursor-sample/cursors/'+name]=b'Xcur'+b'approved pixels'
  sources['银河麒麟_统信UOS通用']=root/'source-linux.zip';sources['银河麒麟_统信UOS通用'].write_bytes(archive(linux))
  tools=root/'tools';tools.mkdir();(tools/'Mousecape_1813.zip').write_bytes(archive({'Mousecape.app/Contents/Info.plist':b'approved tool'}));(tools/'Mousecape-LICENSE.txt').write_text('approved personal-use license','utf8')
  spec=dict(schema=1,id='test-release',name='测试批次',themes=[dict(slug='sample',breed='测试犬',color='黑白',name='测试犬 · 黑白',packages={key:dict(path=str(path),sha256=cls.validator.sha(path)) for key,path in sources.items()})],tools={name:dict(path=str(tools/name),sha256=cls.validator.sha(tools/name)) for name in ('Mousecape_1813.zip','Mousecape-LICENSE.txt')},extras=[])
  path=root/'input.json';path.write_text(json.dumps(spec,ensure_ascii=False),'utf8');return path
 def setUp(self):
  # Explicit workspace directory avoids this Windows sandbox's private-temp ACL.
  base=Path(__file__).resolve().parents[2]/'output/normal-release-tests';base.mkdir(parents=True,exist_ok=True)
  import uuid
  self.root=base/uuid.uuid4().hex;self.spec=self.make_source(self.root);self.output=self.root/'release'
 def build(self):return self.builder.build(self.spec,self.output)
 def mutate(self,path,transform):
  with zipfile.ZipFile(path) as z:entries={n:z.read(n) for n in z.namelist()}
  path.write_bytes(archive(transform(entries)))
 def test_correct_delivery_and_byte_identical_materials_pass(self):
  report=self.build();result=self.validator.require_release(report);self.assertEqual(result['theme_count'],1);self.assertEqual(result['package_count'],3)
 def test_missing_dual_view_is_rejected(self):
  report=self.build();meta=json.loads(report.read_text('utf8'));bundle=Path(meta['bundle'])
  self.mutate(bundle,lambda d:{n:b for n,b in d.items() if '/02_按系统分类_' not in n})
  with self.assertRaisesRegex(ValueError,'view|视图|结构'):self.validator.verify(self.spec,bundle,self.output)
 def test_old_report_cannot_authorize_changed_bundle(self):
  report=self.build();meta=json.loads(report.read_text('utf8'));bundle=Path(meta['bundle']);bundle.write_bytes(bundle.read_bytes()+b'changed')
  with self.assertRaisesRegex(ValueError,'hash|SHA|摘要'):self.validator.require_release(report)
 def test_report_cannot_hide_missing_mousecape_license(self):
  report=self.build();meta=json.loads(report.read_text('utf8'));bundle=Path(meta['bundle'])
  self.mutate(bundle,lambda d:{n:b for n,b in d.items() if not n.endswith('/Mousecape-LICENSE.txt')})
  with self.assertRaisesRegex(ValueError,'license|许可|Mousecape'):self.validator.verify(self.spec,bundle,self.output)
 def test_windows_missing_numbered_restore_is_rejected(self):
  report=self.build();meta=json.loads(report.read_text('utf8'));bundle=Path(meta['bundle'])
  def change(entries):
   for name,data in list(entries.items()):
    if name.endswith('-Windows.zip'):
     with zipfile.ZipFile(io.BytesIO(data)) as z:inner={n:z.read(n) for n in z.namelist() if not n.endswith('/03 恢复原鼠标.cmd')}
     entries[name]=archive(inner)
   return entries
  self.mutate(bundle,change)
  with self.assertRaisesRegex(ValueError,'03|恢复|entry|入口'):self.validator.verify(self.spec,bundle,self.output)
 def test_changed_single_package_blocks_release(self):
  report=self.build();meta=json.loads(report.read_text('utf8'));path=Path(meta['single_packages'][0]['path']);path.write_bytes(path.read_bytes()+b'changed')
  with self.assertRaisesRegex(ValueError,'hash|SHA|摘要'):self.validator.require_release(report)
 def test_changed_source_or_policy_blocks_release(self):
  report=self.build();data=json.loads(self.spec.read_text('utf8'));source=Path(data['themes'][0]['packages']['Windows']['path']);source.write_bytes(source.read_bytes()+b'changed')
  with self.assertRaisesRegex(ValueError,'source|来源|hash|SHA'):self.validator.require_release(report)
 def test_missing_report_blocks_publisher_before_callback(self):
  from release_normal_release import run_verified
  called=[]
  with self.assertRaises((ValueError,FileNotFoundError)):run_verified(self.root/'absent.json',lambda value:called.append(value))
  self.assertEqual(called,[])
 def test_tampered_pass_report_blocks_publisher_before_callback(self):
  from release_normal_release import run_verified
  report=self.build();meta=json.loads(report.read_text('utf8'));meta['checks']['dual_views']=False;report.write_text(json.dumps(meta),'utf8');called=[]
  with self.assertRaisesRegex(ValueError,'report|报告'):run_verified(report,lambda value:called.append(value))
  self.assertEqual(called,[])
 def test_valid_report_cannot_authorize_another_upload(self):
  from release_normal_release import require_artifacts
  report=self.build();wrong=self.root/'other.zip';wrong.write_bytes(b'not in this release')
  with self.assertRaisesRegex(ValueError,'artifact|交付'):require_artifacts(report,[wrong])
 def test_unimplemented_policy_rule_is_not_auto_marked_passed(self):
  from unittest.mock import patch
  changed=self.validator.policy();changed['required_checks']=changed['required_checks']+['new_unimplemented_rule']
  with patch.object(self.validator,'policy',return_value=changed):
   with self.assertRaisesRegex(ValueError,'Unsupported|unimplemented|未实现'):self.build()
 def test_duplicate_theme_cannot_inflate_counts(self):
  value=json.loads(self.spec.read_text('utf8'));value['themes']*=2;self.spec.write_text(json.dumps(value,ensure_ascii=False),'utf8')
  with self.assertRaisesRegex(ValueError,'Duplicate|重复'):self.build()
 def test_cursor_material_replacement_is_rejected(self):
  report=self.build();meta=json.loads(report.read_text('utf8'));bundle=Path(meta['bundle'])
  def change(outer):
   for name,data in list(outer.items()):
    if name.endswith('-Windows.zip'):
     with zipfile.ZipFile(io.BytesIO(data)) as z:inner={n:z.read(n) for n in z.namelist()}
     first=next(n for n in inner if n.endswith('.ani'));inner[first]=b'changed animation';outer[name]=archive(inner)
   return outer
  self.mutate(bundle,change)
  with self.assertRaisesRegex(ValueError,'material|素材'):self.validator.verify(self.spec,bundle,self.output)
 def test_customer_package_rejects_unlisted_development_file(self):
  report=self.build();meta=json.loads(report.read_text('utf8'));bundle=Path(meta['bundle'])
  def change(outer):
   for name,data in list(outer.items()):
    if name.endswith('-Windows.zip'):
     with zipfile.ZipFile(io.BytesIO(data)) as z:inner={n:z.read(n) for n in z.namelist()}
     root=next(iter(inner)).split('/')[0];inner[root+'/debug.py']=b'unrelated development source';outer[name]=archive(inner)
   return outer
  self.mutate(bundle,change)
  with self.assertRaisesRegex(ValueError,'Unexpected|未登记'):self.validator.verify(self.spec,bundle,self.output)
 def test_original_nonconforming_batch_cannot_be_published(self):
  wrong=self.root/'old.zip';wrong.write_bytes(archive({'old/Windows/sample.zip':b'legacy package'}))
  with self.assertRaisesRegex(ValueError,'view|视图|结构'):self.validator.verify(self.spec,wrong,self.output)

if __name__=='__main__':unittest.main()
