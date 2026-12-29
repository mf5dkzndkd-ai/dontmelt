# Makes the drawing part again after blocks.c was changed. Needs clang and lld.
for a in "x86_64-linux-gnu -march=x86-64-v3 blocks-new.so" "x86_64-linux-gnu -march=x86-64-v2 blocks-old.so" "aarch64-linux-gnu -march=armv8-a blocks-arm.so"; do set -- $a
  clang --target=$1 $2 -O3 -ffast-math -Wno-psabi -fPIC -shared -nostdlib -fuse-ld=lld blocks.c -o $3 || exit 1; done
