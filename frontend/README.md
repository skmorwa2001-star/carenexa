# CareNexa Frontend

The frontend is a responsive browser application made with HTML, CSS, and native JavaScript modules. It has no separate build step or npm dependency installation. FastAPI serves it from the same origin as the API.

## Run

Start the backend from the repository root, following [`../backend/README.md`](../backend/README.md). Then open http://127.0.0.1:8000.

Do not open `index.html` directly from disk: API requests, module imports, and WebSocket events expect the app to be served over HTTP.

## Structure

- `index.html` — application shell, header, navigation, and shared dialogs
- `js/app.js` — startup, navigation, actions, and role switching
- `js/api.js` — API client for `/api/v1`
- `js/state.js` — shared client-side application state
- `js/socket.js` — live events and in-app notices
- `js/speech.js` — browser speech support
- `js/views/` — dashboard and feature screens
- `css/design-tokens.css` — shared colors, typography, and sizing tokens
- `css/base.css` — application shell, layout, and responsive rules
- `css/components.css` — cards, forms, alerts, dialogs, and dashboard styling
- `css/senior-accessibility.css` — larger text and touch-target overrides
- `assets/` — frontend images and icons

## Accessibility and responsive behavior

The UI supports desktop, tablet, and phone layouts, keyboard focus styling, reduced-motion preferences, and a senior accessibility mode. Text size can be changed from the header and is saved in browser storage. The interface also includes language selection and browser-provided speech features where supported.

## Local checks

There is no frontend build command. If Node.js is installed, check the JavaScript syntax from PowerShell at the repository root:

```powershell
Get-ChildItem frontend\js -Filter *.js -Recurse | ForEach-Object { node --check $_.FullName }
```

Use the backend API tests and workflow checks described in [`../backend/README.md`](../backend/README.md) for integration validation.
