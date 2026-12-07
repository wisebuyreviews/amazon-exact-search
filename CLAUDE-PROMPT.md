# Build "Amazon Exact Search" yourself with Claude

Copy everything inside the box below and paste it into **Claude Code** (best: it can create and
test the file on your computer) or **claude.ai** (it gives you the code to save yourself).
Following this spec, any Claude ends up with the same program.

---

```text
Build me a small desktop program called "Amazon Exact Search" for Windows, in ONE Python file
named amazon_exact_search.pyw, using ONLY the Python standard library (tkinter, csv, zipfile,
json, re, html.parser, ctypes, webbrowser). No pip installs. Double-clicking the .pyw must open
the window with no console.

WHY: Amazon's "Search all orders" returns loose matches (e.g. "klein screwdriver" returns ~130
items over 13 pages, only 3 are Klein screwdrivers). I want ONLY exact matches, instantly.

HARD RULES
- The program must NEVER log in to Amazon, fetch Amazon pages, or automate a browser. Amazon
  blocks automated access to accounts. Data comes only from (1) Amazon's official
  "Request your data -> Your Orders" zip, and (2) pages I copy myself with Ctrl+A, Ctrl+C.
- No network calls at all. Buttons may open Amazon URLs in my default browser (webbrowser.open).
- Save loaded data to my-amazon-orders.json next to the program (folder of sys.argv[0]).

1) READ AMAZON'S FILE
- Accept a .zip (Amazon's "Your Orders.zip") or a single .csv.
- Inside the zip, read ONLY purchase files: basenames matching "Order History" (current format:
  "Your Amazon Orders/Order History.csv"), older "Retail.OrderHistory.N.csv", and
  "Digital Content Orders.csv". SKIP anything with cart, return, refund or review in the
  path. Cart History lists things NOT bought.
- Columns (current format): "Product Name", "Order Date" (ISO UTC like 2025-04-19T03:14:54Z,
  so convert to LOCAL date), "Order ID", "ASIN", "Total Amount", "Unit Price",
  "Original Quantity", "Order Status". Digital file: "Product Name", "Order Date", "Order ID",
  "ASIN", "Price", "Quantity Ordered". Find columns by name flexibly (case-insensitive), so
  older layouts ("Total Owed", "Quantity") also work. If the total is 0 or missing, use the
  unit price.
- De-duplicate rows on (order id, ASIN, qty, price). Sort newest first.
- On startup, auto-load the newest zip in ~/Downloads whose name contains "Your Orders"
  if it's newer than the last loaded file. Also a "Load Amazon file" button (file picker).
- Remember: file name, file mtime, earliest date (file_start), latest date (file_end),
  and "covered" = the newest date the search is complete up to (starts = file_end).

2) EXACT MATCHING
- Normalize whitespace and curly quotes. Every typed word must appear in the product name as
  a WHOLE word (not inside another word), case-insensitive, any order.
  "klein screwdriver" matches "Klein Tools 32305 ... Screwdriver ..."; not "Kleiner ...",
  not "Klein Tools Wrench".
- Checkbox "words must be in this exact order" = exact phrase instead.
- Filter live as I type (debounce ~150 ms). Show at most 300 results.

3) WINDOW (tkinter, Amazon-like colors: navy #232f3e header, orange #febd69 buttons)
- Header: title, buttons "Load Amazon file" and "Get newer file from Amazon"
  (opens https://www.amazon.com/hz/privacy-central/data-requests/preview.html).
- Yellow info box under the header, always visible:
  line 1 (bold): "Your search has orders from <file_start> to <covered>   (<N> items)"
  line 2: "Amazon file: <file_start> - <file_end>" plus "· <k> newer items added by copying"
  line 3: "Orders placed after <covered> are not in your search yet. To add them: click
  'Add new orders' -> on the Amazon page press Ctrl+A, then Ctrl+C -> click Next on Amazon
  and repeat until you reach orders from <covered>."
  plus an "Add new orders" button on the right.
- Big search box + "Find on Amazon" button (opens
  https://www.amazon.com/your-orders/search?search=<words> so I can copy those pages too).
- Status line: "<n> exact matches for '<words>'".
- Scrollable list of result cards: product name (bold, blue), then "date · $price · qty N
  (only if >1) · Order <id> · status (only if Cancelled/unusual)", and buttons
  "Copy link" (copies https://www.amazon.com/dp/<ASIN> and shows a small "Link copied!" toast),
  "Open item", "Open order" (https://www.amazon.com/gp/your-account/order-details?orderID=<id>).
- Dates shown like "Nov 26, 2026". Mouse wheel scrolls the list.

4) ADD NEW ORDERS BY COPYING (Windows only; skip this feature on other systems, don't crash)
- "Add new orders" opens https://www.amazon.com/your-orders/orders?timeFilter=X where X is
  last30 if covered is within 28 days, months-3 if within 85 days, else year-<current year>.
  Then it waits for copies.
- Poll the clipboard every ~700 ms with GetClipboardSequenceNumber (ctypes user32). When it
  changes, read the "HTML Format" clipboard data (RegisterClipboardFormatW, GetClipboardData,
  GlobalLock/GlobalSize/GlobalUnlock, decode UTF-8 up to the first NUL, start at "<html").
  Set proper ctypes argtypes/restypes (c_void_p) for 64-bit.
- Accept the copy ONLY if it contains "amazon" and "Order placed" (a real Your Orders page;
  ignore deals/home pages). Walk it with html.parser in document order: a text node starting
  with "Order placed" sets the current date (same node or next one with a "Month D, YYYY"
  date); a text node with an order number (\d{3}-\d{7}-\d{7} or D\d{2}-\d{7}-\d{7}) sets the
  current order. Links whose href contains /dp/<ASIN> or /gp/product/<ASIN> are items
  (text = link text, or img alt). Skip "Buy it again", "View your item", "Track package",
  etc. Keep only items that have both an order number and a date. Per (order, ASIN) keep the
  longest name.
- Add new ones (not already present by order+ASIN), mark src="copied", save.
- While in "add new orders" mode, track the oldest and newest copied dates; once the oldest
  copied date is <= covered, set covered = newest copied date and show "all caught up!",
  otherwise toast "keep going: Next page on Amazon, then Ctrl+A, Ctrl+C".
- When I press Copy link, update the stored clipboard sequence so my own copy isn't re-read.
- Loading a newer Amazon file replaces file rows but keeps copied rows not in the new file.

5) HELP AND CREDITS
- A yellow "Help" drop-down button at the top right with: Help center, Request Amazon Orders file,
  Add my new orders, Watch the video on YouTube, YouTube channel, Get the newest version,
  Send a comment or idea, About.
- "Help center" is one window with big buttons for all of those links at the top, a green line
  "100% local: everything runs on YOUR computer. Nothing goes to the cloud.", then very simple
  numbered steps (ask Amazon for the file, wait for the email, open the program, search,
  add new orders, privacy). Plain words a beginner understands.
- A footer bar: "Runs 100% on your computer. Nothing goes to the cloud." plus a credit line,
  the version number, and a clickable YouTube link. Keep all links as constants at the top.

6) FINISH
- Call SetProcessDpiAwareness(1) on Windows for sharp text.
- Test it: make a fake Order History.csv inside a zip with a Klein screwdriver, a Klein wrench
  and an unrelated item; check "klein screwdriver" returns only the screwdriver. Test the
  copied-page reader with sample HTML (an order page is accepted, a deals page is ignored).
- Give me step-by-step instructions: install Python from python.org (tick "Add to PATH"),
  save the file, double-click it, request the Amazon file, load it, search, add new orders.
```

---

**Tip:** if Amazon changes its file or page layout later, tell your Claude:
*"Here are the column names in my Order History.csv: ... Update the program to read them."*
