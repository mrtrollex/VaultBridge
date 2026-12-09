# VaultBridge product website

The static site lives in `public/` and uses HTML, CSS and local images. Python is only needed if
you choose it to serve the local preview. No build step is required.

## Local preview

From the repository root, run:

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory website/public
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in a browser. Asset URLs are relative so the
same files also work under the GitHub Pages project path `/VaultBridge/`.

## Publish manually

1. Make the workflow and website files available on `main`.
2. In the repository's **Settings → Pages**, set **Source** to **GitHub Actions**. If the
   `github-pages` environment has deployment rules, allow deployments from `main`.
3. In **Actions → Deploy product website**, select **Run workflow** on `main`.
4. Open [the published site](https://mrtrollex.github.io/VaultBridge/) after the deployment
   succeeds, then update the deployment status in the main README.

The workflow uploads only `website/public/`. Each deployment requires a manual run and is
independent of application CI and releases.

## Product screenshots

The Search image shows v1.6.0 with a sample Markdown vault. The Overview image is from the
[project's published canary screenshots](../docs/DASHBOARD.md). Both images and the
VaultBridge logo were recovered from the earlier landing page.
