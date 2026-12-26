# 从源码重建 v1.0

目标 ZIP 为 `HOPE-LEFT-ME-zh-CN-v1.0.zip`，927151 字节。SHA-256 为 `a948c043f9ecaba58085dcf96be255bcacad5d8cda81e41eaed42540a82d6c28`。

使用 Windows x64、CPython 3.13.14（zlib 1.3.1）、安装在 Program Files 下的 .NET SDK 10.0.302。以普通用户打开 PowerShell，进入包含 Source 的目录。构建脚本不联网。请保留源码原始字节，避免编辑器或版本管理工具自动统一换行。

## 1. 准备环境

将 v1.0 发行 ZIP 放到当前目录。将下方游戏路径改为自己的干净原版 Hope Left Me_Data 目录。已安装汉化时可另建隔离目录，按 [v1.json](v1.json) 的 game 表复制相应文件，两个修改过的文件请使用同版本原版备份。无需覆盖实际游戏。

```powershell
$data = 'D:\SteamLibrary\steamapps\common\hope left me\Hope Left Me_Data'
$zip = 'HOPE-LEFT-ME-zh-CN-v1.0.zip'
$work = Join-Path $env:TEMP ('hlm-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $work | Out-Null
$inputs = Join-Path $work 'inputs'
$out = Join-Path $work 'result'
$sources = Get-Content -Raw Source/sources.json | ConvertFrom-Json
Get-FileHash $zip -Algorithm SHA256
```

先确认 SHA-256 一致。以下两条路径任选其一，每次从新的工作目录开始。

## 2A. 使用现有发行包内的字体

适合希望核查 DLL、资源构建和打包过程的玩家。只需另外取得 Mono.Cecil。此方式从已校验的 ZIP 读取译文、说明、许可和三份 TTF，不读取发行版的两个 DLL 或 globalgamemanagers。字体资源文件用原版模板重新生成。此方式不能验证 WOFF2 到 TTF 的转换。

```powershell
python -B Source/prepare.py $zip $inputs --reuse-fonts
$cecil = 'mono.cecil.0.11.6.nupkg'
Invoke-WebRequest -Uri $sources.$cecil -OutFile (Join-Path $inputs $cecil)
python -B Source/build.py --data $data --inputs $inputs --out $out --reuse-fonts
```

## 2B. 从字体分片构建

[11 个 Maru 分片](ThirdParty/MaruMonica/README.md) 已随源码提供，构建会直接核对并读取，不需要联网取得这些分片。另需 Noto WOFF2、原版 Silver TTF、Mono.Cecil 和两项 Python 依赖。下载来源见 [sources.json](sources.json)。[Silver](https://poppyworks.itch.io/silver) 使用上传编号 19628286 的原字体。任何来源的输入都必须通过 v1.json 校验。

```powershell
python -m venv "$work/venv"
$py = "$work/venv/Scripts/python.exe"
& $py -m pip install --only-binary=:all: --require-hashes -r Source/requirements.txt
& $py -B Source/prepare.py $zip $inputs
foreach ($name in 'mono.cecil.0.11.6.nupkg','noto-sans-sc.woff2') {
    Invoke-WebRequest -Uri $sources.$name -OutFile (Join-Path $inputs $name)
}
```

将 Silver 原字体命名为 Silver-official.ttf，放入 $inputs 根目录，然后运行以下命令。

```powershell
& $py -B Source/build.py --data $data --inputs $inputs --out $out
```

此路径的 prepare.py 只读取发行包内的文本、许可及说明。也可完全跳过 prepare.py，以独立归档的 translation.json（L001 至 L638，双空格缩进、UTF-8、CRLF）、licenses 下四份许可和发行时的 INSTALL.md、CREDITS.md、COPYRIGHT.md 组成相同输入。使用发行时版本，后续更新的仓库文档可能不同。构建本身无需指定发行 ZIP。

## 3. 复核

```powershell
python -B Source/compare.py $zip (Join-Path $out $zip)
```

成功时应看到 14 个条目和整个 ZIP 的 equal 均为 true。构建会检查原始输入、字体与四帧图片、两个 DLL 和归档内容，生成 files 目录、resource-report.json 与 ZIP。请勿将整个工作目录覆盖进游戏。

[v1.json](v1.json) 固定了字节级目标。任一校验失败时先核对原版、工具链、换行、输入文件及压缩库。输出目录必须不存在，不要用 Python -O 或设置 PYTHONOPTIMIZE。构建成功只证明文件与 v1.0 一致，不能替代实机测试。
