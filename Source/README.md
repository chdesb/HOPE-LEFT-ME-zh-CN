# HOPE LEFT ME 简体中文技术实现

适用于 Steam App ID 2268470，Windows Build ID 10896674，Unity 2020.3.36f1 Mono。

[构建与复核](BUILD.md) · [第三方依赖](THIRD_PARTY_NOTICES.md) · [MIT 许可证](LICENSE)

本目录提供 v1.0 的运行时、程序集修改、手绘语言入口、字体与资源生成、译文校验导出及打包代码。玩家安装请看[安装教程](../INSTALL.md)。

## 五个安装文件的来源

| 文件 | 对应实现 | 构建过程 |
|---|---|---|
| HLMZh.Runtime.dll | [Runtime.cs](Runtime.cs) · [draw.py](draw.py) | 从独立笔画生成四帧 PNG，作为嵌入资源编译。运行时加载中文文本，处理语言入口、界面、字体与时间卡 |
| Assembly-CSharp.dll | [Program.cs](PatchTool/Program.cs) | 校验原版程序集，使用 Mono.Cecil 插入运行时调用，检查方法和字段变化 |
| globalgamemanagers | [build_resources.py](build_resources.py) | 增加三个字体资源索引及依赖，核对未修改对象 |
| hlmzh-fonts.assets | [fonts.py](fonts.py) · [build_resources.py](build_resources.py) | 从分片重建对白字体，转换 Noto，保留 Silver，按玩家原版文件中的字体模板、材质和空纹理生成资源 |
| chinese.tra | [export.py](export.py) | 校验 638 行的顺序、占位符及富文本，输出无 BOM 的 UTF-8，使用 637 个 CRLF |

[build.py](build.py) 控制全流程。[v1.json](v1.json) 固定输入、四帧图片、字体、14 个归档条目及整包的 SHA-256。[compare.py](compare.py) 在构建完成后独立比较文件内容与 ZIP 字节。

## 字体分片

[Maru 分片与双层许可](ThirdParty/MaruMonica/README.md) 随源码提供。构建时读取 11 个未修改的 WOFF2，生成独立的对白字体子集。

## 许可范围

MIT 许可适用于此目录内自主编写的实现代码和对应说明，包括生成手绘入口的笔画程序。第三方署名、字体元数据和许可文字保留原有条款。游戏程序及资源、剧情与译文、字体、外部依赖和整个发行包均不随之改用 MIT。详见[版权声明](../COPYRIGHT.md)。
