# Underwater RGB–FLS Depth and 3D Mapping

[中文](README.md) · [Mapping video](mapping-demo.mp4) · [Simulation samples](simulation-samples.zip)

This project turns synchronized underwater camera and forward-looking sonar (FLS) observations into a colored 3D map. The reef demo follows a simulated AUV around a complete orbit. As the vehicle moves, the map accumulates confirmed geometry. When capture ends, the pipeline runs a second pass using views on both sides of each frame and presents the refined map.

![Reef mapping replay](mapping-preview.gif)

[Full-resolution close-up of the final reef map](mapping-final.png)

The pipeline covers sensor capture with reference depth and poses, metric depth estimation, online point-cloud fusion, offline refinement, and held-out evaluation. The camera contributes appearance and shape cues. FLS contributes range and bearing within limited coverage. The public gallery includes the sensor inputs, reference depth, RGB-only estimates and RGB–FLS estimates on the same depth scale.

[Reef depth comparison](depth-reef.png) · [Helicopter depth comparison](depth-helicopter.png) · [Map comparison](mapping-comparison.png)

On the reef simulation, offline refinement reduced depth AbsRel from **0.0839 to 0.0732** on pixels covered by both maps across 30 held-out views. Accurate coverage increased from **24.02% to 36.20%**. On an RTX 3080, the simulator-file-to-preview-publication median was **238 ms** at a wall-clock input rate of about **0.91 Hz**. A separate sustained 5 Hz replay backed up and reached **3.97 s P95**. See the [evaluation notes](EVALUATION.md) for the measurement definitions.

The six sample packets contain calibrated simulated inputs and recorded inference outputs. The small Python entry point recomputes sample metrics and optionally exports a colored point cloud from one frame.

```bash
python -m pip install numpy
python replay_samples.py simulation-samples.zip --ply preview.ply
```

This is a portfolio release of a simulation prototype. Full model training, checkpoints, field deployment and physical measurement accuracy are outside this release.
