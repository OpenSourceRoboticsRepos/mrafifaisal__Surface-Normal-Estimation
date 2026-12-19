# CLAUDE.md

## What this is

Code for "Robust and Real-time Surface Normal Estimation from Stereo Disparities using Affine
Transformations" (ICRA 2026, arXiv 2504.15121). Surface normals are computed directly from a
disparity map by estimating, per pixel, the affine transformation between corresponding left/right
patches (least-squares convolution kernel, "Affine Conv kxk"), optionally with an adaptive star-shaped
support that stops at depth edges ("ST", simple Laplacian threshold) or on covered depth ("CD").
Reference estimators in the same program: Cross (two tangent vectors), PCA, D2NT, SDA-SNE (a port the
README itself calls incorrect), MRF refiner. Everything runs as OpenGL 4.6 fragment shaders. No
machine learning (the BGNet disparity network mentioned in the README is external and not included).

## Layout

- `Normal/OpenGL/stereo_simulator_min_dep/` - the main program (`stereo_simulator`, C++17, meson).
  - `main.cpp` - SDL2/GL window; with arguments `<disp.tiff> <calib> <gt_normal.png> <mask.png> [cfg]`
    it runs `App::RunSingleTest` (`app.cpp:1333`): 100 frames of triangulation -> estimator -> angle
    against ground truth, writes `test_output.txt` (`<mean angle deg> <mean GPU ms>`) and
    `errors_visualized.png` to the current directory, then exits.
  - `testconfig.cpp` - the optional `key=value` config: `method` (0 affine, 1 cross, 2 PCA),
    `affine_mode` (0 basic, 1 LSQ conv, 2 cumulative, 3 CD, 4 angle, 5 ST), `conv_size`,
    `adaptive_dir_count`, `adaptive_max_step_count`, `adaptive_depth_thresh_ratio`,
    `adaptive_simple_thresh`, `pca_size`, ...
  - `affine.cpp` + `shaders/modular/affine.frag` (affine parameters), `affine_normal.cpp` +
    `ne_affine.frag` (normals), `pca.cpp`, `cross_normal.cpp`, `comparison.cpp`, `save_texture.cpp`
    (mean error readback; uses ImageMagick `Magick::Quantum` for buffer sizes, so it needs an HDRI build).
  - `calibration.cpp` - calib file: baseline, cx cy, width height, fx, fy, doffs (one per line).
  - `tests/cmdlinetest/` - 3F2N `knight` and `torus` disparities with noise sigma 0..0.3, GT normals,
    masks, calibs (the paper's Fig. 9 experiment, 2 of 24 scenes); `tests/middlebury`, `cityscapes`,
    `kitti` - real examples for the GUI.
  - `subprojects/miniwrapper` (GL helpers, imgui backends), `subprojects/nativefiledialog-extended`.
- `Normal/Python/affine_normal (6).ipynb` - Python version of the estimator (Middlebury piano sample).
- `Rectification/rectification_new.ipynb` - SuperPoint/SuperGlue rectification notebook.

## Build / run (upstream)

```bash
cd Normal/OpenGL/stereo_simulator_min_dep
meson setup builddir && ninja -C builddir
./builddir/stereo_simulator                 # GUI
./run_cli_test.sh                           # CLI test on knight (no noise)
```

Needs SDL2, SDL2_image, GLEW, GLM, imgui, GTK3, ImageMagick 7 (HDRI) and OpenGL 4.6.

## Docker (replication)

- `Dockerfile` (`debian:trixie-slim`): installs the deps (ImageMagick 7 **Q16HDRI**), adds a
  `Magick++-config` shim (`docker/Magick++-config`, pkg-config based), builds with
  `CPLUS_INCLUDE_PATH=/usr/include/imgui` and `ninja -j3`, runs as user `demo`.
- `docker/run_demo.sh` (default `CMD`): under Xvfb, runs the CLI test for
  Part A (knight, torus x sigma 0,0.01,0.02,0.05,0.1,0.2,0.3 x Affine 9x9, CD s10 d8, ST s10 d8, PCA 9x9,
  Cross) and Part B (sphere from `docker/make_sphere.py`, sigma 0.2/1, Affine and PCA k=3,5,9,15), then
  `docker/evaluate.py` prints tables against paper Fig. 9 / Table III and `[demo] RESULT: PASS|FAIL`.
  Outputs (results.tsv, per-run logs, error images) go to `$SNE_OUT` or a temp dir.
- Mesa llvmpipe only reports GL 4.5, so the script sets `MESA_GL_VERSION_OVERRIDE=4.6`,
  `MESA_GLSL_VERSION_OVERRIDE=460`. Shaders are opened read+write (`std::fstream`), so the script
  copies `shaders/` and `models/` to a writable work dir.

```bash
docker build --progress=plain -t osrr/mrafifaisal__surface-normal-estimation:demo .
docker run --rm --cpus=3 -e NVIDIA_VISIBLE_DEVICES=void osrr/mrafifaisal__surface-normal-estimation:demo
```
