#!/bin/bash

# Build Package
set -e
python -m pip wheel . -w target

# Process Migrations
DIR="./migrations"

if [ -d "$DIR" ]; then
    for file in ${DIR}/*.sql; do
        if [ -e "$file" ]; then
            echo "Processing $file..."

            if expr "${ENV}" : "-hml" >/dev/null; then
                sed -i -E "/^[[:space:]]*LOCATION/ s|layer/|layer-hml/|g" "$file"
            else
                sed -i -E "/^[[:space:]]*LOCATION/ s|layer-hml/|layer${ENV}/|g" "$file"
            fi
        fi
    done

    echo "Substitution completed."
    zip -r migrations.zip migrations/
fi
