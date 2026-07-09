# Brand assets

## Logo for post creatives

Place your logo here so it appears on every generated flyer (top-left):

- **`assets/logo_white.png`** — preferred (a **white**, transparent-background PNG;
  the flyers have a dark gradient, so a white logo reads best), **or**
- **`assets/logo.png`** — used if no white version is present.

Alternatively, point to any file via the `CHAUWK_LOGO_PATH` environment variable
(in `.env`), e.g.:

```
CHAUWK_LOGO_PATH=C:/path/to/your/logo.png
```

### Tips
- Use a **PNG with a transparent background** for a clean overlay.
- The logo is auto-scaled to ~54px tall (width up to 340px); any aspect ratio works.
- If no logo file is found, the flyers fall back to the text wordmark ("Chauwk").
- The logo is cached in memory — **restart the app** after adding/replacing it.
