#!/bin/sh
unset LD_PRELOAD
cat <<'TXT'
=== Screen colour ===
Changes the radio's accent colour (blue by default) as if
the car's ambient lighting set it. "(VW)" colours come from
the radio's factory table, the others are custom colours.
The chosen colour is remembered and comes back by itself
a few seconds after every radio start (also day/night).
"Blue - factory" = back to the original.
Works without ambient lighting in the car. Nothing is changed
in the radio's files.
TXT
