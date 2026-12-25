# 第一步真实长IQ数据准入结果

## 本轮实际状态

完成了检索、来源分类、现有文件物理审计和准入工具测试，但尚未取得满足条件的连续真实长Ku IQ。因此第一步“获取合格长录制”的退出条件未满足，不能开始宣称真实端到端阳性成功。没有改检测算法或降低门限，没有循环拼接已有短文件，没有上传。

总计划见[提升计划](真实环境验证与模块提升计划.md)。候选事实、URL和状态见[机器清单](../DemoTest/long_iq_candidates.json)。这是本轮核实范围的结论，不是声称互联网上不存在其他长录制。

## 已执行的检查

对现有两个文件重新计算实际字节数、N、T及SHA256：UT为12500000点/250Msps=0.05秒；UCSD为5000000点/50Msps=0.1秒。都未满足四窗约1.31072秒。原SHA256与历史记录一致，没有把格式读通记为检测成功。证据见[实际文件审计](../DemoTest/existing_iq_admission.json)。

新增DemoTest/check_recording.py，明确要求本地文件、格式、Fs、RF中心、排列、shape、来源、真实采集/连续性声明及点数；根据物理文件核对，不依赖requested_nsamps。新增check_admission.py执行11项准入工具用例，通过四窗恰好满足/少一点、截断、元数据计数冲突、错误shape/排列、不同系统、不连续、非实采及缺失文件等检查；测试使用稀疏字节夹具，不是RF信号，更不是新实采。见[工具测试](../DemoTest/admission_checks.json)。工具只检查声明与格式/长度，不确认身份。

## 本轮找到的主要来源及处理

|来源|核查结果|本轮处理|
|---|---|---|
|UT exemplar|已有原始IQ仅0.05秒|保留短样本，不能凑长|
|UCSD snippets|已读取目录，只有既有0.1秒片段|不把30秒处理耗时当录制时长|
|UCSD五段30秒包络|是前级处理后的包络|保留阶段对照，不造IQ相位|
|Zenodo英国按月监测|已下载README/绘图脚本，数据是频率—功率扫描|排除为本次原始IQ阳性输入|
|UT课程starlink_ku|元数据N=12500000000、Fs250Msps声明50秒，目录.bin约95M，按sc16约0.1秒|只记录疑点；实际精确字节数未下载，不能判为已验明短文件，更不能接纳为50秒|
|UT1009帧MAT|说明明确为纠相/定时后的频域符号|不重构缺失时域段来冒充实采|
|misaka公开项目|当前README说明原24ms文件暂不可用，替换链接为同一UT50ms|不重复算成独立新数据|
|Starlink DTC长录制线索|约2GHz LTE，与Ku帧间隙不同|不能作为本目标阳性|
|Wisconsin/SpectrumX研究|海报报告约85分钟、170个30秒片段；所读海报无直接IQ下载链接|有价值的索样线索，未取得数据，不套用其准确率|
|Starlink PNT软件项目|有采集/模拟代码，不等于提供真实录制|不将生成或模拟输出改名为真实IQ|

[Zenodo数据页](https://zenodo.org/records/8400658)及本轮读到的README支持其扫描数据分类。原README和绘图代码保存在工程外“提升验证/第一步_真实长IQ”，只阅读未执行第三方脚本。

[UT课程目录](https://rnl-data.ae.utexas.edu/datastore/spaceSystemsSigProcCourse/)和[元数据](https://rnl-data.ae.utexas.edu/datastore/spaceSystemsSigProcCourse/starlink_ku.json)存在上述文件大小/声明长度疑点。下载尝试遇到证书链验证及本机代理连接错误，没有关闭TLS校验；网页可读内容与本地二进制取得是两件事。实际文件是否缺段需要后续取得后核验，当前unknown。

[UT帧数据说明](https://rnl-data.ae.utexas.edu/datastore/supplementaryMaterial/qin-starlink-pilots/exemplar-frames-data/EXEMPLAR_FRAMES_GUIDE.txt)解释其频域/归一化后数组。[当前GitHub项目说明](https://github.com/misaka666/Starlink-Downlink-Analysis)提供数据变更信息，避免沿用搜索摘要中已失效的旧链接。

[SpectrumX研究海报](https://www.spectrumx.org/wp-content/uploads/2025/10/Tanveer_SpectrumX_Fall2025.pdf)给出长录制研究线索，但不是已下载的数据集或本模块检测效果证据。

## 继续推进的具体入口

已准备[索样与采集交接单](真实IQ索样与采集交接单.md)，包括可直接给老师/持有人的中英文索样草稿、逐字段采集信息和本地检查命令。没有发送任何消息。拿到文件时先确认许可及元数据，再核验实际长度，最后才进入计划第二步C++/Python端到端对照。

本轮未修改Source，原完整迁移候选包及manifest原样保留。新增计划和准入材料尚未重新打包，不将旧包冒称包含本轮增强证据；真实长IQ取得及真实检测效果仍标为未完成。
