# Jellyfin Plugin List

An automatically updated list of Jellyfin plugins: see [PLUGINS.md](PLUGINS.md).

It combines the plugin manifests in `sources.txt` with a GitHub repository search.
A GitHub Action refreshes the list every Monday.

Run it yourself with `python3 update.py` (set `GITHUB_TOKEN` for higher rate limits).

To add a plugin repository, add its manifest URL to `sources.txt`.
