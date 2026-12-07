# Expense dashboard

A private expense tracker that runs entirely in your browser.

- Your data is encrypted in the browser with AES-256-GCM, using a key derived from your passphrase (PBKDF2-SHA256, 600,000 iterations). Only the encrypted vault is stored, in this browser's localStorage.
- The page makes no requests to other sites. The Inter font (used where the system font isn't SF Pro), Material Symbols icons and the PDF reader (pdf.js) are bundled, and a strict Content-Security-Policy blocks everything else. The Invest view lists the sources for its rates as links; they open only if you click them.
- The page locks itself after a period of inactivity. You can also lock it yourself from the sidebar.
- **Your passphrase cannot be recovered.** Use **Security → Download encrypted backup** regularly. A backup also lets you move your data to another browser or device.

`src/` keeps the source for reference: the dashboard (`index.source.html`), the lock screen (`lock.js`) and the script that builds the site (`build.py`). The script expects its original layout: `index.html` at the top, with `build.py` and `lock.js` in `hosted/`.

## Design and third-party files

The interface follows Apple's [Human Interface Guidelines](https://developer.apple.com/design/): a translucent sidebar and toolbar, iOS-style controls (segmented controls, switches, grouped lists), Apple's system colours, and a floating tab bar on phones. It uses the system font, which is SF Pro on Apple devices, and falls back to the bundled Inter elsewhere. Apple's SF Symbols can't be used on the web, so the icons are Material Symbols Rounded.

- Inter: SIL Open Font License 1.1 (`fonts/INTER-LICENSE.txt`)
- Material Symbols: Apache License 2.0 (`vendor/MATERIAL-SYMBOLS-LICENSE.txt`)
- pdf.js: Apache License 2.0 (`vendor/PDFJS-LICENSE.txt`)
