"""Shared I/O only; generation and independent validation remain separate."""
import hashlib,io,json,zipfile,re
from pathlib import Path,PurePosixPath
SKILL=Path(__file__).resolve().parents[1]
POLICY=SKILL/'references/normal-release-policy.json'
TEMPLATES=SKILL/'assets/normal-release'
def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def digest(data):return hashlib.sha256(data).hexdigest()
def policy():return json.loads(POLICY.read_text('utf8'))
def read_spec(path):
 path=Path(path).resolve();spec=json.loads(path.read_text('utf8'))
 if spec.get('schema')!=1 or not spec.get('themes'):raise ValueError('Invalid normal release input')
 name=spec.get('name')
 if not isinstance(name,str) or not name.strip() or '..' in name or any(c in name for c in '<>:"/\\|?*'):
  raise ValueError('Unsafe batch name')
 for extra in spec.get('extras',[]):
  target=extra.get('target','')
  if not target or target.startswith('/') or '..' in target.split('/') or '\\' in target or ':' in target:
   raise ValueError('Unsafe supplemental file name')
 if len({t['slug'] for t in spec['themes']})!=len(spec['themes']) or len({(t['breed'],t['color']) for t in spec['themes']})!=len(spec['themes']):raise ValueError('Duplicate theme / 重复款式不能计入数量')
 for theme in spec['themes']:
  for field in ('breed','color'):
   value=theme[field]
   if not value or any(c in value for c in '<>:"/\\|?*') or '..' in value:raise ValueError('Unsafe product name')
   if not re.search('[\u4e00-\u9fff]',value):raise ValueError('Chinese breed/color names required')
  if theme.get('name')!=theme['breed']+' · '+theme['color']:raise ValueError('Display name must be 品种 · 颜色')
  if set(theme['packages'])!=set(policy()['systems']):raise ValueError('Three system sources required')
 for record in [v for t in spec['themes'] for v in t['packages'].values()]+list(spec['tools'].values())+spec.get('extras',[]):
  p=Path(record['path']);p=p if p.is_absolute() else path.parent/p
  if sha(p)!=record['sha256']:raise ValueError('Source hash mismatch: '+str(p))
  record['resolved_path']=str(p.resolve())
 return path,spec
def safe_names(z):
 names=z.namelist()
 if len(names)!=len(set(names)):raise ValueError('Duplicate ZIP entry')
 for name in names:
  p=PurePosixPath(name)
  if p.is_absolute() or '..' in p.parts or '\\' in name or (z.getinfo(name).external_attr>>16)&0o170000==0o120000:raise ValueError('Unsafe ZIP path')
 return [n for n in names if not n.endswith('/')]
def entries(data):
 with zipfile.ZipFile(io.BytesIO(data)) as z:return {n:z.read(n) for n in safe_names(z)}
def zip_bytes(values):
 out=io.BytesIO()
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for name,data in sorted(values.items()):z.writestr(name,data)
 return out.getvalue()
def source_entries(record):return entries(Path(record['resolved_path']).read_bytes())
def product_label(theme):return theme['breed']+'-'+theme['color']
def product_name(theme,system):return product_label(theme)+'-'+policy()['suffixes'][system]+'.zip'
def view_names(spec):return [name.format(breed_count=len({t['breed'] for t in spec['themes']}),theme_count=len(spec['themes'])) for name in policy()['views']]
def locations(spec,theme,system):
 root=spec['name'];breed=theme['breed'];label=product_label(theme);file=product_name(theme,system);first,second=view_names(spec)
 return [f'{root}/{first}/{breed}/{system}/{label}/{file}',f'{root}/{second}/{system}/{breed}/{label}/{file}']
def os_roots(spec):
 first,second=view_names(spec)
 return [(f'{spec["name"]}/{first}/{breed}/{system}',system) for breed in dict.fromkeys(t['breed'] for t in spec['themes']) for system in policy()['systems']]+[(f'{spec["name"]}/{second}/{system}',system) for system in policy()['systems']]
def code_binding():
 files=[POLICY,SKILL/'SKILL.md',SKILL/'references/normal-release.md']+[SKILL/'scripts'/n for n in ('normal_release_common.py','package_normal_release.py','verify_normal_release.py','release_normal_release.py')]+list(TEMPLATES.rglob('*'))
 return {p.relative_to(SKILL).as_posix():sha(p) for p in files if p.is_file()}
