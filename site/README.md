# Blueprint website

Open `index.html` directly in a browser, or run the following from the repository root and open [localhost:8000](http://localhost:8000).

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory site
```

The site has no build step. Serve the contents of this folder together. All fonts and artwork are local.

- `index.html` contains the page, walkthrough, and links to the weather station files on GitHub.
- `drawings.js` draws the three concept illustrations as SVG. These are stylized views, unsuitable for fabrication.
- `site.js` handles the controls and creates a Markdown brief in the browser. The form keeps answers in memory until the page reloads. It sends no requests and runs no AI: the user gives the brief to their own coding agent, which follows `AGENTS.md`.
- `style.css` contains the layout, animation, and mobile styles. The Latin subsets of Inter, Space Grotesk, and IBM Plex Mono are bundled with their licenses in `fonts/`.
