# Expense dashboard

A private expense tracker that runs entirely in your browser.

- Your data is encrypted in the browser with AES-256-GCM, using a key derived from your passphrase (PBKDF2-SHA256, 600,000 iterations). Only the encrypted vault is stored, in this browser's localStorage.
- The page makes no requests to other sites. The Roboto font, Material Symbols icons and the PDF reader (pdf.js) are bundled, and a strict Content-Security-Policy blocks everything else.
- The page locks itself after a period of inactivity. You can also lock it yourself from the sidebar.
- **Your passphrase cannot be recovered.** Use **Security → Download encrypted backup** regularly. A backup also lets you move your data to another browser or device.

`src/` keeps the source for reference: the dashboard (`index.source.html`), the lock screen (`lock.js`) and the script that builds the site (`build.py`). The script expects its original layout: `index.html` at the top, with `build.py` and `lock.js` in `hosted/`.

## Design and third-party files

The interface follows [Material Design 3](https://m3.material.io/) (colour roles generated with material-color-utilities, Roboto type scale, Material Symbols icons).

- Roboto: SIL Open Font License 1.1 (`fonts/ROBOTO-LICENSE.txt`)
- Material Symbols: Apache License 2.0 (`vendor/MATERIAL-SYMBOLS-LICENSE.txt`)
- pdf.js: Apache License 2.0 (`vendor/PDFJS-LICENSE.txt`)
