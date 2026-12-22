# Rebuilding the public kit

Use an existing reviewed commit of the `starter` branch. Run the following from
a checkout of `main` that contains the current [file list](starter-files.txt).

```sh
python3 tools/package-studio.py --starter origin/starter --out renders/release-candidate
```

This reads committed Git objects and writes into a new directory. A symlink, an
unlisted name or a missing entry aborts packaging. No files from the working tree
are added to the archive. The English instructions and Russian production cards
travel together. The [setup guide](SETUP.md) in the current checkout supplies
its own checksum. The helper neither creates a commit nor publishes a release.

## Before publishing

1. Review the exact starter diff and its [media ledger](../atlas/SHA256SUMS).
   Keep only original study frames, permitted exports, source links and teaching
   code. Inspect file metadata, public paths and material credits. Exclude
   private references, drafts, generated shots, access data and project logs.
2. Run `node tools/check-studio.mjs --media` and the two
   [Python experiments](../atlas/lab/README.md) in a clean copy. Reimport both
   GLBs in Blender. Check each study page and the local comparison.
3. After `npm ci` and installing Playwright Chromium, run `npm run models`,
   `npm run build` and `npm run smoke`. Inspect a generated study pack with and
   without `--media`, including a short `--pdf` selection.
4. Compare every unpacked ZIP entry to the chosen starter commit. Restore the
   Markdown source in another empty directory, first offline and then with its
   companion media. Run `node tools/check-studio.mjs --text` for the smaller
   copy and `node tools/check-studio.mjs` for the complete one. Confirm that a
   second extraction leaves the existing output intact.
5. Keep the ZIP, source document, setup guide and `SHA256SUMS` together.
   Verify both public branch heads and the downloaded bytes after release.

The [catalogue](../atlas/README.md) is derived from [index.json](../atlas/index.json).
Use `node tools/study.mjs --catalogue` to preview the generated Markdown.
Review the readable diff when changing metadata. Replace a checksum only after
inspecting its asset. Updating the PDF, model or film still is a separate editorial
decision from running the packager.
