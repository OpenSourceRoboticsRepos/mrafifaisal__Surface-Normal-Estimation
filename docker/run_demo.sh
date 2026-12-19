#!/bin/bash
# Headless demo: runs the upstream command-line test mode of stereo_simulator
# (main.cpp -> App::RunSingleTest) for several normal estimators and noise levels,
# then checks the paper's accuracy claims with evaluate.py.
#   Part A: bundled 3F2N scenes (knight, torus), noise sigma 0..0.3 (paper Fig. 9)
#   Part B: ray-cast sphere, sigma 0.2 and 1, kernels 3/5/9/15 (paper Table III)
# Env: SNE_OUT (output dir, default: new temp dir), SNE_SCENES, SNE_NOISES,
#      SNE_SKIP_SPHERE=1 to run part A only.
set -euo pipefail
ROOT=${SNE_ROOT:-/opt/sne}
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${SNE_OUT:-$(mktemp -d)}
mkdir -p "$OUT"
WORK=$(mktemp -d)
# The shaders are opened with std::fstream (read+write), so they must be writable
# by the running user: work on a private copy.
cp -r "$ROOT/shaders" "$ROOT/models" "$WORK/"
cp "$ROOT"/*.ttf "$WORK/"
cd "$WORK"

# Mesa llvmpipe reports OpenGL 4.5; the shaders ask for #version 460.
if [ -z "${__GLX_VENDOR_LIBRARY_NAME:-}" ] || [ "${__GLX_VENDOR_LIBRARY_NAME}" = mesa ]; then
  export MESA_GL_VERSION_OVERRIDE=${MESA_GL_VERSION_OVERRIDE:-4.6}
  export MESA_GLSL_VERSION_OVERRIDE=${MESA_GLSL_VERSION_OVERRIDE:-460}
fi

T=$ROOT/tests/cmdlinetest
RES=$OUT/results.tsv
printf "part\tscene\tsigma\tmethod\terr_deg\tgpu_ms\n" > "$RES"

cfg() { # name -> config file
  case "$1" in
    affine9)  printf "method=0\naffine_mode=1\nconv_size=9\n" ;;
    cd_s10d8) printf "method=0\naffine_mode=3\nadaptive_dir_count=8\nadaptive_max_step_count=10\nadaptive_depth_thresh_ratio=0.5\n" ;;
    st_s10d8) printf "method=0\naffine_mode=5\nadaptive_dir_count=8\nadaptive_max_step_count=10\nadaptive_simple_thresh=0.1\n" ;;
    pca9)     printf "method=2\npca_size=9\n" ;;
    cross)    printf "method=1\n" ;;
    affine*)  printf "method=0\naffine_mode=1\nconv_size=%s\n" "${1#affine}" ;;
    pca*)     printf "method=2\npca_size=%s\n" "${1#pca}" ;;
  esac > "$WORK/$1.cfg"
}

run_one() { # part scene sigma method disp calib normal mask
  cfg "$4"
  rm -f test_output.txt
  if ! timeout 900 xvfb-run -a -s "-screen 0 1280x1024x24" \
      "$ROOT/builddir/stereo_simulator" "$5" "$6" "$7" "$8" "$WORK/$4.cfg" \
      > "$OUT/log_$1_$2_$3_$4.txt" 2>&1 || [ ! -s test_output.txt ]; then
    echo "[demo] run failed: $*" >&2
    printf "%s\t%s\t%s\t%s\tnan\tnan\n" "$1" "$2" "$3" "$4" >> "$RES"
    return
  fi
  read -r err ms < test_output.txt
  printf "%s\t%s\t%s\t%s\t%s\t%s\n" "$1" "$2" "$3" "$4" "$err" "$ms" >> "$RES"
  printf "[demo] %-6s %-7s sigma=%-5s %-9s err=%7.3f deg  gpu=%8.3f ms\n" "$1" "$2" "$3" "$4" "$err" "$ms"
  mv errors_visualized.png "$OUT/err_$1_$2_$3_$4.png" 2>/dev/null || true
}

glxinfo_line=$(xvfb-run -a glxinfo -B 2>/dev/null | grep -m1 "OpenGL renderer" || true)
echo "[demo] ${glxinfo_line:-OpenGL renderer: unknown}"

for scene in ${SNE_SCENES:-knight torus}; do
  for s in ${SNE_NOISES:-0 0.01 0.02 0.05 0.1 0.2 0.3}; do
    for m in affine9 cd_s10d8 st_s10d8 pca9 cross; do
      run_one A "$scene" "$s" "$m" "$T/${scene}_disp_$s.tiff" "$T/$scene.calib" \
        "$T/${scene}_normal.png" "$T/${scene}_mask.png"
    done
  done
done

if [ "${SNE_SKIP_SPHERE:-0}" != 1 ]; then
  python3 "$HERE/make_sphere.py" "$OUT/sphere" 0.2 1
  for s in 0.2 1; do
    for m in affine3 affine5 affine9 affine15 pca3 pca5 pca9 pca15; do
      run_one B sphere "$s" "$m" "$OUT/sphere/sphere_disp_$s.tiff" "$OUT/sphere/sphere.calib" \
        "$OUT/sphere/sphere_normal.png" "$OUT/sphere/sphere_mask.png"
    done
  done
fi

rm -rf "$WORK"
echo "[demo] outputs in $OUT"
python3 "$HERE/evaluate.py" "$RES"
