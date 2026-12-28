#!/bin/bash
# Install the local CPU renderer in an existing private Frame data directory.
# Usage: bash scripts/install_frame_engine.sh "$ART_HOME"
set -euo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0

fail() { printf '%s\n' "$*" >&2; exit 1; }
[[ $# == 1 && -d "${1:-}" ]] || fail 'Pass the existing private Frame data directory as the only argument.'
for tool in git cmake ninja curl shasum; do
    command -v "$tool" >/dev/null || fail "Install $tool before continuing."
done
home=$(cd -P -- "$1" && pwd -P)
[[ "$home" != / ]] || fail 'Refusing to install at the filesystem root.'
engine="$home/engine"
[[ ! -L "$engine" ]] || fail 'Refusing to follow an engine symlink.'
mkdir -p "$engine"
cd "$engine"

revision=cec4aedcfd542ac2493e584e695369edab214f87
ggml=a8db410a252c8c8f2d120c6f2e7133ebe032f35d
repo=https://github.com/leejet/stable-diffusion.cpp.git
for name in cpu cpu/sd-src cpu/build sd_turbo_q8_0.gguf taesd.safetensors \
            eye eye/python eye/encoder.onnx eye/decoder.onnx eye/vocab.json; do
    [[ ! -L "$name" ]] || fail "Refusing to follow a symlink at $name."
done
python="$home/.venv/bin/python"
[[ -x "$python" ]] || fail 'Create the Frame Python environment before installing the engine.'
mkdir -p cpu
cd cpu
if [[ -e build ]]; then
    [[ -f build/CMakeCache.txt ]] &&
        grep -Fxq "CMAKE_HOME_DIRECTORY:INTERNAL=$engine/cpu/sd-src" build/CMakeCache.txt ||
        fail 'An unrelated build directory already exists.'
fi
work=$(mktemp -d "$engine/.install.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
if [[ ! -e sd-src ]]; then
    git init -q "$work/sd-src"
    git -C "$work/sd-src" remote add origin "$repo"
    git -C "$work/sd-src" fetch --depth 1 origin "$revision"
    git -C "$work/sd-src" checkout --detach "$revision"
    mv "$work/sd-src" sd-src
fi
[[ -d sd-src/.git && "$(git -C sd-src remote get-url origin)" == "$repo" &&
   "$(git -C sd-src rev-parse HEAD)" == "$revision" &&
   "$(git -C sd-src rev-parse HEAD:ggml)" == "$ggml" ]] ||
    fail 'The renderer source does not match the pinned release.'
git -C sd-src diff --quiet --ignore-submodules=all HEAD -- ||
    fail 'The renderer source contains local changes.'
if [[ ! -e sd-src/ggml/.git ]]; then
    git -C sd-src submodule update --init --depth 1 -- ggml
fi
[[ "$(git -C sd-src/ggml rev-parse HEAD)" == "$ggml" ]] &&
    git -C sd-src/ggml diff --quiet HEAD -- || fail 'The GGML source does not match the pinned revision.'

fetch_model() {
    local file="$1" hash="$2" url="$3"
    if [[ -e "$file" ]]; then
        [[ -f "$file" ]] && printf '%s  %s\n' "$hash" "$file" | shasum -a 256 -c - ||
            fail "Existing $file failed verification. It has been left untouched."
        return
    fi
    curl --proto '=https' --proto-redir '=https' -fsSL --retry 2 --connect-timeout 20 \
        --max-time 1800 -o "$work/$file" "$url"
    (cd "$work" && printf '%s  %s\n' "$hash" "$file" | shasum -a 256 -c -)
    mv "$work/$file" "$file"
}
cd "$engine"
fetch_model sd_turbo_q8_0.gguf \
    604cfbd79e72706884027ea9e883c2daf9b243598b71daa19b15871f6d8dc15f \
    https://huggingface.co/samoudi/sd-turbo-gguf/resolve/0b5ee51e9a43b33b2d32865781719a85a2248c12/sd_turbo_q8_0.gguf
fetch_model taesd.safetensors \
    db169d69145ec4ff064e49d99c95fa05d3eb04ee453de35824a6d0f325513549 \
    https://huggingface.co/madebyollin/taesd/resolve/614f76814bbe30edbe2e627ace1c2234c81a2c0e/diffusion_pytorch_model.safetensors

# Keep the CPU captioner and its runtime separate from the Frame environment.
mkdir -p "$engine/eye"
cd "$engine/eye"
caption_model=https://huggingface.co/Xenova/vit-gpt2-image-captioning/resolve/077550ae0729f9af280c9d885ea9b0380fc8e815
fetch_model encoder.onnx \
    6f6e2e27c11303cf533682184543333e7ecb930a734197a0272a1e408aba2766 \
    "$caption_model/onnx/encoder_model_quantized.onnx"
fetch_model decoder.onnx \
    4cd3a527b1acd9893dec2ef8f02b5e759c0365e365976a2f44313c6095a8a256 \
    "$caption_model/onnx/decoder_model_quantized.onnx"
fetch_model vocab.json \
    3ba3c3109ff33976c4bd966589c11ee14fcaa1f4c9e5e154c2ed7f99d80709e7 \
    "$caption_model/vocab.json"
if [[ ! -e python ]]; then
    "$python" -m pip install --only-binary=:all: --no-deps --target "$work/python" onnxruntime==1.20.1
    mv "$work/python" python
fi
[[ -f python/onnxruntime/__init__.py && -f python/onnxruntime-1.20.1.dist-info/METADATA ]] ||
    fail 'The existing eye/python directory does not contain ONNX Runtime 1.20.1.'

cd "$engine/cpu"
cmake -S sd-src -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DSD_BUILD_EXAMPLES=ON -DSD_METAL=OFF -DGGML_METAL=OFF -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" \
    -DGGML_NATIVE=ON -DGGML_OPENMP=OFF
nice -n 12 cmake --build build --target sd-cli -j 2
[[ -x build/bin/sd-cli ]] || fail 'Build did not produce sd-cli.'
printf 'Renderer ready in %s\n' "$engine"
