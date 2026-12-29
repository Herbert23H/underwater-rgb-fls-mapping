# Underwater RGB–FLS Depth and 3D Mapping

[中文](README.md) · [Simulation tools and pipeline](PIPELINE.md#english-quick-start) · [Watch the mapping demo](https://herbert23h.github.io/underwater-rgb-fls-mapping/) · [Simulation samples](simulation-samples.zip) · [3DGS results](#3dgs-and-novel-view-rendering) · [Evaluation protocol](EVALUATION.md)

This project estimates metric depth from synchronized underwater RGB and forward-looking sonar (FLS), registers colored points across views, and renders new views from a fitted 3D Gaussian scene. The **1080p, 30 fps** reef demo pairs RGB and sonar feeds with a third-person AUV camera and a north-up route display. It follows causal map growth and an offline point-cloud orbit with a 3DGS camera move through the same reef, starting at **0:52**.

[![Play the reef mapping video](assets/demo/mapping-dashboard.png)](https://herbert23h.github.io/underwater-rgb-fls-mapping/)

[Play in your browser](https://herbert23h.github.io/underwater-rgb-fls-mapping/) · [Download the MP4](https://herbert23h.github.io/underwater-rgb-fls-mapping/mapping-demo.mp4) · [Final reef map close-up](mapping-final.png)

The [industrial simulation toolkit](PIPELINE.md#english-quick-start) includes GLB generation and mesh QA, an Unreal import script, offline survey planning, and acceptance and release tools for a four-water capture. It ships with a production GLB, a recorded multi-sensor example, and evidence from a larger capture batch.

## From capture to novel views

| Stage | Method and output | Example |
| --- | --- | --- |
| **Dataset** | Synchronized RGB, FLS, camera poses and reference depth from HoloOcean under four water conditions (W0–W3). The research index contains **15,689** samples, with **10,945 / 2,344 / 2,400** in train / validation / test. Trajectory families stay within one split. | [Six public samples](simulation-samples.zip) |
| **Calibration and synchronization** | Camera intrinsics define pixel rays, the camera-to-sonar transform relates echoes to candidate surfaces, and per-frame poses place points in a common frame. For the verified simulator rig, source RGB is **768 × 432**, both sensors tilt **15° down**, and their lateral separation is **0.10 m**. | [Coordinate conventions](EVALUATION.md#标定和坐标) |
| **Metric depth** | RGB provides shape cues across the camera frame. FLS adds range evidence within its acoustic field of view. The combined model produces camera-axis depth in meters. | [Reef](depth-reef.png) · [Helicopter](depth-helicopter.png) |
| **Point-cloud registration and fusion** | Known camera poses align colored points. The online map checks support from earlier observations. After capture, a second pass uses past and future observations and exports a refined map alongside the online result. | [Mapping replay](https://herbert23h.github.io/underwater-rgb-fls-mapping/) · [Held-out comparison](mapping-comparison.png) |
| **3D Gaussian splatting** | Backprojected metric depth from the reference views initializes Gaussian centers. Feed-forward generation and per-scene optimization are evaluated at the same held-out camera poses. | [Matched comparison](assets/3dgs/matched-reef.jpg) · [Fitted Gaussian PLY](assets/3dgs/reef-w3-gaussians.ply) |

## Dataset coverage and simulated rig

The dataset covers natural seabeds, reefs, wrecks and industrial facilities. Four water variants reuse the same waypoints and geometry. The captures include color casts, haze and low-light conditions. Trajectory families and their water variants stay within one split. Selected industrial facilities are held out as groups.

![Four simulated water conditions captured at a single reef waypoint](assets/dataset/same-waypoint-four-waters.jpg)

![Rocky seabed, low-light reef and an industrial culvert sampled in simulation](assets/dataset/scene-coverage.jpg)

The calibration example includes the original camera intrinsics, sonar bins, sensor-to-body and sensor-to-world transforms, and the transform from RGB optical coordinates to FLS coordinates. The simulated camera and sonar are tilted **15° downward** and separated laterally by **0.10 m**. Values come from the fixed simulator setup and pose probes mounted with the sensors. [Per-frame calibration record](assets/calibration/simulated-rig-example.json) · [Coordinate conventions](EVALUATION.md#标定和坐标)

## Depth and mapping results

![Reef RGB, FLS, reference depth, RGB-only depth and RGB–FLS depth](depth-reef.png)

[Helicopter depth comparison](depth-helicopter.png) · [Held-out map reprojections](mapping-comparison.png)

In the earlier concurrent capture-and-mapping run, offline refinement reduced depth AbsRel from **0.0839 to 0.0732** on pixels covered by both maps across 30 held-out views. Accurate coverage increased from **24.02% to 36.20%**. On an RTX 3080, the simulator-file-to-preview-publication median was **238 ms** at a wall-clock input rate of about **0.91 Hz**. A separate sustained 5 Hz replay backed up and reached **3.97 s P95**. See the [evaluation notes](EVALUATION.md) for the measurement definitions.

## 3DGS and novel-view rendering

The matched evaluation uses **one held-out view from each of 66 test trajectories**, with three reference views per trajectory. Both pipelines use the same RGB–FLS depth, cameras, initial Gaussian count and render resolution.

[![Reference, feed-forward and optimized renders at a held-out reef viewpoint](assets/3dgs/matched-reef.jpg)](assets/3dgs/matched-reef.jpg)

[![Reference, feed-forward and optimized renders at a held-out industrial culvert viewpoint](assets/3dgs/matched-culvert.jpg)](assets/3dgs/matched-culvert.jpg)

| 66 simulated test trajectories | Lightweight feed-forward 3DGS | Per-scene optimized 3DGS |
| --- | ---: | ---: |
| Depth AbsRel ↓ | 0.13406 | **0.12127** |
| RGB PSNR ↑ | 25.21 dB | **26.46 dB** |
| Valid coverage ↑ | 98.60% | **98.99%** |
| Median time to first render ↓ (including depth inference) | **0.255 s** | 5.778 s |
| P95 time to first render ↓ (including depth inference) | **0.392 s** | 9.683 s |

Optimization improves depth on 52 of 66 trajectories, with a **9.5%** lower mean AbsRel and **1.26 dB** higher mean PSNR. The downloadable W3 reef scene is a separate fit using six reference views and three held-out views. [Fitted W3 reef scene](assets/3dgs/reef-w3-gaussians.ply) · [W3 comparison](assets/3dgs/reef-w3-heldout.png) · [Evaluation protocol](EVALUATION.md#3dgs-留出视角)

## Run the sample

The sample archive contains three calibrated frames per scene for a reef and a helicopter. The script recomputes sample depth errors and exports either a single frame or a registered three-frame color map from saved RGB–FLS predictions.

```bash
python -m pip install numpy
python replay_samples.py simulation-samples.zip --ply preview.ply
python replay_samples.py simulation-samples.zip --scene reef --ply reef-map.ply
```

The multi-view command uses the supplied poses and removes duplicate voxels at 1 cm by default. The PLY stores point coordinates in meters and per-point RGB. This repository provides simulation samples, replay and export code, evaluation notes, visual comparisons and one fitted Gaussian scene. Field deployment and physical measurement accuracy require separate validation.
