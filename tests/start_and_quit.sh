#!/bin/bash
# Starts an installed desktop-charms, checks that it stays up, then quits it.
app=${1:-desktop-charms}
"$app" & pid=$!
sleep 6
kill -0 $pid || { echo "did not stay running"; exit 1; }
"$app" --quit
sleep 2
if kill -0 $pid 2>/dev/null; then echo "did not quit"; exit 1; fi
echo "Started and quit correctly"
