#!/bin/bash

# Project Reorganization Script
# Creates clean latex-simulated-data-driven directory

echo "========================================="
echo "Project Reorganization Script"
echo "========================================="
echo ""

# Set paths
OLD_DIR="/home/toobler/Desktop/latex-seperated"
NEW_DIR="/home/toobler/Desktop/latex-simulated-data-driven"

# Create new directory structure
echo "Creating new directory structure..."
mkdir -p "$NEW_DIR"/{data,models,scripts,docs}

# Copy essential training files
echo "Copying core training scripts..."
cp "$OLD_DIR/scripts/generate_dataset.py" "$NEW_DIR/scripts/1_generate_dataset.py"
cp "$OLD_DIR/scripts/train_multi_output_model.py" "$NEW_DIR/scripts/2_train_model.py"
cp "$OLD_DIR/scripts/feature_helper.py" "$NEW_DIR/scripts/feature_helper.py"
cp "$OLD_DIR/scripts/safety_overrides.py" "$NEW_DIR/scripts/safety_overrides.py"

# Copy data and model
echo "Copying dataset and model..."
cp "$OLD_DIR/data/one_week_separator_data.csv" "$NEW_DIR/data/"
cp "$OLD_DIR/models/multi_output_choking_model.pkl" "$NEW_DIR/models/"

# Copy API and tests
echo "Copying API and tests..."
cp "$OLD_DIR/api.py" "$NEW_DIR/"
cp "$OLD_DIR/test_comprehensive.py" "$NEW_DIR/"
cp "$OLD_DIR/requirements.txt" "$NEW_DIR/"

# Copy essential documentation
echo "Copying essential documentation..."
cp "$OLD_DIR/docs/VARIABLES_QUICK_REFERENCE.md" "$NEW_DIR/docs/"
cp "$OLD_DIR/docs/MULTI_OUTPUT_MODEL_GUIDE.md" "$NEW_DIR/docs/MODEL_GUIDE.md"
cp "$OLD_DIR/docs/DATASET_AND_API_EXPLAINED.md" "$NEW_DIR/docs/"

echo ""
echo "✓ New project structure created at: $NEW_DIR"
echo ""
echo "Next steps:"
echo "  1. Review new structure: cd $NEW_DIR"
echo "  2. Create virtual environment: python -m venv /home/toobler/Desktop/.venv"
echo "  3. Or symlink existing: ln -s /home/toobler/Desktop/latex-seperated/.venv /home/toobler/Desktop/.venv"
echo "  4. Test training: cd $NEW_DIR && python scripts/2_train_model.py"
echo ""
echo "Old directory preserved at: $OLD_DIR"
echo "========================================="
