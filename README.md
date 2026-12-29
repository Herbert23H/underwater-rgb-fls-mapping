# 水下 RGB–FLS 深度估计与三维建图

[English](README.en.md) · [仿真工具与采集管线](PIPELINE.md) · [在线播放建图视频](https://herbert23h.github.io/underwater-rgb-fls-mapping/) · [仿真样例](simulation-samples.zip) · [3DGS 新视角](#3dgs-重建与新视角渲染) · [评估协议](EVALUATION.md)

用同步的水下 RGB、前视声呐（FLS）和相机位姿恢复公制深度，把不同航点的观测对齐成彩色三维地图，并从重建场景渲染未参与拟合的新视角。**1080p · 30 fps** 演示重采了同一片珊瑚礁，左侧对照 RGB 和 FLS，右侧显示 AUV 第三人称追踪画面和俯视航线。中间回放在线地图的累积，随后展示离线点云环视，并从 **0:52** 起接上同一礁区的 3DGS 连续渲染。

[![点击打开珊瑚礁建图播放器，中间为彩色点云，左侧为 RGB 与声呐，右侧为 AUV 追踪画面和俯视航线](assets/demo/mapping-dashboard.png)](https://herbert23h.github.io/underwater-rgb-fls-mapping/)

[浏览器在线播放](https://herbert23h.github.io/underwater-rgb-fls-mapping/) · [下载 MP4](https://herbert23h.github.io/underwater-rgb-fls-mapping/mapping-demo.mp4) · [查看最终礁体高清近景](mapping-final.png)

**可运行的工业仿真工具**覆盖 GLB 生成和网格检查、UE5 导入尺寸核对、自动航迹候选、四水体采集验收和小批量发布。工具页附工业涵管资产、实采样例、实际生产批次记录与一组失败排查案例。 [打开工具页](PIPELINE.md)

## 从采集到新视角

| 阶段 | 做法和输出 | 查看 |
| --- | --- | --- |
| **1. 数据集** | HoloOcean 同步采集 RGB、FLS、相机位姿与仿真深度真值。在四种水体 W0–W3 下复采，并按航迹家族划分训练、验证与测试。当前研究索引共 **15,689** 个样本，Train / Val / Test 为 **10,945 / 2,344 / 2,400**。 | [公开的 6 帧样例](simulation-samples.zip) |
| **2. 标定与同步** | 按仿真 tick 配对传感器数据。使用相机内参反投影像素，用 RGB–FLS 外参关联两种观测，再用逐帧位姿把三维点变换到统一坐标。 | [逐帧标定样例](assets/calibration/simulated-rig-example.json) · [坐标与单位](EVALUATION.md#标定和坐标) |
| **3. 公制深度估计** | RGB 提供图像结构与全视场覆盖，FLS 在声学视场和量程内提供距离证据，融合后输出相机全图的公制光轴深度。 | [珊瑚礁](depth-reef.png) · [直升机](depth-helicopter.png) |
| **4. 点云配准与拼接** | 根据已知位姿将逐帧彩色点云配准到同一坐标系。在线版按历史视角确认几何，停采后结合前后视角细化，经体素融合分别导出两份彩色 PLY。 | [建图回放](https://herbert23h.github.io/underwater-rgb-fls-mapping/) · [留出视角对比](mapping-comparison.png) |
| **5. 3DGS 渲染** | 在参考航点将 RGB–FLS 深度反投影到统一坐标，初始化高斯中心。比较前馈生成与逐场景优化在留出视角的画质、几何误差和首次出图时间。 | [前馈与优化对照](assets/3dgs/matched-reef.jpg) · [高斯场景 PLY](assets/3dgs/reef-w3-gaussians.ply) |

## 数据覆盖与仿真标定

数据涵盖自然海床、珊瑚礁、沉船和工业设施，沿不同航迹采集。四种水体复用航点和几何，包含偏色、雾化或微光条件。同一航迹家族及其水体版本归入同一划分，部分工业设施整组留出用于测试。

![真实仿真采集图像，同一珊瑚航点的四种水体](assets/dataset/same-waypoint-four-waters.jpg)

![仿真数据覆盖的珊瑚碎石海床、微光礁区和工业涵管](assets/dataset/scene-coverage.jpg)

固定仿真传感器组由 RGB、参考深度、前视声呐与位姿观测组成。标定样例给出原始 **768 × 432** 相机的内参、FLS 原生分箱、各传感器相对机体和世界的变换，以及从 RGB 光学坐标到 FLS 坐标的外参。两传感器同下俯 **15°**，横向相距 **0.10 m**。数值来自固定仿真配置与同装位姿探针核验。 [查看标定字段、坐标方向和距离定义](EVALUATION.md#标定和坐标)

## 深度效果

下面是两条 W1 仿真航迹的固定视角。每组按相同色标对比真值、纯 RGB 和 RGB–FLS。颜色表示相机光轴方向的距离，FLS 图展示回波强度。六个样例适合检查局部效果，整体性能由独立的留出视角评估。

![珊瑚礁样例的 RGB、FLS、参考深度、纯 RGB 和 RGB–FLS 深度](depth-reef.png)

[查看直升机序列的深度对比](depth-helicopter.png)

## 建图质量和处理速度

| 珊瑚礁仿真环视 | 在线历史确认 | 停采后离线细化 |
| --- | ---: | ---: |
| 30 个留出视角，共同覆盖像素的深度 AbsRel ↓ | 0.0839 | **0.0732** |
| 深度落入容差的有效像素占比 ↑ | 24.02% | **36.20%** |
| 完整彩色地图顶点 | 9,966,535 | 11,540,222 |

表格来自之前的并行采集验收。301 个同步包覆盖一圈，270 帧用于建图、30 帧留作验证，另有 1 帧与起点闭合重复。地图以 1 cm 体素融合。在两版都投到的位置上计算 AbsRel，也就是绝对深度误差除以真值深度后取平均。准确覆盖率的分母包含没投到点的有效像素，深度容差取 **0.12 m 和真值深度 3.5% 的较大值**。

本机 RTX 3080 并行采集和建图时，输入文件就绪到预览发布的延迟中位数为 **238 ms**，P95 为 **472 ms**。该次仿真实际输出约 **0.91 Hz**。把录制输入按 **5 Hz** 连续释放时会排队，预览发布 P95 为 **3.97 s**。这些时间截至预览数据发布，浏览器轮询与显示刷新另计。在该次实际采集中，停采到离线全图可用约 **60 秒**。

[查看留出视角的建图对比](mapping-comparison.png) · [验收指标与字段说明](EVALUATION.md)

## 3DGS 重建与新视角渲染

配对评估覆盖测试集 **66 条航迹，每条用 3 个参考航点和 1 个留出视角**。两组共享 RGB–FLS 深度、相机参数、初始高斯点数和渲染分辨率。下图展示同一协议下的礁区与工业涵管留出结果，颜色深度使用各行对应场景的统一刻度。

[![礁区留出视角的参考、前馈和逐场景优化渲染](assets/3dgs/matched-reef.jpg)](assets/3dgs/matched-reef.jpg)

[![工业涵管留出视角的参考、前馈和逐场景优化渲染](assets/3dgs/matched-culvert.jpg)](assets/3dgs/matched-culvert.jpg)

| 66 条仿真测试航迹 | 轻量前馈 3DGS | 逐场景优化 3DGS |
| --- | ---: | ---: |
| 深度 AbsRel ↓ | 0.13406 | **0.12127** |
| RGB PSNR ↑ | 25.21 dB | **26.46 dB** |
| 有效覆盖率 ↑ | 98.60% | **98.99%** |
| 首次出图 P50 ↓（含深度推理） | **0.255 s** | 5.778 s |
| 首次出图 P95 ↓（含深度推理） | **0.392 s** | 9.683 s |

逐场景优化在 66 条航迹中改善了 52 条的深度误差，平均 AbsRel 下降 **9.5%**，平均 PSNR 提升 **1.26 dB**。若想在 3DGS 查看器中交互浏览，可下载独立的 **W3 珊瑚礁拟合场景**。该场景按 6 个参考视角拟合，另留 3 个视角用于评估。 [下载高斯 PLY](assets/3dgs/reef-w3-gaussians.ply) · [查看该 W3 场景对比图](assets/3dgs/reef-w3-heldout.png) · [评估口径](EVALUATION.md#3dgs-留出视角)

## 下载后能做什么

公开样例包提供珊瑚礁和直升机场景各 **3 个配对帧**，包括 RGB、FLS 强度、相机位姿与内参、真值深度和两种深度推理结果。以下命令重算样例误差，并演示单帧反投影和三帧位姿配准。

```bash
python -m pip install numpy
python replay_samples.py simulation-samples.zip --ply preview.ply
python replay_samples.py simulation-samples.zip --scene reef --ply reef-map.ply
```

第二条导出命令把同一礁区的三个航点变换到统一的公制坐标，用默认 **1 cm** 体素去重，保留逐点 RGB。输出可在 CloudCompare 中打开。示例直接读取保存的深度预测。当前公开内容为仿真样例、回放与导出脚本、评估说明、渲染对照和一份拟合好的高斯场景。真机运行和物体尺寸测量仍需独立验证。
