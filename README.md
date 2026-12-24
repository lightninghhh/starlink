# 星链周期特征检测模块

要求 Python 3.12 或更新版本。已验证 Windows 上的 Python 3.12 和 3.13。

```powershell
python -m pip install "git+https://github.com/lightninghhh/starlink.git@python-package"
```

也可下载 python-package 分支的 ZIP，解压后在目录中运行 `python -m pip install .`。

```python
from starlink_detector import create_mode, feed_mode, read_telemetry
from starlink_detector import create_generator, generate_samples, format_summary

fs = 6_000_000
mode = create_mode(sample_rate_hz=fs, center_frequency_hz=11_325_000_000)
source = create_generator(fs, snr_db=10)
remaining = 2 * fs
while remaining:
    iq = generate_samples(source, min(65_536, remaining))
    feed_mode(mode, iq, iq.size)
    remaining -= iq.size
print(format_summary(read_telemetry(mode)))
```

也可以直接把自己的 NumPy 一维 complex64 数组分块交给 feed_mode。每个元素为 I+jQ，点数必须等于数组长度。连续块复用同一个 mode。中心频率以 Hz 给出。使用 `read_iq` 可读取配套的 cf32_le SigMF 文件。

命令行入口为 `starlink-detector --help`，可读取文件或生成测试信号，并输出遥测与图形。模块检测约750 Hz的功率周期特征。实采准确率待验证。

Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
