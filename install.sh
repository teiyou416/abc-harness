#!/bin/sh
# Install ABC Harness for a researcher who uses it but does not change it.
#
#   curl -fsSL https://raw.githubusercontent.com/teiyou416/abc-harness/main/install.sh | sh
#
# Puts the repository in ~/.abc/app, installs its dependencies with uv, and adds an `abc` command to
# ~/.local/bin. Running it again updates the install, as does `abc update`. macOS and Linux only.
# ABC_HOME, ABC_REPO, ABC_BRANCH and ABC_BIN override where it installs from and to.
set -eu

ABC_HOME="${ABC_HOME:-$HOME/.abc}"
ABC_REPO="${ABC_REPO:-https://github.com/teiyou416/abc-harness.git}"
ABC_BRANCH="${ABC_BRANCH:-main}"
ABC_BIN="${ABC_BIN:-$HOME/.local/bin}"
APP="$ABC_HOME/app"

say() { printf '%s\n' "$*"; }
fail() { printf 'error: %s\n' "$*" >&2; exit 1; }

command -v git >/dev/null 2>&1 || fail "git is not installed; install it first (macOS: xcode-select --install)"

if ! command -v uv >/dev/null 2>&1; then
    say "Installing uv (https://docs.astral.sh/uv/)..."
    command -v curl >/dev/null 2>&1 || fail "curl is needed to install uv"
    curl -LsSf https://astral.sh/uv/install.sh | sh
    PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
    command -v uv >/dev/null 2>&1 || fail "uv was installed but is not on PATH; open a new terminal and run this again"
fi
UV="$(command -v uv)"

mkdir -p "$ABC_HOME"
if [ -d "$APP/.git" ]; then
    say "Updating $APP..."
    git -C "$APP" fetch --quiet origin "$ABC_BRANCH"
    git -C "$APP" checkout --quiet "$ABC_BRANCH"
    git -C "$APP" merge --quiet --ff-only "origin/$ABC_BRANCH"
else
    say "Downloading ABC Harness to $APP..."
    git clone --quiet --branch "$ABC_BRANCH" "$ABC_REPO" "$APP"
fi

say "Installing dependencies..."
"$UV" sync --quiet --frozen --no-dev --project "$APP"

mkdir -p "$ABC_BIN"
cat > "$ABC_BIN/abc" <<EOF
#!/bin/sh
# Written by install.sh: runs ABC Harness from $APP. \`abc update\` updates it.
if [ "\${1:-}" = update ]; then
    # A copy runs, because updating the repository rewrites install.sh while sh is still reading it.
    script="\$(mktemp)" && cp "$APP/install.sh" "\$script" || exit 1
    ABC_HOME="$ABC_HOME" ABC_REPO="$ABC_REPO" ABC_BRANCH="$ABC_BRANCH" ABC_BIN="$ABC_BIN" sh "\$script"
    status=\$?; rm -f "\$script"; exit \$status
fi
exec env ABC_HOME="$ABC_HOME" "$UV" run --quiet --frozen --no-dev --project "$APP" abc-harness "\$@"
EOF
chmod +x "$ABC_BIN/abc"

say ""
say "Installed. Try it from any folder:"
say "  abc chat"
say "The first run asks for your model API key and Modal token and saves them to $ABC_HOME/.env."
say "Your papers, skills and results go into $ABC_HOME (papers/, skills/, runs/), whichever folder you run it from."
say "Update later with: abc update"
case ":$PATH:" in
    *":$ABC_BIN:"*) ;;
    *) say ""
       say "Note: $ABC_BIN is not on your PATH. Add this line to ~/.zshrc or ~/.bashrc, then open a new terminal:"
       say "  export PATH=\"$ABC_BIN:\$PATH\"" ;;
esac
