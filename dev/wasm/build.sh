clang --target=wasm32 -O3 -msimd128 -nostdlib -ffreestanding -fno-builtin -Wl,--no-entry -Wl,--strip-all -Wl,--export-memory -Wl,-z,stack-size=16384 -o dsp.wasm dsp.c
