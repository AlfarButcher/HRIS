#!/usr/bin/env bash
# Executed remotely by GitHub Actions. No credentials or application .env are copied.
set -Eeuo pipefail
app_path=${1:?Absolute deployment directory required}
expected_commit=${2:?Commit SHA required}
source_bundle=${3:?Tested source bundle required}
asset_archive=${4:?Tested asset archive required}
[[ "$app_path" = /* && "$expected_commit" =~ ^[a-f0-9]{40}$ ]] || exit 2
cd "$app_path"
test -f .env || { echo 'Provision the production .env before deployment.' >&2; exit 1; }
test -f "$source_bundle"
test -f "$asset_archive"
mkdir -p storage/framework/{cache,sessions,views} storage/logs bootstrap/cache
exec 9>storage/deploy.lock
flock -n 9 || { echo 'Another deployment is running.' >&2; exit 1; }
test -z "$(git status --porcelain --untracked-files=no)" || { echo 'Tracked server files have local changes; deployment stopped.' >&2; exit 1; }
[[ "$(git branch --show-current)" = main ]] || { echo 'Server checkout must use main.' >&2; exit 1; }
command -v composer >/dev/null
php -r 'exit(PHP_VERSION_ID >= 80401 ? 0 : 1);'

# Verify the exact release tested by CI before accepting it.
git bundle verify "$source_bundle"
[[ "$(git bundle list-heads "$source_bundle" HEAD | awk '{print $1}')" = "$expected_commit" ]]
git fetch "$source_bundle" HEAD
[[ "$(git rev-parse FETCH_HEAD)" = "$expected_commit" ]]
git merge-base --is-ancestor HEAD "$expected_commit"
if git show-ref --verify --quiet refs/remotes/origin/main; then
    git merge-base --is-ancestor refs/remotes/origin/main "$expected_commit"
fi
asset_dir=$(mktemp -d)
trap 'rm -rf "$asset_dir"' EXIT
tar -xzf "$asset_archive" -C "$asset_dir"
test -f "$asset_dir/build/manifest.json"
# Save a consistent database backup before applying migrations. The helper runs
# against the current production checkout/config, before source is switched.
git show "$expected_commit:scripts/backup-database.php" > "$asset_dir/backup-database.php"
php "$asset_dir/backup-database.php" "$app_path"

# This in-place deployment requires a short maintenance window.
php artisan down --retry=30
trap 'result=$?; rm -rf "$asset_dir"; if (( result != 0 )); then echo "Deployment failed; application stays in maintenance. Inspect logs, fix, then run php artisan up." >&2; fi; exit "$result"' EXIT
git merge --ff-only "$expected_commit"
composer install --no-dev --prefer-dist --no-interaction --optimize-autoloader
mkdir -p public/build
cp -a "$asset_dir/build/." public/build/
php artisan optimize:clear
php artisan migrate --force
if [[ ! -e public/storage ]]; then php artisan storage:link; fi
php artisan optimize
php artisan queue:restart
git update-ref refs/remotes/origin/main "$expected_commit"
php artisan up
echo "Deployed $expected_commit"
