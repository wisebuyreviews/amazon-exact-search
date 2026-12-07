# Amazon Exact Search

**Find the exact thing you bought on Amazon. No more scrolling through pages of near matches.**

| Quick links | |
|---|---|
| 📥 **Request your Amazon order file** (choose "Your Orders") | [https://www.amazon.com/hz/privacy-central/data-requests/preview.html](https://www.amazon.com/hz/privacy-central/data-requests/preview.html) |
| ⬇️ **Download this program** | Click the green **Code** button above → **Download ZIP** |
| ▶️ **How-to video** | [Wisebuy Reviews on YouTube](https://www.youtube.com/@wisebuyreviews) |
| 💬 **Ideas or problems** | [Send them here (Issues)](https://github.com/wisebuyreviews/amazon-exact-search/issues) |

## The problem

Amazon's "Search all orders" box returns loose matches. Search your orders for
`klein screwdriver` and Amazon can return **130 items across 13 pages**: wrenches, sockets,
pruning shears, anything that shares one word. The 3 Klein screwdrivers you actually
bought are scattered across those pages.

## What this does

Amazon Exact Search is a small free program for your own computer. You type words, and it shows
**only the items whose name contains every word you typed**, as whole words, in any order.
It's instant. Every result has **Copy link**, **Open item** and **Open order** buttons.

Same example: `klein screwdriver` gives **3 exact matches** in a fraction of a second.

- Searches your **entire** Amazon order history, back to your first order
- Shows the date range your search covers, and exactly how to add newer orders
- **100% local.** Everything runs on your own computer. Nothing goes to the cloud, nothing is
  uploaded, and no AI is needed to use it. Your orders stay on your computer.
- A yellow **Help** button with a one-screen **Help center**: the how-to video, the link to request
  your Amazon file, adding new orders, sending ideas, and getting the newest version.
- It never logs in to Amazon and never "robot-browses" Amazon. It only uses the official
  file Amazon gives you, plus pages you copy yourself.
- One file, plain Python, no extra installs. Read every line of it if you like.

## How it works

1. **Your full history** comes from Amazon's official **"Request your data" → "Your Orders"**
   download (a `.zip`). Every customer can request it here:
   **[Request your Amazon order file](https://www.amazon.com/hz/privacy-central/data-requests/preview.html)**
2. **Orders placed after that file** are added by copying: the program opens your Amazon orders
   page, you press `Ctrl+A`, `Ctrl+C` (Mac: `Cmd+A`, `Cmd+C`), and it reads the copied page (only real order pages
   are accepted).

---

## Install, 5 minutes (Windows or Mac)

### Windows
1. **Install Python (free, one time):** go to https://www.python.org/downloads/ and click the big
   yellow **Download Python** button. Run it. **Tick "Add python.exe to PATH"** at the bottom, then
   click **Install Now**.
2. **Get the program:** on this GitHub page click the green **Code** button, then **Download ZIP**.
   Right-click the downloaded zip, then **Extract All**. Move the folder to `Documents`.
3. **Start it:** double-click **`amazon_exact_search.pyw`**. A window opens.
   Tip: right-click it, then **Send to**, then **Desktop (create shortcut)** for a desktop icon.

> If Windows asks how to open the file, choose **Python**.

### Mac
1. **Install Python (free, one time):** go to https://www.python.org/downloads/ and click the big
   yellow **Download Python** button. Open the downloaded file and click **Continue** until it's done.
2. **Get the program:** on this GitHub page click the green **Code** button, then **Download ZIP**.
   It unzips by itself in **Downloads**. Move the folder to `Documents`.
3. **Start it:** double-click **`Start on Mac.command`**.
   The first time, the Mac may say it's from an unknown developer: **right-click** it, click
   **Open**, then **Open** again. After that a normal double-click works.
4. On a Mac, use **Cmd** instead of Ctrl: **Cmd+A**, **Cmd+C**. The program shows the right keys.

> Safari unzips downloads by itself. That's fine: the program also finds an unzipped
> **Your Orders** folder in Downloads.

### Or copy the code yourself
Open `amazon_exact_search.pyw` on GitHub, click **Raw**, select all, copy, paste into a plain
text editor and save it as `amazon_exact_search.pyw`.

---

## Get your Amazon order file (one time)

1. In the program click **Get newer file from Amazon**. This opens Amazon's page:
   **[https://www.amazon.com/hz/privacy-central/data-requests/preview.html](https://www.amazon.com/hz/privacy-central/data-requests/preview.html)**
2. Choose **Your Orders** and submit the request.
3. Amazon emails you a download link. Amazon says it can take up to a month; it's often much sooner.
4. Click **Download** next to **Your Orders.zip**. It goes to your **Downloads** folder.
5. Open the program. **It finds the file in Downloads and loads it by itself.**
   (Or click **Load Amazon file** and pick the zip.)

The yellow box at the top shows exactly what your search covers, for example:

> **Your search has orders from Mar 14, 2016 to Nov 26, 2026 (12,847 items)**

## Search

Type words in the big box. Results appear as you type, newest first.

- `klein screwdriver` matches *"Klein Tools 32305 Multi-bit Ratcheting **Screwdriver**"*, but not
  *"Klein Tools Adjustable Wrench"* (no "screwdriver") and not *"Kleiner..."* (not the whole word).
- Tick **words must be in this exact order** to match an exact phrase only.
- **Copy link** copies `https://www.amazon.com/dp/<item>` so you can paste it anywhere.

## Add orders you placed after the file

The yellow box tells you the date, for example *"Orders placed after Nov 26, 2026 are not in your search yet."*

1. Click **Add new orders**. Your Amazon orders page opens in your browser, newest first.
   Sign in to Amazon there if asked.
2. Click on the Amazon page, press **Ctrl+A**, then **Ctrl+C**.
3. Click **Next** at the bottom of Amazon's page and repeat **Ctrl+A**, **Ctrl+C**,
   until you reach orders from the date shown in the yellow box.
4. The program adds them by itself and says **"all caught up!"** when the gap is closed.
   The date in the yellow box moves forward.

Lots of new orders? You can instead request a fresh file from Amazon now and then. Loading a new
file replaces the old one and keeps your copied orders.

## Find something without the file yet

Type your words and click **Find on Amazon**. Amazon's own search opens; on each results page press
`Ctrl+A`, `Ctrl+C`, then **Next**. The exact matches collect in the program as you go.

---

## Make your own .exe (optional)

Prefer a single program file you can share with people who don't have Python?

```
py -m pip install pyinstaller
py -m PyInstaller --onefile --windowed --name "Amazon Exact Search" amazon_exact_search.pyw
```

Your program is `dist\Amazon Exact Search.exe`. Only share .exe files you built yourself.

## Privacy

- The program saves your loaded orders to `my-amazon-orders.json` **next to the program**, on your
  computer only. Delete that file to remove them.
- **Never upload** your `Your Orders.zip` or `my-amazon-orders.json` anywhere. They hold your
  addresses and order details. The included `.gitignore` keeps them out of Git.
- The program makes no internet connections. The buttons just open Amazon pages in your own browser.

## Notes

- Built for **amazon.com** (US). The file part works for any Amazon file with the same columns.
- Works on **Windows** and **Mac**. On Linux the search works (`python3 amazon_exact_search.pyw`),
  but **Add new orders** (copying pages) does not.
- Amazon changes its pages and file layout from time to time. If something stops reading
  correctly, open an issue.

## Build it yourself with Claude

See **[CLAUDE-PROMPT.md](CLAUDE-PROMPT.md)**. Paste that prompt into Claude (Claude Code or claude.ai)
and it builds the same program from scratch.

## Ideas, problems, new versions

- Have an idea or found a problem? Open an **Issue** here: https://github.com/wisebuyreviews/amazon-exact-search/issues (or click
  **Help → Send a comment or idea** in the program).
- To update: download the newest `amazon_exact_search.pyw` from this page and replace your old one.
  Your loaded orders (`my-amazon-orders.json`) are kept. **Help → About** shows your version.
- Watch the how-to video on the **Wisebuy Reviews** YouTube channel: https://www.youtube.com/@wisebuyreviews

## License

MIT. Free to use, change and share. See [LICENSE](LICENSE).

Written by Claude (AI by Anthropic) with instructions from Wisebuy Reviews.
