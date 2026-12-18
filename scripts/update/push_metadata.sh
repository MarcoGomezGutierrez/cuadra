#!/usr/bin/env bash
# Publishes a metadata folder as the single commit of its branch. Used by the release and the renewal workflows, in CI only.
#
#   UPDATE_DEPLOY_KEY=<private SSH key> push_metadata.sh <folder> <branch> <commit message>
#
# It pushes over SSH with the deploy key, because the repository rules let only the owner and that key write to these branches.
set -euo pipefail
folder="$1"; branch="$2"; message="$3"
: "${UPDATE_DEPLOY_KEY:?the deploy key is not available (secret UPDATE_DEPLOY_KEY)}"

key="$(mktemp)"
trap 'rm -f "$key"' EXIT
# tr: a secret saved from Windows can carry CRLF line ends, which ssh refuses to read
printf '%s\n' "$UPDATE_DEPLOY_KEY" | tr -d '\r' > "$key"
chmod 600 "$key"

cd "$folder"
rm -rf .git
git init --quiet -b "$branch"
git add -A
git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" commit --quiet -m "$message"
GIT_SSH_COMMAND="ssh -i $key -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new" \
  git push --quiet --force "git@github.com:${GITHUB_REPOSITORY}.git" "HEAD:refs/heads/$branch"
