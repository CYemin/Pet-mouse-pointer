"""The ordinary-product packaging entry: source bytes -> standard ZIP -> gate."""
import argparse,json,zipfile
from pathlib import Path
from normal_release_common import *

def package_product(theme,system):
 source=source_entries(theme['packages'][system]);p=policy();label=product_label(theme)
 if system=='Windows':
  root=next(iter(source)).split('/')[0]+'/';values={}
  for name,data in source.items():
   rel=name[len(root):]
   if rel.endswith(('.ani','.cur','.ps1','.cs')) or rel=='manifest.json':values[label+'/theme/'+rel]=data
  for name in p['windows_entries']:values[label+'/'+name]=(TEMPLATES/'windows'/name).read_bytes()
  for n in p['sizes']:values[label+f'/theme/resize-{n}.cmd']=(TEMPLATES/'windows'/f'resize-{n}.cmd').read_bytes()
  values[label+'/theme/Windows7使用说明.txt']=(TEMPLATES/'windows/Windows7使用说明.txt').read_bytes()
  values[label+'/使用说明.txt']=(TEMPLATES/'Windows安装说明.txt').read_bytes()
 elif system=='macOS':
  values={label+'/'+Path(name).name:data for name,data in source.items() if name.endswith('.cape') or name.endswith('/preview.html')}
  values[label+'/安装说明.txt']=(TEMPLATES/'macOS安装说明.txt').read_bytes()
 else:
  values={name:data for name,data in source.items() if '/cursors/' in name or name.endswith('/index.theme')}
  values['安装说明.txt']=((TEMPLATES/'银河麒麟安装说明.txt').read_text('utf8')+'\n'+(TEMPLATES/'统信UOS安装说明.txt').read_text('utf8')).encode('utf8')
 return zip_bytes(values)

def build(spec_path,output):
 spec_path,spec=read_spec(spec_path);output=Path(output).resolve();output.mkdir(parents=True,exist_ok=True);p=policy();bundle=output/(spec['name']+'.zip');items={}
 for theme in spec['themes']:
  for system in p['systems']:
   data=package_product(theme,system);target=output/'single'/system/theme['breed']/product_label(theme)/product_name(theme,system);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
   for name in locations(spec,theme,system):items[name]=data
 for root,system in os_roots(spec):
  for name in p['os_guides'][system]:items[root+'/'+name]=(TEMPLATES/name).read_bytes()
  if system=='macOS':
   for name in p['mac_tools']:items[root+'/'+name]=Path(spec['tools'][name]['resolved_path']).read_bytes()
 first,second=view_names(spec)
 items[spec['name']+'/说明.txt']=(f'常规款交付包\n{first}\n{second}\nWindows默认48px，三入口分别安装、修改当前款大小、恢复原鼠标。macOS目录附Mousecape及许可；麒麟与UOS分别提供说明。动画、热点、时序沿用确认成品。\n').encode('utf8')
 # Write the large outer ZIP incrementally; it contains both standard views.
 for extra in spec.get('extras',[]):items[spec['name']+'/'+extra['target']]=Path(extra['resolved_path'])
 with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for name,data in sorted(items.items()):
   if isinstance(data,Path):z.write(data,name)
   else:z.writestr(name,data)
 for system in p['systems']:
  path=output/'systems'/(system+'.zip');path.parent.mkdir(exist_ok=True);prefix=spec['name']+'/'+second+'/'+system+'/'
  with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
   for name,data in sorted(items.items()):
    if name.startswith(prefix):z.writestr(system+'/'+name[len(prefix):],data)
 from verify_normal_release import verify
 report=verify(spec_path,bundle,output);path=output/'release-report.json';path.write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
 for record in [dict(path=str(bundle),sha256=report['bundle_sha256'])]+report['single_packages']+report['system_aggregates']:
  file=Path(record['path']);file.with_suffix(file.suffix+'.sha256').write_text(record['sha256']+'  '+file.name+'\n','utf8')
 return path

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--spec',required=True,type=Path);parser.add_argument('--output',required=True,type=Path);args=parser.parse_args();print(build(args.spec,args.output))
