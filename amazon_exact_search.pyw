"""Amazon Exact Search (Windows) - double-click to run.

Searches the order file Amazon gives you ("Request your data" -> "Your Orders")
and shows ONLY the items whose name contains every word you type, each with a
"Copy link" button. Instant, works offline, nothing is sent anywhere.

The first time: click "Load Amazon file" and pick the .zip Amazon sent you
(or the Retail.OrderHistory .csv inside it). It is remembered after that.
Newer "Your Orders" zips in your Downloads folder are picked up automatically.
New orders since then: click "Add new orders", then Ctrl+A, Ctrl+C on each
Amazon orders page (Next, repeat) - they are added and kept.
Works on Windows and Mac. Needs Python 3 from python.org. No extra installs.
"""
import csv
import io
import json
import os
import re
import sys
import tkinter as tk
import webbrowser
import zipfile
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

HERE = os.path.dirname(os.path.abspath(sys.argv[0]))
DATA = os.path.join(HERE, "my-amazon-orders.json")
AMAZON = "https://www.amazon.com"
RECENT_URL = "https://www.amazon.com/your-orders/orders?timeFilter=months-3"
REQUEST_URL = "https://www.amazon.com/hz/privacy-central/data-requests/preview.html"
DOWNLOADS = os.path.join(os.path.expanduser("~"), "Downloads")
MAC = sys.platform == "darwin"
KEY = "Cmd" if MAC else "Ctrl"  # Mac keyboards use Cmd+A / Cmd+C

VERSION = "1.2"
VERSION_DATE = "Dec 7, 2026"
# Links for the Help menu. Change them here if they move.
CHANNEL_URL = "https://www.youtube.com/@wisebuyreviews"  # the channel
YOUTUBE_URL = CHANNEL_URL  # the video (put the video link here once it is posted)
GITHUB_URL = "https://github.com/wisebuyreviews/amazon-exact-search"  # newest version
IDEAS_URL = GITHUB_URL + "/issues"  # comments and ideas go to GitHub "Issues"
LOCAL_NOTE = "100% local: everything runs on YOUR computer. Nothing goes to the cloud. No uploads, no AI needed."
CREDIT = "Written by Claude (AI by Anthropic) with instructions from Wisebuy Reviews"

HELP_STEPS = [
    ("What this does",
     "Amazon's order search shows you lots of things you did NOT buy.\n"
     "This program shows ONLY the things you bought that have every word you type.\n"
     "It runs only on your computer. Nothing goes to the cloud, nothing is uploaded,\n"
     "no AI is used, and it never logs in to Amazon for you.", None),
    ("Step 1:  Ask Amazon for your orders file (one time)",
     "Click the button below. Amazon opens. Sign in if it asks.\n"
     "Pick  \u201cYour Orders\u201d  and click  Submit Request.\n"
     "Amazon sends you an email to confirm. Click the link in that email.", "request"),
    ("Step 2:  Wait for Amazon's email",
     "Amazon emails you when the file is ready (usually a few hours to a few days).\n"
     "In that email click  Download  next to  Your Orders.zip.\n"
     "Let it save in your  Downloads  folder. Do NOT open or unzip it.", None),
    ("Step 3:  Open this program again",
     "It finds  Your Orders.zip  in Downloads all by itself and reads all your orders.\n"
     "(If you saved it somewhere else, click  Load Amazon file  at the top and pick it.)", None),
    ("Step 4:  Search",
     "Type words in the big white box, like:  klein screwdriver\n"
     "Only items with ALL those words show up.\n"
     "Click  Copy link  to copy the item's Amazon link, then paste it anywhere (Ctrl+V).\n"
     "Open item  shows it on Amazon.  Open order  shows the order.", None),
    ("New orders since your file?",
     "The yellow box shows the date your search goes up to.\n"
     "1. Click  Add new orders  (yellow button). Your Amazon orders page opens.\n"
     "2. Click anywhere on the Amazon page, press  Ctrl+A,  then  Ctrl+C.\n"
     "3. Click  Next  at the bottom of the Amazon page. Press  Ctrl+A,  Ctrl+C  again.\n"
     "4. Keep going until you reach the date in the yellow box. It says  All caught up!\n"
     "Lots of new orders? Just ask Amazon for a fresh file (Step 1) every few months.", "add"),
    ("Your privacy",
     "Your orders are saved only in  my-amazon-orders.json  next to this program.\n"
     "Never share that file or  Your Orders.zip  with anyone. Delete them anytime.", None),
]


HELP_STEPS = [(h, b.replace("Ctrl+", KEY + "+"), x) for h, b, x in HELP_STEPS]


def keys(text):
    """Use the right key names for this computer (Ctrl on Windows, Cmd on Mac)."""
    return text.replace("Ctrl+", KEY + "+")


def norm(s):
    s = (s or "").replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip()


# ---------------- reading Amazon's file ----------------
def pick(headers, *patterns):
    low = [h.lower().strip() for h in headers]
    for p in patterns:
        for i, h in enumerate(low):
            if re.fullmatch(p, h):
                return headers[i]
    for p in patterns:
        for i, h in enumerate(low):
            if re.search(p, h):
                return headers[i]
    return None


def parse_date(s):
    s = (s or "").strip()
    if not s or s.lower() in ("not available", "n/a"):
        return ""
    m = re.match(r"(\d{4}-\d{2}-\d{2})", s)
    if m:
        try:  # Amazon gives UTC times; show the date as it was here
            return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d")
        except ValueError:
            return m.group(1)
    for f in ("%m/%d/%Y", "%m/%d/%y", "%d/%m/%Y", "%B %d, %Y", "%b %d, %Y", "%b. %d, %Y"):
        try:
            return datetime.strptime(s.split(" ")[0] if "/" in s else s, f).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return s[:10]


def money(s):
    m = re.search(r"-?[\d,]*\.?\d+", (s or "").replace(",", ""))
    try:
        return float(m.group(0)) if m else None
    except ValueError:
        return None


def rows_from_csv_text(text, source):
    text = text.lstrip("﻿")
    reader = csv.DictReader(io.StringIO(text))
    h = reader.fieldnames or []
    name = pick(h, r"product name", r"title", r"product name.*", r"item name", r"product", r"description")
    if not name:
        return []
    date = pick(h, r"order date", r"order placed.*", r"date")
    order = pick(h, r"order id", r"order number", r"order.?(id|number|#)")
    asin = pick(h, r"asin", r"asin/isbn", r"asin.*")
    price = pick(h, r"total amount", r"total owed", r"item total", r"unit price", r"price", r"total")
    unit = pick(h, r"unit price", r"price")
    qty = pick(h, r"quantity", r"original quantity", r"quantity ordered", r"qty")
    status = pick(h, r"order status", r"status")
    out = []
    for r in reader:
        title = norm(r.get(name))
        if len(title) < 2:
            continue
        a = (r.get(asin) or "").strip().upper() if asin else ""
        if not re.fullmatch(r"[A-Z0-9]{10}", a):
            a = ""
        out.append({
            "title": title,
            "date": parse_date(r.get(date)) if date else "",
            "order": (r.get(order) or "").strip() if order else "",
            "asin": a,
            "price": (money(r.get(price)) if price else None) or (money(r.get(unit)) if unit else None),
            "qty": (r.get(qty) or "").strip() if qty else "",
            "status": (r.get(status) or "").strip() if status else "",
            "src": source,
        })
    return out


def load_file(path):
    """Read a .zip from Amazon or a single .csv; return item rows."""
    rows = []
    if os.path.isdir(path):  # an unzipped "Your Orders" folder (Safari unzips downloads by itself)
        for dp, _, fs in os.walk(path):
            for n in fs:
                if (n.lower().endswith(".csv") and re.search(r"order.?history|digital content orders|digital.?orders?", n, re.I)
                        and not re.search(r"cart|return|refund|review", n, re.I)):
                    try:
                        with open(os.path.join(dp, n), encoding="utf-8-sig", errors="replace") as f:
                            rows += rows_from_csv_text(f.read(), n)
                    except Exception:
                        pass
    elif path.lower().endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if n.lower().endswith(".csv")]
            # only real purchases: "Order History" (+ older "Retail.OrderHistory") and digital orders.
            # Skip Cart History (not bought), returns, refunds and reviews.
            names = [n for n in names if re.search(r"order.?history|digital content orders|digital.?orders?",
                                                  os.path.basename(n), re.I)
                     and not re.search(r"cart|return|refund|review", n, re.I)]
            for n in names:
                try:
                    rows += rows_from_csv_text(z.read(n).decode("utf-8-sig", "replace"), os.path.basename(n))
                except Exception:
                    pass
    else:
        with open(path, encoding="utf-8-sig", errors="replace") as f:
            rows = rows_from_csv_text(f.read(), os.path.basename(path))
    seen, out = set(), []
    for r in rows:
        k = (r["order"], r["asin"] or r["title"].lower(), r["qty"], r["price"])
        if k not in seen:
            seen.add(k)
            out.append(r)
    out.sort(key=lambda r: r["date"], reverse=True)
    return out


def newest_download():
    """Newest Amazon 'Your Orders' zip (or unzipped 'Your Orders' folder) in Downloads, or None."""
    try:
        cands = [os.path.join(DOWNLOADS, f) for f in os.listdir(DOWNLOADS)
                 if re.search(r"your.?orders|order.?history|retail", f, re.I)
                 and (f.lower().endswith(".zip") or os.path.isdir(os.path.join(DOWNLOADS, f)))]
    except OSError:
        return None
    return max(cands, key=os.path.getmtime) if cands else None



# ---------------- recent orders: read a copied Amazon "Your Orders" page ----------------
import ctypes
import ctypes.wintypes as wt
from html.parser import HTMLParser

WINDOWS = sys.platform == "win32"
if WINDOWS:
    u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
    u32.OpenClipboard.argtypes = [wt.HWND]
    u32.GetClipboardData.argtypes = [wt.UINT]
    u32.GetClipboardData.restype = ctypes.c_void_p
    u32.RegisterClipboardFormatW.argtypes = [wt.LPCWSTR]
    u32.RegisterClipboardFormatW.restype = wt.UINT
    u32.IsClipboardFormatAvailable.argtypes = [wt.UINT]
    u32.GetClipboardSequenceNumber.restype = wt.DWORD
    k32.GlobalLock.argtypes = [ctypes.c_void_p]
    k32.GlobalLock.restype = ctypes.c_void_p
    k32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    k32.GlobalSize.argtypes = [ctypes.c_void_p]
    k32.GlobalSize.restype = ctypes.c_size_t
    CF_HTML = u32.RegisterClipboardFormatW("HTML Format")


_mac = None
if MAC:
    try:
        import ctypes.util
        _objc = ctypes.cdll.LoadLibrary(ctypes.util.find_library("objc"))
        ctypes.cdll.LoadLibrary("/System/Library/Frameworks/AppKit.framework/AppKit")
        _objc.objc_getClass.restype = ctypes.c_void_p
        _objc.objc_getClass.argtypes = [ctypes.c_char_p]
        _objc.sel_registerName.restype = ctypes.c_void_p
        _objc.sel_registerName.argtypes = [ctypes.c_char_p]
        _send = ctypes.cast(_objc.objc_msgSend, ctypes.c_void_p).value
        _id = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(_send)
        _long = ctypes.CFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p)(_send)
        _id_ptr = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(_send)
        _id_str = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p)(_send)
        _sel = _objc.sel_registerName
        _pb = _id(_objc.objc_getClass(b"NSPasteboard"), _sel(b"generalPasteboard"))
        _html_type = _id_str(_objc.objc_getClass(b"NSString"), _sel(b"stringWithUTF8String:"), b"public.html")
        _id(_html_type, _sel(b"retain"))
        _mac = True
    except Exception:
        _mac = None


def clipboard_seq():
    if WINDOWS:
        return u32.GetClipboardSequenceNumber()
    if _mac:
        try:
            return _long(_pb, _sel(b"changeCount"))
        except Exception:
            return 0
    return 0


def read_clipboard_html():
    if _mac:
        try:
            data = _id_ptr(_pb, _sel(b"dataForType:"), _html_type)
            if not data:
                return ""
            n = _long(data, _sel(b"length"))
            ptr = _id(data, _sel(b"bytes"))
            return ctypes.string_at(ptr, n).decode("utf-8", "replace") if ptr and n > 0 else ""
        except Exception:
            return ""
    if not WINDOWS:
        return ""
    for _ in range(5):
        if u32.OpenClipboard(None):
            break
    else:
        return ""
    try:
        if not u32.IsClipboardFormatAvailable(CF_HTML):
            return ""
        h = u32.GetClipboardData(CF_HTML)
        p = k32.GlobalLock(h) if h else None
        if not p:
            return ""
        try:
            raw = ctypes.string_at(p, k32.GlobalSize(h))
        finally:
            k32.GlobalUnlock(h)
        return raw.split(b"\0", 1)[0].decode("utf-8", "replace")
    finally:
        u32.CloseClipboard()


ORDER_RE = re.compile(r"\b(\d{3}-\d{7}-\d{7}|D\d{2}-\d{7}-\d{7})\b")
DATE_RE = re.compile(r"\b([A-Z][a-z]+\.? \d{1,2}, \d{4})\b")
ASIN_RE = re.compile(r"/(?:dp|gp/product)/([A-Z0-9]{10})", re.I)
JUNK = re.compile(r"^(buy it again|view your item|view order details|view invoice|invoice|track package|"
                  r"return or replace items?|write a product review|leave seller feedback|get product support|"
                  r"archive order|problem with order|ask product question|share gift receipt)$", re.I)


class CopiedOrders(HTMLParser):
    """Walks the copied page in order: remembers the latest order number/date, collects product links."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items, self.order, self.date, self.want_date, self.link = [], "", "", False, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a":
            m = ASIN_RE.search(a.get("href") or "")
            self.link = [m.group(1).upper(), [], ""] if m else None
        elif tag == "img" and self.link is not None and a.get("alt"):
            self.link[2] = a["alt"]

    def handle_endtag(self, tag):
        if tag == "a" and self.link is not None:
            asin, parts, alt = self.link
            title = norm(" ".join(parts)) or norm(alt)
            if len(title) >= 6 and not JUNK.match(title):
                self.items.append({"title": title, "asin": asin, "order": self.order, "date": self.date,
                                   "price": None, "qty": "", "status": "", "src": "copied"})
            self.link = None

    def handle_data(self, data):
        if self.link is not None:
            self.link[1].append(data)
            return
        t = norm(data)
        if not t:
            return
        if re.match(r"order placed", t, re.I):
            m = DATE_RE.search(t)
            if m:
                self.date = parse_date(m.group(1))
            else:
                self.want_date = True
            return
        if self.want_date:
            m = DATE_RE.search(t)
            if m:
                self.date, self.want_date = parse_date(m.group(1)), False
        m = ORDER_RE.search(t)
        if m:
            self.order = m.group(1)


def from_copied_page(html):
    low = html.lower()
    if "amazon" not in low or "order placed" not in low:  # only a "Your Orders" page, not deals/home pages
        return []
    i = html.lower().find("<html")
    p = CopiedOrders()
    try:
        p.feed(html[i:] if i >= 0 else html)
    except Exception:
        pass
    best = {}
    for it in p.items:  # a product often has a picture link and a name link: keep the fuller name
        k = (it["order"], it["asin"])
        if not it["order"] or not it["date"]:  # must sit inside a real order
            continue
        if k not in best or len(it["title"]) > len(best[k]["title"]):
            best[k] = it
    return list(best.values())

# ---------------- matching ----------------
def make_test(q, phrase):
    q = norm(q)
    if not q:
        return None
    b, e = r"(?:^|(?<=[^A-Za-z0-9]))", r"(?=$|[^A-Za-z0-9])"
    if phrase:
        pats = [re.compile(b + re.escape(q).replace(r"\ ", r"\s+") + e, re.I)]
    else:
        pats = [re.compile(b + re.escape(w) + e, re.I) for w in q.split(" ")]
    return lambda t: all(p.search(t) for p in pats)


def nice_date(d):
    try:
        return datetime.strptime(d, "%Y-%m-%d").strftime("%b %d, %Y").replace(" 0", " ")
    except ValueError:
        return d


# ---------------- window ----------------
class App:
    MAX_SHOW = 300

    def __init__(self, root):
        self.root = root
        self.items, self.meta = [], {}
        root.title("Amazon Exact Search")
        self.f = max(1.0, root.winfo_fpixels("1i") / 96)  # screen scaling (e.g. 1.75 on a 175% display)
        root.geometry(f"{int(980 * self.f)}x{int(760 * self.f)}")
        root.minsize(int(640 * self.f), int(480 * self.f))
        self.wrap = int(900 * self.f)
        root.configure(bg="#eaeded")

        top = tk.Frame(root, bg="#232f3e")
        top.pack(fill="x")
        tk.Label(top, text="Amazon Exact Search", fg="#febd69", bg="#232f3e",
                 font=("Arial", 18, "bold")).pack(side="left", padx=14, pady=10)
        hb = tk.Menubutton(top, text="Help \u25be", font=("Arial", 11, "bold"), bg="#febd69", fg="#111",
                           activebackground="#f3a847", relief="raised", bd=1, padx=10)
        hm = tk.Menu(hb, tearoff=0, font=("Arial", 11))
        hm.add_command(label="Help center (everything in one place)", command=self.show_help)
        hm.add_command(label="Request Amazon Orders file", command=lambda: webbrowser.open(REQUEST_URL))
        hm.add_command(label="Add my new orders", command=self.add_recent)
        hm.add_separator()
        hm.add_command(label="Watch the video on YouTube (Wisebuy Reviews)", command=lambda: webbrowser.open(YOUTUBE_URL))
        hm.add_command(label="Wisebuy Reviews YouTube channel", command=lambda: webbrowser.open(CHANNEL_URL))
        hm.add_command(label="Get the newest version", command=lambda: webbrowser.open(GITHUB_URL))
        hm.add_command(label="Send a comment or idea", command=lambda: webbrowser.open(IDEAS_URL))
        hm.add_separator()
        hm.add_command(label="About", command=self.show_about)
        hb.config(menu=hm)
        hb.pack(side="right", padx=(4, 14))
        tk.Button(top, text="Get newer file from Amazon", font=("Arial", 10),
                  command=lambda: webbrowser.open(REQUEST_URL)).pack(side="right", padx=4)
        tk.Button(top, text="Load Amazon file", font=("Arial", 10),
                  command=self.choose_file).pack(side="right", padx=4)

        # ---- what's in your search + how to add new orders ----
        self.panel = tk.Frame(root, bg="#fff8e1", bd=1, relief="solid")
        self.panel.pack(fill="x", padx=14, pady=(10, 0))
        prow = tk.Frame(self.panel, bg="#fff8e1")
        prow.pack(fill="x", padx=10, pady=(8, 0))
        self.range = tk.Label(prow, text="", bg="#fff8e1", fg="#111", font=("Arial", 12, "bold"), anchor="w",
                              justify="left")
        tk.Button(prow, text="Add new orders", font=("Arial", 11, "bold"), bg="#febd69",
                  command=self.add_recent).pack(side="right", padx=(8, 0))
        self.range.pack(side="left", fill="x", expand=True)
        self.howto = tk.Label(self.panel, text="", bg="#fff8e1", fg="#333", font=("Arial", 10), anchor="w",
                              justify="left")
        self.howto.pack(fill="x", padx=10, pady=(4, 8))

        bar = tk.Frame(root, bg="#eaeded")
        bar.pack(fill="x", padx=14, pady=(12, 2))
        self.q = tk.StringVar()
        ent = tk.Entry(bar, textvariable=self.q, font=("Arial", 17), relief="solid", bd=2)
        ent.pack(side="left", fill="x", expand=True, ipady=7)
        tk.Button(bar, text="Find on Amazon", font=("Arial", 12, "bold"), bg="#febd69",
                  command=self.search_amazon).pack(side="left", padx=(8, 0), ipady=3, ipadx=4)
        ent.focus_set()
        self.q.trace_add("write", lambda *a: self.schedule())

        opts = tk.Frame(root, bg="#eaeded")
        opts.pack(fill="x", padx=14)
        self.phrase = tk.BooleanVar()
        tk.Checkbutton(opts, text="words must be in this exact order", variable=self.phrase, bg="#eaeded",
                       font=("Arial", 11), command=self.render).pack(side="left")
        self.info = tk.Label(opts, text="", bg="#eaeded", fg="#555", font=("Arial", 10))
        self.info.pack(side="right")

        self.status = tk.Label(root, text="", bg="#eaeded", font=("Arial", 13, "bold"), anchor="w",
                               justify="left")
        self.status.pack(fill="x", padx=14, pady=(8, 4))

        foot = tk.Frame(root, bg="#232f3e")
        foot.pack(side="bottom", fill="x")
        yt = tk.Label(foot, text="\u25b6 Watch how it works: Wisebuy Reviews on YouTube", fg="#febd69", bg="#232f3e",
                      font=("Arial", 10, "bold underline"), cursor="hand2")
        yt.pack(side="right", padx=14, pady=5)
        yt.bind("<Button-1>", lambda e: webbrowser.open(YOUTUBE_URL))
        fl = tk.Frame(foot, bg="#232f3e")
        fl.pack(side="left", padx=14, pady=4)
        tk.Label(fl, text="\U0001F512 Runs 100% on your computer. Nothing goes to the cloud.", fg="#9be7c4",
                 bg="#232f3e", font=("Arial", 9, "bold"), anchor="w").pack(fill="x")
        tk.Label(fl, text=f"{CREDIT}  \u00b7  v{VERSION}", fg="#cfd6de", bg="#232f3e",
                 font=("Arial", 9), anchor="w").pack(fill="x")

        wrap = tk.Frame(root, bg="#eaeded")
        wrap.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        self.canvas = tk.Canvas(wrap, bg="#eaeded", highlightthickness=0)
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        self.list = tk.Frame(self.canvas, bg="#eaeded")
        self.list.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.win = self.canvas.create_window((0, 0), window=self.list, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.win, width=e.width))
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        root.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(
            int(-e.delta) if MAC else int(-e.delta / 120), "units"))
        self.toast = tk.Label(root, text="", bg="#067d62", fg="white", font=("Arial", 11, "bold"))
        root.bind("<Configure>", self.on_resize)
        self.pending = None
        self.waiting = False
        self.run_min = self.run_max = ""

        self.seq = clipboard_seq()
        self.load_saved()
        self.check_downloads()
        self.render()
        self.poll()

    # ----- data -----
    def load_saved(self):
        try:
            with open(DATA, encoding="utf-8") as f:
                d = json.load(f)
            self.items, self.meta = d.get("items", []), d.get("meta", {})
        except (OSError, ValueError):
            pass

    def use_file(self, path, quiet=False):
        try:
            rows = load_file(path)
        except Exception as e:
            if not quiet:
                messagebox.showerror("Amazon Exact Search", f"Could not read that file:\n{e}")
            return False
        if not rows:
            if not quiet:
                messagebox.showerror("Amazon Exact Search",
                                     "No order items found in that file.\nPick the .zip Amazon sent for "
                                     "'Your Orders', or the Retail.OrderHistory .csv inside it.")
            return False
        keys = {(r["order"], r["asin"]) for r in rows}
        copied = [i for i in self.items if i.get("src") == "copied" and (i["order"], i["asin"]) not in keys]
        self.items = sorted(rows + copied, key=lambda r: r["date"], reverse=True)
        dates = [r["date"] for r in rows if r["date"]]
        fe = max(dates, default="")
        self.meta = {"file": os.path.basename(path), "mtime": os.path.getmtime(path),
                     "loaded": datetime.now().strftime("%Y-%m-%d"),
                     "file_start": min(dates, default=""), "file_end": fe,
                     "covered": max(self.meta.get("covered", ""), fe)}
        self.save()
        self.render()
        return True

    def save(self):
        with open(DATA, "w", encoding="utf-8") as f:
            json.dump({"meta": self.meta, "items": self.items}, f)

    def show_help(self):
        if getattr(self, "help_win", None) and self.help_win.winfo_exists():
            self.help_win.lift()
            return
        w = self.help_win = tk.Toplevel(self.root)
        w.title("How to use Amazon Exact Search")
        w.geometry(f"{int(760 * self.f)}x{int(700 * self.f)}")
        w.configure(bg="white")
        t = tk.Text(w, wrap="word", bg="white", relief="flat", padx=24, pady=16, font=("Arial", 12),
                    spacing1=2, spacing3=2, cursor="arrow")
        sb = tk.Scrollbar(w, command=t.yview)
        t.config(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        t.pack(fill="both", expand=True)
        t.tag_config("h1", font=("Arial", 20, "bold"), foreground="#232f3e", spacing3=10)
        t.tag_config("h", font=("Arial", 14, "bold"), foreground="#c45500", spacing1=16, spacing3=4)
        t.tag_config("small", font=("Arial", 10), foreground="#555", spacing1=18)

        def btn(text, cmd):
            t.window_create("end", window=tk.Button(t, text=text, font=("Arial", 11, "bold"), bg="#febd69",
                                                    cursor="hand2", command=cmd), padx=4, pady=6)
            t.insert("end", "\n")

        t.tag_config("local", font=("Arial", 12, "bold"), foreground="#067d62", spacing3=8)
        t.insert("end", "Help center\n", "h1")
        t.insert("end", "\U0001F512 " + LOCAL_NOTE + "\n", "local")
        grid = tk.Frame(t, bg="white")
        links = [("\u25b6  Watch the how-to video", lambda: webbrowser.open(YOUTUBE_URL)),
                 ("\U0001F4E5  Request Amazon Orders file", lambda: webbrowser.open(REQUEST_URL)),
                 ("\u2795  Add my new orders", self.add_recent),
                 ("\U0001F4C2  Load Amazon file", self.choose_file),
                 ("\U0001F4AC  Send a comment or idea", lambda: webbrowser.open(IDEAS_URL)),
                 ("\u2b07  Get the newest version", lambda: webbrowser.open(GITHUB_URL)),
                 ("\U0001F4FA  Wisebuy Reviews YouTube channel", lambda: webbrowser.open(CHANNEL_URL))]
        for i, (txt, cmd) in enumerate(links):
            tk.Button(grid, text=txt, font=("Arial", 11, "bold"), bg="#febd69", anchor="w", cursor="hand2",
                      command=cmd).grid(row=i // 2, column=i % 2, sticky="ew", padx=4, pady=4, ipady=4)
        grid.columnconfigure(0, weight=1, uniform="c")
        grid.columnconfigure(1, weight=1, uniform="c")
        t.window_create("end", window=grid)
        t.insert("end", "\n")
        for head, body, extra in HELP_STEPS:
            t.insert("end", head + "\n", "h")
            t.insert("end", body + "\n")
            if extra == "request":
                btn("Open Amazon: Request my orders file", lambda: webbrowser.open(REQUEST_URL))
            elif extra == "add":
                btn("Add new orders now", self.add_recent)
        t.insert("end", "Still stuck? Have an idea?\n", "h")
        t.insert("end", "Watch the step-by-step video on the Wisebuy Reviews YouTube channel, or send a comment "
                        "or idea and it may be added to the next version.\n")
        btn("\u25b6 Watch the video on YouTube", lambda: webbrowser.open(YOUTUBE_URL))
        btn("\U0001F4AC Send a comment or idea", lambda: webbrowser.open(IDEAS_URL))
        t.insert("end", f"\n{CREDIT}.\nVersion {VERSION} ({VERSION_DATE}). Free and open source (MIT license).\n",
                 "small")
        t.config(state="disabled")

    def show_about(self):
        messagebox.showinfo("About Amazon Exact Search",
                            f"Amazon Exact Search  \u2014  version {VERSION} ({VERSION_DATE})\n\n"
                            f"{CREDIT}.\n\n"
                            "Free and open source (MIT license).\n"
                            f"{LOCAL_NOTE}\n\n"
                            "Help menu \u2192 Watch the video on YouTube\n"
                            "Help menu \u2192 Get the newest version")

    def search_amazon(self):
        q = norm(self.q.get())
        if not q:
            return
        import urllib.parse
        webbrowser.open(f"{AMAZON}/your-orders/search?search={urllib.parse.quote_plus(q)}")
        self.status.config(fg="#111", text=keys("Amazon's search for these words is opening in your browser.\n"
                           "On each results page press  Ctrl+A  then  Ctrl+C, then click Next on Amazon.\n"
                           "The exact matches show up here as you go."))

    def covered(self):
        return self.meta.get("covered") or self.meta.get("file_end") or ""

    def add_recent(self):
        c = self.covered()
        try:
            days = (datetime.now() - datetime.strptime(c, "%Y-%m-%d")).days
        except ValueError:
            days = 999
        tf = "last30" if days <= 28 else "months-3" if days <= 85 else f"year-{datetime.now().year}"
        webbrowser.open(f"{AMAZON}/your-orders/orders?timeFilter={tf}")
        self.waiting, self.run_min, self.run_max = True, "", ""
        self.update_panel()
        self.status.config(fg="#111", text=keys("Your Amazon orders are opening in your browser (newest first).\n"
                           "On that page press  Ctrl+A  then  Ctrl+C.  Then click  Next  on Amazon and do it again,\n"
                           f"until you reach orders from {nice_date(c) or 'your last update'}. "
                           "They are added here by themselves."))

    def poll(self):
        s = clipboard_seq()
        if s != self.seq:
            self.seq = s
            found = from_copied_page(read_clipboard_html())
            if found:
                have = {(i["order"], i["asin"]) for i in self.items if i["asin"]}
                new = [i for i in found if (i["order"], i["asin"]) not in have]
                self.items = sorted(self.items + new, key=lambda r: r["date"], reverse=True)
                msg = (f"Added {len(new)} new item{'s' if len(new) != 1 else ''}" if new
                       else "Those orders were already in your search")
                if self.waiting:
                    ds = [i["date"] for i in found if i["date"]]
                    if ds:
                        self.run_min = min([d for d in [self.run_min] if d] + ds)
                        self.run_max = max([self.run_max] + ds)
                    c = self.covered()
                    if self.run_min and (not c or self.run_min <= c):
                        # the copied pages reach back to the last update, so everything up to run_max is in now
                        self.meta["covered"] = max(c, self.run_max)
                        self.waiting = False
                        msg += " \u2013 all caught up!"
                    else:
                        msg += keys(" \u2013 keep going: Next page on Amazon, then Ctrl+A, Ctrl+C")
                self.save()
                self.render()
                self.flash(msg)
        self.root.after(700, self.poll)

    def flash(self, text):
        self.toast.config(text=f"  {text}  ")
        self.toast.place(relx=0.5, rely=0.97, anchor="s")
        self.root.after(2200, self.toast.place_forget)

    def choose_file(self):
        p = filedialog.askopenfilename(title="Pick the order file from Amazon",
                                       initialdir=DOWNLOADS if os.path.isdir(DOWNLOADS) else HERE,
                                       filetypes=[("Amazon order file", "*.zip *.csv"), ("All files", "*.*")])
        if p:
            self.use_file(p)

    def check_downloads(self):
        p = newest_download()
        if p and os.path.getmtime(p) > self.meta.get("mtime", 0):
            self.use_file(p, quiet=True)

    # ----- screen -----
    def schedule(self):
        if self.pending:
            self.root.after_cancel(self.pending)
        self.pending = self.root.after(150, self.render)

    def copy(self, text, what="Link"):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()
        self.seq = clipboard_seq()
        self.flash(f"{what} copied!")

    def on_resize(self, e):
        if e.widget is not self.root:
            return
        w = e.width - int(60 * self.f)
        if abs(w - self.wrap) > 20:
            self.wrap = w
            for lab in (self.howto, self.status):
                lab.config(wraplength=w)
            self.range.config(wraplength=w - int(170 * self.f))
            self.schedule()

    def update_panel(self):
        files = [i for i in self.items if i.get("src") != "copied"]
        copied = [i for i in self.items if i.get("src") == "copied"]
        c = self.covered()
        if not self.items:
            self.range.config(text="No orders loaded yet")
            self.howto.config(text="Load the Amazon order file (button at the top), or click \u201cAdd new orders\u201d "
                                   "to add the orders on your Amazon page by copying them.")
            return
        fs = self.meta.get("file_start") or min((i["date"] for i in files if i["date"]), default="")
        fe = self.meta.get("file_end") or max((i["date"] for i in files if i["date"]), default="")
        if not c:
            c = max((i["date"] for i in self.items if i["date"]), default="")
        self.range.config(text=(f"Your search has orders from {nice_date(fs)} to {nice_date(c)}" if fs else
                                f"Your search has orders up to {nice_date(c)}") + f"   ({len(self.items):,} items)")
        extra = f"Amazon file: {nice_date(fs)} \u2013 {nice_date(fe)}" if fe else "No Amazon file loaded yet"
        if copied:
            extra += f"   \u00b7   {len(copied)} newer items added by copying"
        if self.waiting:
            how = keys("ADDING NEW ORDERS: on the Amazon page press Ctrl+A, then Ctrl+C. Click Next on Amazon and "
                   f"repeat until you reach orders from {nice_date(c)}.")
        else:
            how = (f"Orders placed after {nice_date(c)} are not in your search yet. To add them: click "
                   "\u201cAdd new orders\u201d \u2192 on the Amazon page press Ctrl+A, then Ctrl+C \u2192 click Next on "
                   f"Amazon and repeat until you reach orders from {nice_date(c)}.")
        self.howto.config(text=keys(f"{extra}\n{how}"))

    def render(self):
        self.pending = None
        self.update_panel()
        for w in self.list.winfo_children():
            w.destroy()
        self.canvas.yview_moveto(0)
        if not self.items:
            self.info.config(text="")
            self.status.config(fg="#111", text="No Amazon order file loaded yet.\n\n"
                               "1. Click “Get newer file from Amazon”, choose “Your Orders” and submit.\n"
                               "2. Amazon emails you a download link (a few hours to a few days).\n"
                               "3. Download it, then open this program again (it finds it in Downloads), "
                               "or click “Load Amazon file”.\n\n"
                               "Meanwhile, “Add new orders” adds orders by copying them from Amazon.\n\n"
                               "Need help? Click the yellow  Help \u25be  button at the top right.")
            return
        self.info.config(text="")
        test = make_test(self.q.get(), self.phrase.get())
        if not test:
            self.status.config(fg="#111", text="Type what you're looking for in the box above.")
            return
        hits = [it for it in self.items if test(it["title"])]
        self.status.config(fg="#067d62" if hits else "#b12704",
                           text=f"{len(hits)} exact match{'es' if len(hits) != 1 else ''} for "
                                f"“{norm(self.q.get())}”" +
                                (f"  (showing first {self.MAX_SHOW})" if len(hits) > self.MAX_SHOW else ""))
        for it in hits[:self.MAX_SHOW]:
            card = tk.Frame(self.list, bg="white", bd=1, relief="solid")
            card.pack(fill="x", pady=4)
            tk.Label(card, text=it["title"], bg="white", fg="#0066c0", font=("Arial", 12, "bold"),
                     wraplength=self.wrap - int(40 * self.f), justify="left", anchor="w").pack(fill="x", padx=10, pady=(8, 2))
            bits = [nice_date(it["date"])]
            if it.get("price") is not None:
                bits.append(f"${it['price']:.2f}")
            if it.get("qty") and it["qty"] not in ("1", "1.0"):
                bits.append(f"qty {it['qty']}")
            if it.get("order"):
                bits.append(f"Order {it['order']}")
            if it.get("status") and it["status"].lower() not in ("closed", "shipped", "delivered"):
                bits.append(it["status"])
            row = tk.Frame(card, bg="white")
            row.pack(fill="x", padx=10, pady=(0, 8))
            if it.get("order"):
                ourl = f"{AMAZON}/gp/your-account/order-details?orderID={it['order']}"
                tk.Button(row, text="Open order", font=("Arial", 10),
                          command=lambda u=ourl: webbrowser.open(u)).pack(side="right", padx=(6, 0))
            if it.get("asin"):
                link = f"{AMAZON}/dp/{it['asin']}"
                tk.Button(row, text="Open item", font=("Arial", 10),
                          command=lambda u=link: webbrowser.open(u)).pack(side="right", padx=(6, 0))
                tk.Button(row, text="Copy link", font=("Arial", 10, "bold"), bg="#febd69",
                          command=lambda u=link: self.copy(u)).pack(side="right")
            else:
                tk.Button(row, text="Copy name", font=("Arial", 10, "bold"), bg="#febd69",
                          command=lambda u=it["title"]: self.copy(u, "Name")).pack(side="right")
            tk.Label(row, text="  ·  ".join(b for b in bits if b), bg="white", fg="#555", font=("Arial", 10),
                     anchor="w", justify="left", wraplength=max(150, self.wrap - int(360 * self.f))
                     ).pack(side="left", fill="x", expand=True)


if __name__ == "__main__":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    App(root)
    root.mainloop()
