#!/usr/bin/env bash
# Mock Room setup for macOS and Linux:  ./setup.sh   (safe to run again; it never overwrites your files)
#   --non-interactive   ask nothing      --skip-claude   don't check Claude Code (automated tests)
set -u
cd "$(dirname "$0")"
ROOT="$(pwd)"
ASK=1; CLAUDE_CHECK=1
for a in "$@"; do
  case "$a" in --non-interactive) ASK=0 ;; --skip-claude) CLAUDE_CHECK=0 ;; esac
done
step() { printf '\n\033[36m== %s\033[0m\n' "$1"; }
ok() { printf '   \033[32mOK\033[0m  %s\n' "$1"; }
warn() { printf '   \033[33m!\033[0m   %s\n' "$1"; }
fail() { printf '\n\033[31mSetup stopped: %s\033[0m\n' "$1"; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }
export PATH="$PATH:$HOME/.local/bin"

step "Python"
PY=""
for c in python3.14 python3.13 python3.12 python3; do
  if have "$c" && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 12))' 2>/dev/null; then PY="$(command -v "$c")"; break; fi
done
if [ -z "$PY" ] && have brew; then brew install python && PY="$(command -v python3)"; fi
[ -n "$PY" ] || fail "Python 3.12+ is needed (macOS: brew install python; Ubuntu: sudo apt install python3.12)."
ok "$("$PY" --version) at $PY"

step "Node.js"
node_ok() { have node && node -e 'const [a,b]=process.versions.node.split(".").map(Number); process.exit(a>22||(a===22&&b>=13)?0:1)'; }
if ! node_ok && have brew; then brew install node; fi
if node_ok; then
  ok "Node $(node --version)"
  (cd mockroom/backend && npm install --no-audit --no-fund --loglevel=error) && ok "Express installed" \
    || warn "npm install failed; back-end rounds won't start until it works."
else
  warn "Node 22.13+ isn't installed: everything works except back-end rounds (https://nodejs.org)."
fi

if [ "$CLAUDE_CHECK" = 1 ]; then
  step "Claude Code"
  if ! have claude; then
    echo "   Installing Claude Code with Anthropic's installer..."
    curl -fsSL https://claude.ai/install.sh | bash
    export PATH="$PATH:$HOME/.local/bin"
  fi
  have claude || fail "Claude Code didn't install (https://claude.com/claude-code)."
  if claude auth status 2>/dev/null | grep -q '"loggedIn": *true'; then ok "Claude Code is signed in"
  elif [ "$ASK" = 1 ]; then claude auth login
  else warn "Claude Code isn't signed in. Run: claude auth login"; fi
fi

step "Your files"
mkdir -p data sessions/mocks sessions/pair reps/sets
for f in profile/templates/*.md; do [ -e "profile/$(basename "$f")" ] || cp "$f" profile/; done
ok "profile/ (resume.md, stories.md, pitch.md, projects.md): fill these in for the voice rounds"
[ -e .env ] || cp .env.example .env
env_get() { sed -n "s/^[[:space:]]*$1[[:space:]]*=[[:space:]]*//p" .env | head -1; }
env_set() { "$PY" - "$1" "$2" <<'EOF'
import re, sys
k, v = sys.argv[1], sys.argv[2]
lines = open(".env", encoding="utf-8").read().splitlines()
i = next((n for n, l in enumerate(lines) if re.match(rf"\s*#?\s*{k}\s*=", l)), None)
if i is None: lines.append(f"{k}={v}")
else: lines[i] = f"{k}={v}"
open(".env", "w", encoding="utf-8").write("\n".join(lines) + "\n")
EOF
}
if [ "$ASK" = 1 ]; then
  [ -n "$(env_get YOUR_NAME)" ] || { read -rp "   Your first name (Enter to skip): " n; [ -n "$n" ] && env_set YOUR_NAME "$n"; }
  echo "   Voice works with no keys (Chrome's own). Free-tier keys make it much better; Enter skips (links in .env.example)."
  for k in DEEPGRAM_API_KEY ASSEMBLY_AI_API_KEY ELEVENLABS_API_KEY GEMINI_API_KEY; do
    [ -n "$(env_get $k)" ] || { read -rp "   $k: " v; [ -n "$v" ] && env_set "$k" "$v"; }
  done
fi
ok ".env (your keys; never committed)"

if [ "$(uname)" = Linux ] && [ -d "$HOME/.local/share/applications" ]; then
  cat > "$HOME/.local/share/applications/mockroom.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Mock Room
Comment=Spoken mock interviews on your Claude
Exec="$PY" -X utf8 "$ROOT/mockroom/launch.py" %u
Icon=$ROOT/mockroom/static/icon.svg
Terminal=false
Categories=Education;Development;
StartupWMClass=127.0.0.1
EOF
  ok "Mock Room is in your app menu"
fi

step "Starting the room"
"$PY" -X utf8 mockroom/launch.py --server || fail "the server didn't start; see data/server.log"
ok "Running at http://127.0.0.1:8765/"
echo
echo "Done. Open it any time with:  $PY mockroom/launch.py"
echo "Pair (LeetCode helper): chrome://extensions > Developer mode > Load unpacked > $ROOT/pair/extension"
echo "In this folder, run 'claude' and type /prep for a study partner that drives the room."
[ "$ASK" = 1 ] && "$PY" -X utf8 mockroom/launch.py
exit 0
