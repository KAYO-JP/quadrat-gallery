#!/bin/bash
# Double-click to assemble the deployable site into  _site/  .
# Then upload the CONTENTS of _site/ to  kayo39.sakura.ne.jp/quadrat-gallery/ .
cd "$(dirname "$0")" || exit 1

rm -rf _site
mkdir -p _site/assets
cp index.html _site/
cp assets/works.js assets/favicon-48.png assets/favicon-512.png assets/apple-touch-icon.png _site/assets/
rsync -a --delete assets/works/ _site/assets/works/
find _site -name '.DS_Store' -delete
printf 'AddType image/webp .webp\n' > _site/.htaccess

echo
echo "  _site/ ready — $(du -sh _site | cut -f1)"
echo "  files: $(find _site -type f | wc -l | tr -d ' ')"
echo
echo "  Upload the CONTENTS of _site/  ->  kayo39.sakura.ne.jp/quadrat-gallery/"
echo "  (index.html goes at /quadrat-gallery/index.html, images at /quadrat-gallery/assets/works/...)"
echo
echo "  Tip: download the current /quadrat-gallery/ as a backup before overwriting."
echo
