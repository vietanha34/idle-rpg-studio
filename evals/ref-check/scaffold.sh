#!/usr/bin/env bash
# Tạo một bộ tham chiếu hỏng để agent kiểm tra.
set -e
mkdir -p mypack/model
cat > mypack/ref.yaml <<'Y'
kind: idle_reference_pack
format: 1
name: "Bộ thử"
genre: defense_shooter
rules: rules.md
model: {rules_ref: model/rules_ref.py}
tables: {weapon: data/weapon.csv}
Y
printf 'def new_state():\n    return {}\n' > mypack/model/rules_ref.py
