#!/usr/bin/env bash

# --- Argument Parsing ---
CONTINENT1="$1"
CONTINENT2="$2"
PYTHON_SCRIPT1="scripts/explore.py"
PYTHON_SCRIPT2="scripts/glm_model.py"

# --- Ensure output directory exists ---
mkdir -p out

# --- Determine output filename dynamically ---
if [ -n "$CONTINENT1" ] && [ -n "$CONTINENT2" ]; then
OUTPUT_FILE="out/${CONTINENT1}_${CONTINENT2}_data.csv"
elif [ -n "$CONTINENT1" ]; then
OUTPUT_FILE="out/${CONTINENT1}_data.csv"
else
OUTPUT_FILE="out/all_continents_data.csv"
fi

echo "Starting analysis for ${CONTINENT1}${CONTINENT2:+ and ${CONTINENT2}}..."

# --- Run Python script and log timing ---
rm -f /tmp/bash_time_log.txt
# { time python "$PYTHON_SCRIPT1"; } 2>&1 | awk '/real/ {print "'"$PYTHON_SCRIPT1"': " $0}' >> /tmp/bash_time_log.txt
RUN_DATE=$(date +"%Y-%m-%d %H:%M:%S")
TEMP_TIME_LOG=$(mktemp)
/usr/bin/time -p python "$PYTHON_SCRIPT1" 2> "$TEMP_TIME_LOG"
REAL_TIME=$(awk '/^real/ {print $2}' "$TEMP_TIME_LOG")
echo "Script: $PYTHON_SCRIPT1, Date: $RUN_DATE, Real Time (s): $REAL_TIME" >> /tmp/bash_time_log.txt
sed "s/^/\t/" "$TEMP_TIME_LOG" >> /tmp/bash_time_log.txt
rm -f "$TEMP_TIME_LOG"

# --- Clear or create the output file ---
> "$OUTPUT_FILE"

echo "Extracting and appending data to ${OUTPUT_FILE}..."

HEADER_WRITTEN=false

# --- Main Loop ---
for file in out/*.csv; do
# if there is not file in output then exit script
[ -e "$file" ] || continue
# Skip the output file itself
if [ "$file" == "$OUTPUT_FILE" ]; then
continue
fi

# Extract header once only
if [ "$HEADER_WRITTEN" = false ]; then
head -n 1 "$file" >> "$OUTPUT_FILE"
HEADER_WRITTEN=true
fi

# Skip header line for the rest of processing
tail -n +2 "$file" | {
if [ -n "$CONTINENT1" ] && [ -n "$CONTINENT2" ]; then
# Filter two continents
grep -E "${CONTINENT1}|${CONTINENT2}" || true
elif [ -n "$CONTINENT1" ]; then
# Filter one continent
grep "${CONTINENT1}" || true
else
# All continents: no filtering
cat
fi
} | awk -F',' 'BEGIN {OFS=","} {
sub("-01-01", "", $1); # Clean date
print $0;
}' >> "$OUTPUT_FILE"

done

# --- Cleanup temporary CO2 files ---
rm -f out/agg*.csv

# --- Run Python script and log timing ---
RUN_DATE=$(date +"%Y-%m-%d %H:%M:%S")
TEMP_TIME_LOG=$(mktemp)
/usr/bin/time -p python "$PYTHON_SCRIPT2" 2> "$TEMP_TIME_LOG"
REAL_TIME=$(awk '/^real/ {print $2}' "$TEMP_TIME_LOG")
echo "Script: $PYTHON_SCRIPT1, Date: $RUN_DATE, Real Time (s): $REAL_TIME" >> /tmp/bash_time_log.txt
sed "s/^/\t/" "$TEMP_TIME_LOG" >> /tmp/bash_time_log.txt
rm -f "$TEMP_TIME_LOG"

echo "Process complete. Results are in ${OUTPUT_FILE}."
