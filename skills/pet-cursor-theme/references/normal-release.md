# 普通款统一打包与发布门禁

普通款批次、犬种和单款的正式发布都经过以下入口。本规范采用现有常规款双视图和Windows三入口模板，规则机器清单见[normal-release-policy.json](normal-release-policy.json)。

## 输入与打包

输入JSON列明本次授权款式、中文品种和颜色、三系统已确认源ZIP、各源ZIP的SHA256，以及Mousecape工具与许可。可选extras只放本批离线预览等明确交付内容。先完成源素材和平台格式验证；统一打包器只包装，不能改动ANI/CUR、CAPE、Xcursor、热点或时序。

输入骨架如下；所有SHA256必须是对应文件的实际摘要。相对路径从输入JSON所在目录解析，不允许靠扫描整个工作区自动收集无关素材。

```json
{
  "schema": 1,
  "id": "normal-batch",
  "name": "本批常规款三系统包",
  "themes": [{
    "slug": "approved-theme",
    "breed": "品种",
    "color": "颜色",
    "name": "品种 · 颜色",
    "packages": {
      "Windows": {"path": "来源-Windows.zip", "sha256": "实际摘要"},
      "macOS": {"path": "来源-macOS.zip", "sha256": "实际摘要"},
      "银河麒麟_统信UOS通用": {"path": "来源-麒麟.zip", "sha256": "实际摘要"}
    }
  }],
  "tools": {
    "Mousecape_1813.zip": {"path": "工具/Mousecape_1813.zip", "sha256": "实际摘要"},
    "Mousecape-LICENSE.txt": {"path": "工具/Mousecape-LICENSE.txt", "sha256": "实际摘要"}
  },
  "extras": []
}
```

```powershell
python scripts/package_normal_release.py --spec INPUT.json --output OUTPUT
```

输出包含`single`单款包、`systems`系统合集、最终双视图ZIP及`release-report.json`。最终用户ZIP结构：

```text
批次/
  01_按犬种分类（犬种→系统→颜色）/犬种/系统/犬种-颜色/犬种-颜色-系统.zip
  02_按系统分类_B种全套N款（系统→犬种→颜色）/系统/犬种/犬种-颜色/犬种-颜色-系统.zip
  说明.txt
```

系统名固定为Windows、macOS、银河麒麟_统信UOS通用。各系统目录放对应TXT安装说明；Mac目录同时放Mousecape_1813.zip及Mousecape-LICENSE.txt，麒麟/UOS分别提供说明。工具仅随普通款实际交付包按既有许可附带，不放入Skill本身。

双视图目录沿用现有普通款模板全名；B/N由本次真实犬种数和款式数计算，不手写沿用上批数量。

Windows单款内部为中文品种-颜色目录，根部只有01安装、02修改大小、03恢复三个CMD入口及使用说明；运行文件置于theme/。默认48px，32/48/64/96/128调整只作用于当前款式，保留Win7兼容分派。Mac保留实际系统映射和ArrowS/IBeamS，不能声称有全部Windows原生状态。用户包不夹带开发报告、README.md或构建脚本；运行必需的manifest.json保留。

## 独立验证与发布

校验器不导入打包器。它直接读取最终ZIP和内部单款ZIP，对照规范检查目录、中文命名、系统说明、工具及许可、运行依赖、全部尺寸和状态映射；逐字节比对原始指针素材，并确认两种视图、系统合集和独立单款一致。

```powershell
python scripts/verify_normal_release.py --require-report OUTPUT/release-report.json
python scripts/release_normal_release.py --report OUTPUT/release-report.json --publisher AUTHORIZED_PUBLISHER.py -- ARGS
```

发布入口必须先回读当前报告，再核对来源、最终包、各系统包和单款的SHA256，以及Skill、策略、模板、校验器的哈希，并重新运行独立校验。任一步失败就抛错退出，不调用上传、Git提交或README更新。已有发布脚本也须在每个外部写操作入口调用`require_release`，不能绕开校验直接调用Git/上传函数。通过文件检查不等于桌面实装或视觉验收，报告要分别记载。

规则改变时同步更新机器清单、校验器和回归测试，再重新生成报告，不能只改Skill文字。此门禁约束项目发布脚本；它不等同于GitHub服务器端的分支保护，也不能防止人故意修改代码绕过检查。

## 回归检查

```powershell
python -m unittest discover -s scripts -p test_normal_release.py -v
```

测试覆盖正确包、旧简化包、缺双视图、缺许可、缺恢复入口、素材被替换、包或来源被修改、报告被改以及未校验时禁止执行发布回调。不要用打包器的“生成成功”替代这些独立检查。
