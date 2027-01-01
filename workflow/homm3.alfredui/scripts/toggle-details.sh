#!/bin/sh
# Show the details card for the selected item's type, or blank it when nothing is selected.
# $1: "card" of the selected item ("item", "skill", "dwelling" or "creature"), empty if the
# search has no matches
item=true skill=true dwelling=true creature=true content=false
case "$1" in
  item) item=false ;;
  skill) skill=false ;;
  dwelling) dwelling=false ;;
  creature) creature=false ;;
  *) content=true ;;
esac
printf '{"update":{"ids":{"detailType":{"hidden":%s},"detailContent":{"hidden":%s},"itemCard":{"hidden":%s},"skillCard":{"hidden":%s},"dwellingCard":{"hidden":%s},"creatureCard":{"hidden":%s}}}}\n' \
  "$content" "$content" "$item" "$skill" "$dwelling" "$creature"
