"""Independent consumer-ZIP validator. Does not import the package generator."""
import argparse,io,json,plistlib,zipfile
from pathlib import Path
from normal_release_common import *
IMPLEMENTED_CHECKS={'dual_views','chinese_names','system_guides','mac_tool_and_license','windows_numbered_entries','windows_theme_runtime','default48_current_only_resize','five_sizes_and_roles','mac_aliases','linux_theme','approved_material_bytes','views_identical','derived_packages_match','source_hashes','final_artifact_hashes'}

def need(value,message):
 if not value:raise ValueError(message)
def relative_entries(values):
 roots={name.split('/')[0] for name in values};need(len(roots)==1,'Single product root required')
 root=next(iter(roots));return root,{name[len(root)+1:]:data for name,data in values.items()}
def material_bytes(values,system):
 if system=='Windows':return {name.split('/',1)[-1] if name.startswith('theme/') else name:data for name,data in values.items() if name.endswith(('.ani','.cur'))}
 if system=='macOS':return {Path(name).name:data for name,data in values.items() if name.endswith('.cape')}
 return {name:data for name,data in values.items() if '/cursors/' in name or name.endswith('/index.theme')}
def validate_product(data,theme,system):
 archive_digest=digest(data);values=entries(data);source=source_entries(theme['packages'][system]);p=policy()
 if system in ('Windows','macOS'):
  root,values=relative_entries(values);_,source=relative_entries(source);need(root==product_label(theme),'Chinese product folder required')
 if system=='Windows':
  for entry in p['windows_entries']:
   need(entry in values,'Missing Windows numbered entry: '+entry)
   need(values[entry]==(TEMPLATES/'windows'/entry).read_bytes(),'Unexpected Windows entry: '+entry)
  for name in p['windows_runtime']:need('theme/'+name in values,'Missing theme runtime: '+name)
  for name in p['windows_runtime']:need(values['theme/'+name]==source[name],'Changed source runtime: '+name)
  need(b'-Size 48' in values[p['windows_entries'][0]],'Default Windows size must be 48')
  for n in p['sizes']:
   name=f'theme/resize-{n}.cmd';need(name in values,'Missing current-only size entry')
   text=values[name].decode('utf8');need('-Script resize-current.ps1' in text and f'-Size {n}' in text and '-Script install-theme.ps1' not in text,'Size change must affect current theme only')
   need(values[name]==(TEMPLATES/'windows'/f'resize-{n}.cmd').read_bytes(),'Size wrapper differs from regular template')
  need('theme/manifest.json' in values,'Missing runtime manifest')
  need(values['theme/manifest.json']==source['manifest.json'],'Manifest bytes changed')
  manifest=json.loads(values['theme/manifest.json'].decode('utf-8-sig'));need(manifest['name']==theme['name'],'Wrong cursor display name')
  need(manifest['sizes']==p['sizes'] and {s['role'] for s in manifest['states']}==set(p['windows_roles']) and len(manifest['states'])==17,'Five sizes and 17 Windows roles required')
  for s in manifest['states']:
   need(set(s['variants'])=={str(n) for n in p['sizes']},'Missing cursor size variant')
   for n in p['sizes']:
    name='theme/'+s['variants'][str(n)];need(name in values,'Missing cursor '+name)
    need(len(s['hotspots'][str(n)])==2 and all(0<=v<n for v in s['hotspots'][str(n)]),'Invalid hotspot')
  allowed=set(p['windows_entries'])|{'使用说明.txt','theme/manifest.json','theme/Windows7使用说明.txt'}|{'theme/'+name for name in p['windows_runtime']}|{f'theme/resize-{n}.cmd' for n in p['sizes']}
  for s in manifest['states']:allowed.update('theme/'+name for name in list(s['variants'].values())+[s['file']])
  need(set(values)==allowed,'Unexpected Windows customer file / 未登记文件')
  need(values['使用说明.txt']==(TEMPLATES/'Windows安装说明.txt').read_bytes(),'Wrong Windows instructions')
  need(values['theme/Windows7使用说明.txt']==(TEMPLATES/'windows/Windows7使用说明.txt').read_bytes(),'Wrong Windows 7 instructions')
 elif system=='macOS':
  capes={name:data for name,data in values.items() if name.endswith('.cape')};need(len(capes)==len(p['sizes']),'Five Mac cape sizes required')
  for n in p['sizes']:
   matches=[data for name,data in capes.items() if name.endswith(f'-{n}pt.cape')];need(len(matches)==1,'Missing Mac size')
   cape=plistlib.loads(matches[0]);need(cape['CapeName']==theme['name'],'Wrong Mac display name')
   need(set(p['mac_required_aliases']).issubset(cape['Cursors']),'Missing macOS aliases')
   for c in cape['Cursors'].values():need(1<=c['FrameCount']<=24 and len(c['Representations'])==2,'Invalid Mac frame count/representations')
  need('preview.html' in values and '安装说明.txt' in values,'Mac preview and instructions required')
  need(not any(name.endswith(('.md','.json','.py')) for name in values),'Remove development reports from Mac delivery')
  need(set(values)==set(capes)|{'preview.html','安装说明.txt'},'Unexpected Mac customer file / 未登记文件')
  need(values['preview.html']==source['preview.html'],'Mac preview differs from approved source')
  need(values['安装说明.txt']==(TEMPLATES/'macOS安装说明.txt').read_bytes(),'Wrong Mac instructions')
 else:
  names=set(values);need(any(n.endswith('/index.theme') for n in names),'Missing Linux index.theme')
  for name in p['linux_required_names']:need(any(n.endswith('/cursors/'+name) for n in names),'Missing Xcursor role '+name)
  for name,data in values.items():
   if '/cursors/' in name:need(data.startswith(b'Xcur'),'Invalid Xcursor data')
  need('安装说明.txt' in values,'Linux instructions required')
  need(set(values)==set(material_bytes(source,system))|{'安装说明.txt'},'Unexpected Linux customer file / 未登记文件')
 need(material_bytes(values,system)==material_bytes(source,system),'Approved material bytes changed: '+theme['name']+'/'+system)
 return archive_digest

def verify(spec_path,bundle,output):
 spec_path,spec=read_spec(spec_path);bundle=Path(bundle).resolve();output=Path(output).resolve();p=policy();packages=[];expected=[]
 need(set(p['required_checks'])==IMPLEMENTED_CHECKS,'Unsupported or unimplemented release rule / 规则尚未实现，不能自动通过')
 with zipfile.ZipFile(bundle) as z:
  names=set(safe_names(z))
  for view in view_names(spec):need(any(n.startswith(spec['name']+'/'+view+'/') for n in names),'Missing dual view structure / 缺少双视图: '+view)
  for root,system in os_roots(spec):
   for guide in p['os_guides'][system]:
    name=root+'/'+guide;need(name in names,'Missing system guide '+name);need(z.read(name)==(TEMPLATES/guide).read_bytes(),'Wrong system instructions')
   if system=='macOS':
    for tool in p['mac_tools']:
     name=root+'/'+tool;need(name in names,'Missing Mousecape tool/license: '+name);need(digest(z.read(name))==spec['tools'][tool]['sha256'],'Mousecape tool/license hash mismatch')
  for theme in spec['themes']:
   for system in p['systems']:
    paths=locations(spec,theme,system)
    for name in paths:need(name in names,'Missing Chinese product path '+name)
    data=z.read(paths[0]);value=validate_product(data,theme,system)
    need(digest(z.read(paths[1]))==value,'The two delivery views differ')
    target=output/'single'/system/theme['breed']/product_label(theme)/product_name(theme,system)
    need(target.is_file() and sha(target)==value,'Derived single-package hash mismatch: '+str(target))
    packages.append(dict(slug=theme['slug'],system=system,path=str(target),sha256=value))
    expected.extend(paths)
  for extra in spec.get('extras',[]):
   name=spec['name']+'/'+extra['target'];need(name in names and digest(z.read(name))==extra['sha256'],'Offline extra differs from source')
  # Verify each system aggregate against the actual second view in the bundle.
  aggregates=[]
  for system in p['systems']:
   target=output/'systems'/(system+'.zip');need(target.is_file(),'Missing system aggregate')
   prefix=spec['name']+'/'+view_names(spec)[1]+'/'+system+'/'
   subset={system+'/'+n[len(prefix):]:digest(z.read(n)) for n in names if n.startswith(prefix)}
   with zipfile.ZipFile(target) as other:
    other_names=set(safe_names(other));need(other_names==set(subset),'System aggregate structure differs')
    for name in other_names:need(digest(other.read(name))==subset[name],'System aggregate bytes differ')
   aggregates.append(dict(path=str(target),sha256=sha(target)))
  need(spec['name']+'/说明.txt' in names,'Missing customer overview')
  need(bool(z.read(spec['name']+'/说明.txt')),'Empty customer overview')
  # No undocumented files can accidentally leak into the customer bundle.
  allowed=set(expected)|{spec['name']+'/说明.txt'}|{spec['name']+'/'+e['target'] for e in spec.get('extras',[])}
  for root,system in os_roots(spec):allowed.update(root+'/'+name for name in p['os_guides'][system]+(p['mac_tools'] if system=='macOS' else []))
  need(names==allowed,'Unexpected customer files / 未登记文件')
 report=dict(schema=1,status='passed',theme_count=len(spec['themes']),package_count=len(packages),spec=str(spec_path),spec_sha256=sha(spec_path),bundle=str(bundle),bundle_sha256=sha(bundle),output=str(output),policy=code_binding(),checks={key:True for key in p['required_checks']},single_packages=packages,system_aggregates=aggregates,desktop_installation_tested=False)
 return report

def require_release(report_path):
 path=Path(report_path);report=json.loads(path.read_text('utf8'));need(report.get('status')=='passed','Release report did not pass')
 need(report.get('policy')==code_binding(),'Policy/template/code hash changed; revalidate release')
 need(sha(report['spec'])==report['spec_sha256'],'Source specification SHA mismatch')
 need(sha(report['bundle'])==report['bundle_sha256'],'Bundle SHA hash mismatch; old report cannot authorize new ZIP')
 for record in report['single_packages']+report['system_aggregates']:need(sha(record['path'])==record['sha256'],'Artifact SHA hash mismatch')
 fresh=verify(report['spec'],report['bundle'],report['output'])
 need(fresh==report,'Validation report no longer matches the actual release')
 return fresh

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--spec',type=Path);parser.add_argument('--bundle',type=Path);parser.add_argument('--output',type=Path);parser.add_argument('--require-report',type=Path);parser.add_argument('--write-report',type=Path);args=parser.parse_args()
 result=require_release(args.require_report) if args.require_report else verify(args.spec,args.bundle,args.output)
 if args.write_report:args.write_report.write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
 print(json.dumps({k:result[k] for k in ('status','theme_count','package_count','bundle_sha256')},ensure_ascii=False))
