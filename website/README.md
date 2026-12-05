# website

The study site: the question, the paper's method, the finding beside its control, a bench that compares 2 of 5 measured gaps on one chart, and an export.

```
npm ci
npm run build     # build/project_data.py writes public/data.json, then vite writes dist/
npm run check     # build/check_projection.py: every shown value equals a claim display value and the rounded run value
npm run preview   # serves dist/ on 127.0.0.1
```

- SITE_BASE sets the path the host serves the site under (vite.config.ts; default "./"). Set it before `npm run build`.
- src/: TypeScript and CSS for the page. build/: the data projection and its check. tools/check_export.py: checks an exported comparison against dist/data.json.
- UI-SPEC.md, palette.json and design-entry.json record the design; UNSLOP_REVIEW.md records the design review.
