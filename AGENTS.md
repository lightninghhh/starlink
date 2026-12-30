# 工程名称

## 中文名称
星链周期特征检测模块

## 英文名称
JXAlgSigDetectorStarlink

## 关键词
IQ信号、功率包络、周期特征检测、FFT、谐波分析

# GIT地址
https://git.code.tencent.com/JXCodeRepository/JXAlgSigDetectorStarlink.git

# 目录结构

根目录保存工程约定与构建配置。下表覆盖正式交付的每个目录；本地运行生成的缓存、构建和安装元数据不属于交付。

|目录|内容|
|---|---|
|Script|构建及维护脚本；测试生成数据仍保存在DemoTest|
|Source|功能源码|
|Source/starlink_detector|可安装命名空间包|
|Doc|规范与学习文档|
|Doc/参考文献|论文与溯源材料|
|Doc/参考文献/公开实采来源|公开实采项目原始说明与来源记录|
|Doc/演示截图|软件观察截图|
|DemoTest|验收入口及结果|
|DemoTest/Data|回归信号与噪声元数据；配套IQ按测试步骤生成|
|DemoTest/RealData|公开实采描述、包络及对照结果|
|DemoTest/cpp-reference|C++参考程序构建产物与对照输出|
|DemoTest/干净目录复现日志|干净副本运行日志归档|
|DemoTest/扩展验证|扩展边界用例输出|
|DemoTest/扩展验证/code_trace|C++中间量导出|
|DemoTest/模式级验证|模式控制契约输出|
|DemoTest/内置源验证|生成器结构统计输出|
|DemoTest/内置源增益验证|增益量化对照输出|
|DemoTest/LongSimulation|长仿真结果|
|DemoTest/LongSimulation/noise|长噪声结果|
|DemoTest/LongSimulation/signal|长信号结果|
|DemoTest/LongSimulation/noise/standalone|长噪声独立宿主输出|
|DemoTest/LongSimulation/signal/standalone|长信号独立宿主输出|
|DemoTest/standalone_file_20261224|文件输入宿主输出|
|DemoTest/standalone_noise_20261224|噪声输入宿主输出|
|DemoTest/standalone_signal_20261224|合成信号宿主输出|

## 标识约定
分发名 starlink-periodic-detector，导入命名空间 starlink_detector，命令 starlink-detector。运行界面及遥测的工程名称使用本文件定义的英文名称。源文件一文件一函数，命名空间无需初始化文件。

## 校验约定
所有维护源码（包括测试）一文件一函数，文件与函数同名，函数名使用动词开头的小写下划线形式。历史原件不作为当前交付源码；对照测试按固定提交和SHA256恢复到系统临时目录，原始署名与许可随原件保留。不得修改原件来适配本工程名称；名称差异在测试适配层单独验证。

# 功能演示视频文档

[星链周期特征检测模块_功能演示视频](Doc/星链周期特征检测模块_功能演示视频.md)
