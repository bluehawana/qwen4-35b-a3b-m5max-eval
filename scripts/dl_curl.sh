#!/bin/zsh
# Resumable download of one file from Hugging Face: curl -C - in a loop until the size matches.
# usage: dl_curl.sh <repo> <path-in-repo> <expected-bytes> <dest-dir>
repo=$1; rel=$2; want=$3; dest=$4/${rel:t}
while true; do
  have=$(stat -f %z $dest 2>/dev/null || echo 0)
  [[ $have -ge $want ]] && break
  curl -sL -C - --speed-limit 20000 --speed-time 60 --connect-timeout 20 -o $dest "${HF_ENDPOINT:-https://huggingface.co}/$repo/resolve/main/$rel"
  sleep 3
done
echo "done ${rel:t} $(stat -f %z $dest) bytes"
