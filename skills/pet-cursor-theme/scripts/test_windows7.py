"""Compatibility dispatch and legacy preflight; never apply live cursors."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import uuid
import unittest
from cursor_launchers import write_launchers

ROOT = Path(__file__).resolve().parent


@unittest.skipUnless(os.name == 'nt', 'Windows PowerShell integration')
class Windows7Tests(unittest.TestCase):
    def setUp(self):
        checks = ROOT.parents[1] / '.build-checks'
        checks.mkdir(exist_ok=True)
        self.temp = checks / ('pet-win7-' + uuid.uuid4().hex)
        self.root = self.temp / '主题 & 空格!'
        self.root.mkdir(parents=True)

    def tearDown(self):
        assert self.temp.resolve().is_relative_to((ROOT.parents[1] / '.build-checks').resolve())
        shutil.rmtree(self.temp)

    def ps(self, code, legacy=True):
        runner = self.root / 'test.ps1'
        runner.write_text("trap { [Console]::Error.WriteLine($_.Exception.ToString()); exit 1 }\n$ErrorActionPreference='Stop'\n" + code + "\nif(-not $?){exit 1}; if($LASTEXITCODE){exit $LASTEXITCODE}\n", encoding='utf-8-sig')
        return subprocess.run(['powershell', *(['-Version', '2'] if legacy else []), '-NoProfile', '-ExecutionPolicy', 'Bypass',
                               '-File', str(runner)], capture_output=True, timeout=30)

    def library(self):
        self.assertTrue((ROOT / 'windows7-theme.ps1').exists(), 'Missing Win7 implementation')
        return ". '%s' -LibraryOnly\n" % (ROOT / 'windows7-theme.ps1')

    def fixture(self, folder=None, name='test'):
        folder = folder or self.root
        roles = ['Arrow','Help','AppStarting','Wait','Crosshair','IBeam','NWPen','No',
                 'SizeNS','SizeWE','SizeNWSE','SizeNESW','SizeAll','UpArrow','Hand','Pin','Person']
        (folder / 'cursor.ani').write_bytes(b'preflight fixture')
        manifest = dict(name=name, states=[dict(role=r, variants={'48': 'cursor.ani'}) for r in roles])
        (folder / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False), encoding='utf-8-sig')
        return manifest

    def test_dispatch_preserves_modern_arguments_and_errors(self):
        self.assertTrue((ROOT / 'windows-entry.ps1').exists(), 'Missing PS2-compatible entry')
        shutil.copy2(ROOT / 'windows-entry.ps1', self.root)
        (self.root / 'install-theme.ps1').write_text(
            "[CmdletBinding(SupportsShouldProcess)]param($Size,[switch]$OpenPointerSettings)\n"
            "if($Size -ne 96 -or -not $OpenPointerSettings -or -not $WhatIfPreference){throw 'Lost arguments'}\n",
            encoding='ascii')
        r = self.ps("& '%s' -Script install-theme.ps1 -Size 96 -OpenPointerSettings -WhatIf\n" % (self.root / 'windows-entry.ps1'), legacy=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        (self.root / 'install-theme.ps1').write_text("throw 'fixture failure'", encoding='ascii')
        self.assertNotEqual(self.ps("& '%s' -Script install-theme.ps1\n" % (self.root / 'windows-entry.ps1'), legacy=False).returncode, 0)

    def test_win7_selection_uses_os_even_with_upgraded_powershell(self):
        self.assertTrue((ROOT / 'windows-entry.ps1').exists(), 'Missing compatibility dispatcher')
        code = "$t=$null;$e=$null;$a=[System.Management.Automation.Language.Parser]::ParseFile('%s',[ref]$t,[ref]$e);" % (ROOT / 'windows-entry.ps1')
        code += "$f=$a.Find({param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Test-Windows7Runtime'},$true);. ([scriptblock]::Create($f.Extent.Text));"
        code += "if(-not (Test-Windows7Runtime ([version]'6.1') 5)){throw 'Win7 PS5 misrouted'};if(Test-Windows7Runtime ([version]'10.0') 5){throw 'Modern OS misrouted'}"
        r = self.ps(code, legacy=False)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_plan_has_15_roles_and_preserves_json_unicode(self):
        self.fixture(name='柴犬 · 白柴')
        r = self.ps(self.library() + "$p=Get-Windows7CursorPlan '%s' 48; if($p.Name -cne '柴犬 · 白柴' -or $p.Roles.Count -ne 15 -or $p.Paths.ContainsKey('Pin') -or $p.Paths.ContainsKey('Person')){throw 'Bad legacy plan'}" % self.root)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_missing_or_unsafe_source_and_duplicate_role_fail_preflight(self):
        original = self.fixture()
        cases = []
        for relative in ['../outside.ani', 'missing.ani']:
            m = json.loads(json.dumps(original))
            m['states'][0]['variants']['48'] = relative
            cases.append(m)
        m = json.loads(json.dumps(original)); m['states'][0]['role'] = 'Help'; cases.append(m)
        for manifest in cases:
            (self.root / 'manifest.json').write_text(json.dumps(manifest), encoding='utf8')
            self.assertNotEqual(self.ps(self.library() + "Get-Windows7CursorPlan '%s' 48 | Out-Null" % self.root).returncode, 0)

    def test_legacy_dry_run_creates_no_installation_and_catalog_preflights_all(self):
        self.fixture()
        local = self.root / 'appdata'
        code = self.library() + "$env:LOCALAPPDATA='%s'; Install-Windows7Cursor '%s' 48 -WhatIf; if(Test-Path -LiteralPath $env:LOCALAPPDATA){throw 'Dry run wrote files'}" % (local, self.root)
        r = self.ps(code)
        self.assertEqual(r.returncode, 0, r.stderr)
        catalog = []
        for slug in ['one', 'two']:
            folder = self.root / slug; folder.mkdir(); self.fixture(folder, slug)
            catalog.append(dict(id=slug, name=slug, family='shiba'))
        (self.root / 'catalog.json').write_text(json.dumps(catalog), encoding='utf8')
        r = self.ps(self.library() + "Get-Windows7CatalogPlans '%s' shiba 48 | Out-Null" % self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        (self.root / 'two/cursor.ani').unlink()
        self.assertNotEqual(self.ps(self.library() + "Get-Windows7CatalogPlans '%s' shiba 48 | Out-Null" % self.root).returncode, 0)

    def test_current_only_matching_rejects_ambiguity_and_unknown(self):
        for slug in ['one', 'two']:
            folder = self.root / slug; folder.mkdir(); self.fixture(folder, slug)
        r = self.ps(self.library() + "$p=Find-Windows7CurrentTheme '%s' one; if((Split-Path -Leaf $p) -ne 'one'){throw 'Wrong theme'}" % self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotEqual(self.ps(self.library() + "Find-Windows7CurrentTheme '%s' unknown" % self.root).returncode, 0)
        self.fixture(self.root / 'two', 'one')
        self.assertNotEqual(self.ps(self.library() + "Find-Windows7CurrentTheme '%s' one" % self.root).returncode, 0)

    def test_ps2_backup_roundtrip_preserves_types_and_rejects_incomplete_backup(self):
        code = self.library() + r'''
$records = @()
foreach($name in (@('') + @(Get-Windows7Roles) + @('Scheme Source'))) {
    $records += New-Object PSObject -Property @{name=$name;exists=$true;kind='ExpandString';value='%SystemRoot%\Cursors\aero_arrow.cur'}
}
$records[-1].kind='DWord'; $records[-1].value=1
$backup=New-Object PSObject -Property @{version=1;records=$records}
$path=Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) '备份 [1].xml'
Write-Windows7Backup $path $backup
$copy=Read-Windows7Backup $path
Assert-Windows7Backup $copy
if($copy.records[-1].value -ne 1 -or $copy.records[0].value -cne $records[0].value){throw 'Backup changed values'}
$copy.records=@($copy.records[0]); $rejected=$false
try { Assert-Windows7Backup $copy } catch { $rejected=$true }
if(-not $rejected){throw 'Accepted incomplete backup'}
'''
        r = self.ps(code)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_ps2_install_restore_and_failed_apply_roll_back_with_in_memory_registry(self):
        """Run the real installer, substituting only registry and native writes."""
        self.fixture(name='first')
        other = self.root / 'other'; other.mkdir(); self.fixture(other, 'second')
        fixture = self.root / 'legacy-fixture.ps1'
        fixture.write_text((ROOT / 'windows7-theme.ps1').read_text().replace(
            '[Microsoft.Win32.Registry]::CurrentUser', '[PetTestRegistry]::CurrentUser'), encoding='utf-8-sig')
        code = r'''
Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using Microsoft.Win32;
public sealed class PetTestKey {
 public Dictionary<string,object> Values=new Dictionary<string,object>();
 public Dictionary<string,RegistryValueKind> Kinds=new Dictionary<string,RegistryValueKind>();
 public string[] GetValueNames(){string[] r=new string[Values.Count]; Values.Keys.CopyTo(r,0);return r;}
 public object GetValue(string n){return Values.ContainsKey(n)?Values[n]:null;}
 public object GetValue(string n,object d,RegistryValueOptions o){return Values.ContainsKey(n)?Values[n]:d;}
 public RegistryValueKind GetValueKind(string n){return Kinds[n];}
 public void SetValue(string n,object v,RegistryValueKind k){Values[n]=v;Kinds[n]=k;}
 public void DeleteValue(string n,bool fail){Values.Remove(n);Kinds.Remove(n);}
 public void Flush(){} public void Close(){}
}
public sealed class PetTestRoot {
 public PetTestKey Cursors=new PetTestKey(); public PetTestKey Schemes=new PetTestKey();
 public PetTestKey OpenSubKey(string n){return n.EndsWith("Schemes")?Schemes:Cursors;}
 public PetTestKey OpenSubKey(string n,bool write){return OpenSubKey(n);}
 public PetTestKey CreateSubKey(string n){return OpenSubKey(n);}
}
public static class PetTestRegistry { public static PetTestRoot CurrentUser=new PetTestRoot(); }
public static class PetWindows7Native {
 public static bool FailApply=false; public static int Applies=0;
 public static void Refresh(){}
 public static void Cursor(string p,uint id,int size,bool apply){
  if(id==32671 || id==32672)throw new Exception("Unsupported role");
  if(apply){Applies++;if(FailApply)throw new Exception("Injected native failure");}
 }
}
'@
'''
        code += ". '%s' -LibraryOnly\n$env:LOCALAPPDATA='%s'\n" % (fixture, self.root / 'appdata')
        code += r'''
$k=[PetTestRegistry]::CurrentUser.Cursors
$k.SetValue('','original',[Microsoft.Win32.RegistryValueKind]::String)
$k.SetValue('Arrow','%SystemRoot%\Cursors\aero_arrow.cur',[Microsoft.Win32.RegistryValueKind]::ExpandString)
$k.SetValue('Scheme Source',2,[Microsoft.Win32.RegistryValueKind]::DWord)
'''
        code += "Install-Windows7Cursor '%s' 48\n" % self.root
        code += r'''
if($k.GetValue('') -cne 'first' -or [PetWindows7Native]::Applies -ne 15){throw 'Install failed'}
$baseline=Resolve-Windows7Backup
$oldArrow=$k.GetValue('Arrow')
'''
        code += "Install-Windows7Cursor '%s' 48\n" % other
        code += r'''
if((Resolve-Windows7Backup) -cne $baseline){throw 'Lost original baseline on theme switch'}
$arrow=$k.GetValue('Arrow')
[PetWindows7Native]::FailApply=$true
$rejected=$false
'''
        code += "try { Install-Windows7Cursor '%s' 48 } catch { $rejected=$true }\n" % self.root
        code += r'''
if(-not $rejected -or $k.GetValue('') -cne 'second' -or $k.GetValue('Arrow') -cne $arrow){throw 'Failed install did not roll back'}
$scheme=[PetTestRegistry]::CurrentUser.Schemes.GetValue('first')
if(-not $scheme.StartsWith((Split-Path -Parent $oldArrow))){throw 'Saved scheme did not roll back'}
[PetWindows7Native]::FailApply=$false
Restore-Windows7Cursor
if($k.GetValue('') -cne 'original' -or $k.GetValue('Arrow') -cne '%SystemRoot%\Cursors\aero_arrow.cur' -or $k.GetValue('Scheme Source') -ne 2){throw 'Restore lost original values'}
if($k.GetValueNames().Count -ne 3 -or $k.GetValueKind('Arrow') -ne [Microsoft.Win32.RegistryValueKind]::ExpandString){throw 'Restore failed to remove originally absent roles or preserve registry kind'}
'''
        r = self.ps(code)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_real_cmd_win7_branch_and_exit_codes_under_ps2(self):
        self.fixture()
        write_launchers(self.root)
        # A modern script must never even be parsed on the legacy route.
        (self.root / 'install-theme.ps1').write_text("throw 'wrong runtime'", encoding='ascii')
        cmd = self.root / '安装鼠标主题.cmd'
        cmd.write_bytes(cmd.read_bytes().replace(
            b'if not errorlevel 1 goto pet_windows7', b'goto pet_windows7').replace(
            b'powershell.exe" -NoLogo', b'powershell.exe" -Version 2 -NoLogo'))
        env = os.environ.copy(); env['LOCALAPPDATA'] = str(self.root / 'appdata')
        def run():
            return subprocess.run(['cmd', '/d', '/c', 'call', str(cmd), '--check'],
                                  env=env, capture_output=True, timeout=30)
        r = run()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse((self.root / 'appdata').exists())
        (self.root / 'manifest.json').unlink()
        r = run(); self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        (self.root / 'windows7-theme.ps1').unlink()
        r = run(); self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main()
