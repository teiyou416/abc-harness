#!/bin/sh
# Remove the checkout and launcher created by install.sh; the researcher's files in ABC_HOME stay.
set -eu

ABC_HOME="${ABC_HOME:-$HOME/.abc}"
ABC_BIN="${ABC_BIN:-$HOME/.local/bin}"
app="$ABC_HOME/app"
launcher="$ABC_BIN/abc"
fail() { printf 'error: %s\n' "$*" >&2; exit 1; }

if [ -e "$launcher" ] || [ -L "$launcher" ]; then
    marker="# Written by install.sh: runs ABC Harness from $app. \`abc update\` updates it."
    [ -f "$launcher" ] && [ ! -L "$launcher" ] && grep -Fxq "$marker" "$launcher" ||
        fail "Unrecognized launcher at $launcher. Check ABC_HOME and ABC_BIN."
fi

if [ -e "$app" ] || [ -L "$app" ]; then
    [ ! -L "$app" ] && [ -d "$app/.git" ] && [ -f "$app/src/abc_harness/__init__.py" ] ||
        fail "Unrecognized checkout at $app."
    changes=$(git -C "$app" status --porcelain --ignored --untracked-files=all -- . \
        ':(exclude).venv' ':(exclude,glob)**/__pycache__/*.pyc')
    [ -z "$changes" ] || fail "Move local changes or extra files out of $app before uninstalling."
    rm -rf -- "$app"
fi
rm -f -- "$launcher"
printf '%s\n' "ABC Harness is uninstalled. Your keys, prompts, skills, papers and results stay in $ABC_HOME;" \
    "delete that folder to remove them too."
