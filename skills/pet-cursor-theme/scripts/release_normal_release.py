"""Fail closed before invoking any publishing transport or Git mutation."""
import argparse,json,subprocess,os
from pathlib import Path
from verify_normal_release import require_release
from normal_release_common import sha

def run_verified(report,callback):
 verified=require_release(report)
 return callback(verified)

def require_artifacts(report,paths):
 verified=require_release(report)
 allowed={str(Path(verified['bundle']).resolve()):verified['bundle_sha256']}
 allowed.update({str(Path(v['path']).resolve()):v['sha256'] for v in verified['single_packages']+verified['system_aggregates']})
 for path in paths:
  key=str(Path(path).resolve())
  if key not in allowed or sha(path)!=allowed[key]:raise ValueError('Unverified artifact / 未登记交付文件: '+key)
 return verified

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--report',required=True,type=Path);parser.add_argument('--publisher',type=Path,help='Authorized publishing transport; only started after revalidation');parser.add_argument('args',nargs=argparse.REMAINDER);args=parser.parse_args()
 def action(report):
  if args.publisher:
   import sys
   command=[sys.executable,str(args.publisher)]+(args.args[1:] if args.args[:1]==['--'] else args.args)
   env={**os.environ,'PET_CURSOR_NORMAL_RELEASE_REPORT':str(args.report.resolve())}
   return subprocess.run(command,check=True,env=env).returncode
  print(json.dumps({k:report[k] for k in ('status','theme_count','package_count','bundle_sha256')},ensure_ascii=False));return 0
 raise SystemExit(run_verified(args.report,action))
