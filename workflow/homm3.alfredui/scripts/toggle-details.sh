#!/bin/sh
# Blank the details card when no item is selected.
# $1: name of the selected item, empty if the search has no matches
if [ -n "$1" ]; then hidden=false; else hidden=true; fi
printf '{"update":{"ids":{"detailContent":{"hidden":%s}}}}\n' "$hidden"
