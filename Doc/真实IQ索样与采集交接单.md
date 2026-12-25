# 连续真实Ku波段IQ的索样与采集交接单

用途：验证已迁移的OnAir Starlink detector端到端检测；不请求业务解密或用户通信内容。请提供已有真实录制或明确允许用于本地研究的短片段，理想为30秒以上连续IQ，至少满足当前Fs下四个完整包络窗口。不要提供短文件循环拼接、仅频谱/包络或重新生成帧作为真实采集。

## 发给老师/数据持有人的索样文字（仅草稿，未发送）

您好，我们已完成Starlink周期检测模块从C++到Python的独立迁移及同输入验证，现在需要补充真实环境测试。请问能否提供一段连续的Starlink Ku下行原始IQ（优先30秒以上）及Fs、RF中心、LNB LO/IF关系、I/Q排列、位宽和字节序说明？如果是16位整型或其他原始格式，我们可以按已确认参数转换为complex64并保留转换记录。也请提供大致采集时间、设备、增益、连续性/丢样情况、已知目标出现证据，以及允许本地测试和是否允许再分发的范围。我们只分析功率周期结构，不解密业务数据，最终会保留未检出及误检结果。

English draft: We are validating a standalone Python migration of a Starlink Ku-band periodic-feature detector against the original C++ implementation. Could you share a continuous raw complex-IQ excerpt, preferably at least 30 seconds, with sample rate, RF/IF center frequencies and LNB LO mapping, sample datatype, IQ ordering, endianness, and recording continuity/drop information? Please include available recording provenance and permissions for local analysis and redistribution separately. Processed envelopes, spectra and repeated short snippets cannot replace continuous raw IQ in this validation. We do not request decryption or user payload contents.

## 随文件填写

- 原文件名、下载/交接来源、作者/提供者：
- 是否允许本地研究；是否另行允许公开再分发：
- 实际采集日期/UTC起点；时钟来源；原时间戳是否校准：
- 目标Ku下行场景、目标出现/未出现的独立依据：
- 天线口径、指向、极化、LNB及LO、频谱是否翻转：
- SDR型号、实际Fs、IF中心、换算RF中心、模拟带宽、增益/AGC：
- 复数/实数、原dtype、字节序、I/Q排列、通道数、文件头/尾字节：
- 连续点数、时长、实际字节数、是否跨文件连续、丢样计数/溢出日志：
- 下采样/归一化/纠偏等已做处理（原始和派生分开）：
- 原文件SHA256；转换complex64后文件SHA256：

未确定内容填unknown；不得编造RF中心、时间或连续性来通过准入。

## 本地数据检查描述模板

下面是check_recording的描述模板，不是SigMF元数据，null尚未填写时不具备准入资格。路径、Fs、RF中心、格式和点数确认后，在工程根目录运行：

```powershell
D:/anaconda/python.exe DemoTest/check_recording.py 'D:/实习项目/提升验证/第一步_真实长IQ/新录制描述模板.json'
```

工具依据实际字节数计算点数和四窗长度；eligible只表示已声明的来源/连续性及格式、长度条件满足，不独立证明信号身份、硬件真实性或检测正确。ci16_le通过格式长度检查后仍需明确转换为complex64，不能直接交给当前cf32_le文件读取接口。
