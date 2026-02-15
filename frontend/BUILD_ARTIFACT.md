Build artifact notes

- The frontend uses `react-scripts build` (see `package.json`), which outputs a production bundle under `frontend/build`.
- CI pipelines should archive or upload the `frontend/build` directory as an artifact.

Example (GitHub Actions) step:

```yaml
- name: Build frontend
  working-directory: frontend
  run: npm ci && npm run build

- name: Upload frontend artifact
  uses: actions/upload-artifact@v4
  with:
    name: frontend-build
    path: frontend/build
```
