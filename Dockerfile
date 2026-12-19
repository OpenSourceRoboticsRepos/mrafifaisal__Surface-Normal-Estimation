# Surface-Normal-Estimation (ICRA 2026): headless replication image.
#
# Builds the OpenGL "stereo_simulator" (Normal/OpenGL/stereo_simulator_min_dep)
# on Debian 13 (ImageMagick 7, as the README requires) and runs its command-line
# test mode under Xvfb. The demo evaluates the affine (9x9 LSQ), adaptive (CD),
# PCA and Cross normal estimators on the bundled 3F2N "knight"/"torus" disparities
# and on a ray-cast sphere (paper Table III setup).
#
# Build:  docker build --progress=plain -t osrr/mrafifaisal__surface-normal-estimation:demo .
# Run (CPU, Mesa llvmpipe software OpenGL):
#   docker run --rm --cpus=3 -e NVIDIA_VISIBLE_DEVICES=void osrr/mrafifaisal__surface-normal-estimation:demo
# Outputs go to $SNE_OUT (default: a fresh temporary directory).
FROM debian:trixie-slim

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential meson ninja-build cmake pkgconf \
        libgtk-3-dev libsdl2-dev libsdl2-image-dev libglew-dev libglm-dev \
        libimgui-dev libmagick++-7.q16hdri-dev \
        xvfb xauth libgl1-mesa-dri libglx-mesa0 mesa-utils \
        python3 python3-numpy python3-pil \
    && rm -rf /var/lib/apt/lists/*

COPY Normal/OpenGL/stereo_simulator_min_dep /opt/sne
COPY docker /opt/sne-docker
RUN install -m 755 /opt/sne-docker/Magick++-config /usr/local/bin/Magick++-config
WORKDIR /opt/sne
# Debian installs imgui.h under /usr/include/imgui; the miniwrapper subproject
# does not declare the imgui dependency (Arch puts it in /usr/include).
RUN CPLUS_INCLUDE_PATH=/usr/include/imgui meson setup builddir && CPLUS_INCLUDE_PATH=/usr/include/imgui ninja -C builddir -j3

RUN useradd -m demo
USER demo
ENV SNE_ROOT=/opt/sne
CMD ["bash", "/opt/sne-docker/run_demo.sh"]
