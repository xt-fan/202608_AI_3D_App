#!/bin/bash
# Double-click this file in Finder to launch the GLB Inspector web GUI.
# It starts the Vite dev server and opens your browser to it automatically.
cd "$(dirname "$0")"

# Double-clicking runs this script without your normal shell startup files,
# so node/npm (installed via nvm) aren't on PATH unless we load nvm ourselves.
export NVM_DIR="$HOME/.nvm"
if [ -s "$NVM_DIR/nvm.sh" ]; then
  \. "$NVM_DIR/nvm.sh"
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "ERROR: npm not found even after loading nvm."
  echo "Open a normal Terminal, cd into this folder, and run: npm run dev"
  read -p "Press Enter to close..."
  exit 1
fi

if [ ! -d node_modules ]; then
  echo "Installing dependencies (first run only)..."
  npm install
fi

(sleep 2 && open http://localhost:5173) &
npm run dev
