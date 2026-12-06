#!/bin/bash
# Hearthwood Coffee: publishes preview/ (render it first: NODE_PATH=<liquidjs>/node_modules node tools/preview.cjs).
# Publishes to the gh-pages branch of github.com/isaiahbjork/hearthwood-coffee as a normal commit (no force-push).
# GitHub Pages serves gh-pages; main holds the source and README and is never touched here.
set -e
# case-study.mp4 at the site root is the README's case-study video, published on its own; the exclude keeps --delete from removing it.
REPO=isaiahbjork/hearthwood-coffee
ROOT=$(cd "$(dirname "$0")/.." && pwd)

OUT="$ROOT/preview"
TMP=$(mktemp -d)
git clone -q --depth 1 --branch gh-pages "https://github.com/$REPO.git" "$TMP"
rsync -a --delete --exclude .git --exclude case-study.mp4 --exclude .DS_Store "$OUT/" "$TMP/"
touch "$TMP/.nojekyll"
cd "$TMP" && git add -A
if git diff --cached --quiet; then echo "gh-pages already up to date"; else git commit -qm "Publish site build" && git push -q origin gh-pages; fi
cd "$ROOT" && rm -rf "$TMP"
echo "https://isaiahbjork.github.io/${REPO#*/}/"
