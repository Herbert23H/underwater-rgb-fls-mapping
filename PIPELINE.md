# 工业巡检仿真数据管线

[English quick start](#english-quick-start) · [项目总览](README.md) · [采集验收记录](examples/production-evidence.json)

这条管线解决的问题是，如何把水下设施从一个可查看的 3D 模型，变成能批量采集、跨水体比较、按设施留出的多传感器数据。项目中我负责设施与场景设计、采样策略、质量门槛和回归验收。Python 和 UE 编辑器脚本的实现有 Codex 辅助。

**一个影响全链路的决定**是让四种水体共用几何和航点。不同高度的管线、不同管径的涵洞、遮挡与间隙都由同一场景提供。改变水体时，按同一站点核对位姿、原始深度和声呐，才能把配对图像中的变化主要归于光学条件。数据划分也按完整设施和航迹管理，避免把同一设施的水体变体拆到训练与测试两侧。

## 资产生成、导入与质量检查

工业场景通过脚本生成 **18 个 GLB 资产文件**，包括管汇、压力舱和并列涵管。仓库附带实际使用的[并列涵管 GLB](examples/ParallelBypassCulverts.glb)和一个可重新生成的简化圆涵管。可以查看网格实例数、三角面数、包围盒、退化面和绕序，并检查每个 GLB primitive 是否提供法线和第一组 UV。

从仓库根目录运行，依赖 Python 3.10+。

```bash
python -m pip install numpy trimesh
python tools/mesh_qa.py generate demo-culvert.glb
python tools/mesh_qa.py check demo-culvert.glb --extent-m 2.3 2.3 4
python tools/mesh_qa.py check examples/ParallelBypassCulverts.glb --extent-m 12.46 2.98 5.65
```

并列涵管文件包含 **2 个网格、5,448 个三角面**，两个 primitive 都带法线与 UV。在 UE 的 W0–W3 地图中，导入后包围盒约为 **12.46 × 5.65 × 2.98 m**。两处旁通涵管的中心射线畅通，主洞通过中心线和管壁射线检查，多层管汇的三个高度均有碰撞回读。**包围盒核对尺寸和轴映射，射线检查可采集性，近景复拍检查局部几何。** 例如，风电单桩有一处附着凸起在近景看起来悬空，改为沿圆柱表面生成后重新导入，并在同机位复拍。

![UE/HoloOcean 的多层管汇，依次为 RGB、深度和声呐强度预览](assets/pipeline/manifold-rgb-depth-fls.jpg)

![UE/HoloOcean 的并列涵管，依次为 RGB、深度和声呐强度预览](assets/pipeline/culvert-rgb-depth-fls.jpg)

[UE5 批量导入脚本](tools/ue_import_glb.py)读取[任务模板](examples/ue-import-job.example.json)，检查导入后的 Static Mesh 和轴向尺寸。在新建的 UE5 测试项目中启用 Python Editor Script Plugin 及 GLB 导入功能，将模板中的文件和报告路径改为绝对路径。启动编辑器前设置环境变量 `UNDERWATER_UE_IMPORT_JOB` 指向任务 JSON，然后从编辑器执行脚本。使用新的内容目录，可在编辑器中审查导入结果。公开版脚本的工程内运行需在该环境完成，页面中的碰撞与尺寸结果来自原项目的实际生产图。

## 航迹规划与批采预检

```bash
python tools/plan_capture.py examples/site.json demo-plan.json
```

给定目标、场地边界、障碍包围盒和设施划分，命令生成 A 平扫、B 变航高、C 曲线掠过三类候选。它用离散路径间的连续线段筛查净空，再检查视线、量程与近重复路线。每条通过的路线共享一套停稳站点，并展开为 W0–W3 队列。样例生成 **6 条候选、24 个待采任务**。图中 A/B 的俯视轨迹可以重合，B 的高度随航程变化。

![示例场地的两组目标、三种候选航迹、站点和障碍](assets/pipeline/trajectory-candidates.png)

正式批采还在 UE 生产关卡中做艇体扫掠、离底净空和设施第一命中检查。第二批工业数据从 **18 条候选筛到 16 条**。一条因看到其他划分的设施被剔除，一条因碰撞被剔除。启动失败或只输出部分数据的任务有单独状态，补采后重新验收。公开规划器导出候选任务，不启动模拟器。正式采集还依赖原场景、引擎插件和采集器。

## 验收与发布

[四水体实采样例](examples/four-water-station.zip)从同一工业涵管航点的四份主帧中摘取所需数组及逐帧标定，保留数组数值和数据类型。脚本核查相机和 FLS 数组、轴向深度解码、坐标变换链、文件摘要、批次内的设施划分和 W0–W3 配对。弱回波会标记。通过后可创建包含样本、相对路径索引和验收报告的本地目录。

```bash
python tools/capture_qa.py examples/four-water-station.zip
python tools/capture_qa.py examples/four-water-station.zip --publish demo-snapshot
```

正式第二批覆盖 **16 条航迹、64 次航迹×水体运行、96 个站位**，验收后纳入 **384 个主样本**，另有停稳复查帧，累计检查 **1,152 帧标定**。跨水体比较中，每组三个变体的原始 Depth 和 FLS 与 W0 都逐字节一致。**只有 15/96 站全图亮度严格依次降低**，因此水体配对有效，逐帧亮度单调性单独记录。公开 ZIP 只包含 1 个站位的 4 个主帧。 [生产批次结构化摘要](examples/production-evidence.json)

## English quick start

This showcase covers **procedural GLB generation, geometry QA, Unreal import checks, survey planning, and reproducible capture acceptance**. The production rig reused geometry and waypoints across four water variants. That made each station a controlled comparison and kept related captures together when holding out facilities.

| Tool | What to run or inspect |
|---|---|
| [Mesh QA](tools/mesh_qa.py) | Install `numpy trimesh` and run the GLB commands above. Inspect geometry, dimensions, and authored normal/UV presence. |
| [UE batch import](tools/ue_import_glb.py) | Run inside a scratch UE5 project with [the JSON job](examples/ue-import-job.example.json). Use absolute paths and a fresh content folder. Previously recorded production bounds and ray checks are in [the evidence file](examples/production-evidence.json). |
| [Trajectory planning](tools/plan_capture.py) | Run `python tools/plan_capture.py examples/site.json demo-plan.json` to score six offline paths and generate 24 water-specific jobs. Engine collision and visibility screening are separate production checks. |
| [Capture acceptance and publishing](tools/capture_qa.py) | Run `python tools/capture_qa.py examples/four-water-station.zip --publish demo-snapshot` to audit four recorded frames and create a new local snapshot with a manifest, audit report, and checksums. |
