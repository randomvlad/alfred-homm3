#!/bin/sh
# Show the details card for the selected item's type, or blank it when nothing is selected.
# $1: "card" of the selected item ("item" or "skill"), empty if the search has no matches
case "$1" in
  skill) content=false item=true skill=false ;;
  item) content=false item=false skill=true ;;
  *) content=true item=false skill=true ;;
esac
printf '{"update":{"ids":{"detailContent":{"hidden":%s},"itemCard":{"hidden":%s},"skillCard":{"hidden":%s}}}}\n' \
  "$content" "$item" "$skill"
