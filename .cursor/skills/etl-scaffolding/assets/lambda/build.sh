#!/bin/bash
# Lambda zip packaging: install deps into build/, add the pipeline entry point,
# then zip everything.  The resulting zip is uploaded to S3 by the buildspec.
set -e

rm -rf build target
mkdir -p build target

pip install --target build/ --upgrade .

# Copy the entry-point module into the zip root so Lambda can find it.
cp -r pipeline/. build/

(cd build && zip -qr "../target/$(basename "$PWD" | tr -d '\n' || true)" .)

# Fallback naming if the subshell can't resolve the parent name cleanly.
if [ ! -f target/*.zip ]; then
    PROJECT_DIR_NAME="$(basename "$(pwd)")"
    (cd build && zip -qr "../target/${PROJECT_DIR_NAME}.zip" .)
fi

echo "Built zip(s):"
ls -la target/
